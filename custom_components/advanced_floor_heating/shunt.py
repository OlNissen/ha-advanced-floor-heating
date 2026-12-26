"""Valgfri regulering af shuntens fremløb med en telestat (tidsproportional, som rummenes).

Aktiv kun, når pumpegruppen har både en shunt-telestat og en fremløbsføler. Softwaren erstatter IKKE en
sikkerhedstermostat: hænger HA eller udgangen, kan telestaten blive stående åben, og det kan kun en
uafhængig termostat, der afbryder strømmen til den, beskytte mod.
"""
import logging
import time
from datetime import timedelta

from homeassistant.const import EVENT_HOMEASSISTANT_STOP, STATE_OFF, STATE_ON
from homeassistant.helpers.event import async_call_later, async_track_time_interval

from .const import (
    CONF_SHUNT_VALVE, CONF_SHUNT_MAX, CONF_SHUNT_KP, CONF_SHUNT_KI,
    DEFAULT_SHUNT_MAX, DEFAULT_SHUNT_KP, DEFAULT_SHUNT_KI, DEFAULT_SHUNT_TARGET,
    SHUNT_TARGET_MIN, SHUNT_TARGET_MAX, SHUNT_MAX_MARGIN, SHUNT_PWM_SECONDS, SHUNT_INTERVAL_SECONDS,
    SHUNT_STUCK_MINUTES, SHUNT_STUCK_ERROR, SHUNT_STUCK_DUTY, SHUNT_RAMP, SHUNT_RAMP_ERROR, SHUNT_RAMP_RISE, SHUNT_RAMP_MAX, SHUNT_BACKOFF, SHUNT_OVERSHOOT, SHUNT_DOWN_FACTOR, SHUNT_BRAKE, SHUNT_BRAKE_MAX, SHUNT_BRAKE_BELOW, SHUNT_RAMP_FAST, SHUNT_RAMP_KNEE, SHUNT_STUCK_RISE, SHUNT_RETRY_MINUTES, SHUNT_AUTO_HOURS, SHUNT_AUTO_STEP, SHUNT_AUTO_SPARE, SHUNT_PID_SPAN, SHUNT_VALVE_FROM, SUPPLY_MARGIN, SHUNT_COLD_MINUTES, SHUNT_WARM_MINUTES, SHUNT_WARM_RISE,
    TEMP_VALID_MIN, TEMP_VALID_MAX, OPEN_ROOM_HYSTERESIS, DOMAIN,
)
from .notify import notify

_LOGGER = logging.getLogger(__name__)

STATUS_OFF = "Lukket – intet varmekald"
STATUS_RUN = "Regulerer"
STATUS_NO_SENSOR = "Lukket – fremløbsføler mangler"
STATUS_HOT = "Lukket – fremløbet er for varmt"
STATUS_STUCK = "Lukket – fremløbet reagerer ikke"


class ShuntRegulator:
    """PI-regulering af fremløbet; udgangen pulses ud på telestaten."""

    def __init__(self, controller, valve, max_temp, kp, ki):
        self.controller = controller
        self.hass = controller.hass
        self.valve = valve
        self.max_temp = float(max_temp)
        self.kp = float(kp)
        self.ki = float(ki)                 # %-point pr. minut pr. grad
        self.target = DEFAULT_SHUNT_TARGET
        self.follow_demand = True           # flyt selv setpunktet efter rummenes behov
        self.duty = 0.0
        self.status = STATUS_OFF
        self._integral = 0.0
        self._ramp_low = None               # opstart: laveste fremløb set, mens der trappes op
        self._ramping = True                # trap op, til fremløbet reagerer (efter start og nulstilling)
        self._last_flow = None              # (tid, fremløb) til stigningstakten
        self._rise = 0.0                    # udglattet stigning i grader pr. minut
        self._open_at = None                # sidst telestaten fik strøm
        self._warm = None                   # (siden, laveste fremløb), mens en kold telestat varmer op
        self._hot = False
        self._hot_room = None               # rum uden telestat, hvis gulv er for varmt
        self._conflict_warned = False
        self._high_since = None             # (tid, fremløb) da den var åben uden at nå op
        self._stuck_until = None
        self._auto_since = None
        self.leader = None                  # rummet, hvis PID lige nu bestemmer setpunktet
        self._unsubs = []
        self._off_unsub = None

    @classmethod
    def from_options(cls, controller, option):
        """None, hvis tilvalget ikke er sat op (kræver både telestat og fremløbsføler)."""
        valve = option(CONF_SHUNT_VALVE)
        if not valve or not controller.shunt_sensor:
            return None
        return cls(
            controller, valve,
            option(CONF_SHUNT_MAX, DEFAULT_SHUNT_MAX) or DEFAULT_SHUNT_MAX,
            option(CONF_SHUNT_KP, DEFAULT_SHUNT_KP),
            option(CONF_SHUNT_KI, DEFAULT_SHUNT_KI),
        )

    # ------------------------------------------------------------------ indstillinger

    @property
    def target_limit(self):
        return min(SHUNT_TARGET_MAX, self.max_temp - SHUNT_MAX_MARGIN)

    def set_target(self, value):
        self.target = max(SHUNT_TARGET_MIN, min(self.target_limit, float(value)))
        self.controller.publish()

    # ------------------------------------------------------------------- livscyklus

    def restore(self, integral, ramping):
        """Fortsæt, hvor reguleringen slap før genstarten, i stedet for at trappe op fra 0."""
        self._integral = max(0.0, min(100.0, float(integral)))
        self._ramping = bool(ramping) or self._integral <= 0.0
        self._ramp_low = None

    async def async_start(self):
        # Start altid lukket (den kan have stået tændt, da HA gik ned)
        await self._async_valve(False)
        self._unsubs = [
            async_track_time_interval(self.hass, self._async_tick, timedelta(seconds=SHUNT_INTERVAL_SECONDS)),
            async_track_time_interval(self.hass, self._async_pwm, timedelta(seconds=SHUNT_PWM_SECONDS)),
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._async_shutdown),
        ]

    def async_stop(self):
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []
        self._cancel_off()
        self.duty = 0.0
        self.hass.async_create_task(self._async_valve(False))

    async def _async_shutdown(self, _event=None):
        self._cancel_off()
        self.duty = 0.0
        await self._async_valve(False)

    # ---------------------------------------------------------------------- måling

    def flow(self):
        value = self.controller.supply_temp()
        if value is None or not TEMP_VALID_MIN <= value <= TEMP_VALID_MAX:
            return None
        return value

    def heating(self):
        """Der må kun lukkes varme ind, når et rum kalder og pumpen cirkulerer."""
        c = self.controller
        if not c.demand() or c.pump_running() is False:
            return False
        return not (c.enabled and c.pump_switches and not c._pump_switches_on())

    def conflict(self):
        """Navnet på et rum, der selv styrer samme kontakt (så må shunten ikke røre den), ellers None."""
        for room in self.hass.data.get(DOMAIN, {}).values():
            if getattr(room, "_heater_switch", None) == self.valve and not getattr(room, "_valve_removed", False):
                return room.name
        return None

    def open_rooms(self):
        """Gruppens rum uden telestat: kun shunten kan begrænse varmen til dem."""
        return [r for r in self.controller.rooms() if getattr(r, "_valve_removed", False)]

    def _overheated_open_room(self):
        for room in self.open_rooms():
            floor = room._read_temp(room._floor_sensor)
            if floor is None:
                continue
            limit = room._max_floor_temp
            if self._hot_room == room.name:
                limit -= OPEN_ROOM_HYSTERESIS
            if floor >= limit:
                return room.name
        return None

    # ------------------------------------------------------------------- regulering

    def _reset_integral(self):
        self._integral = 0.0
        self._ramping = True
        self._ramp_low = None

    def _ramp(self, temp, error):
        """En telestat rører sig først ved en vis udgang, og den kendes ikke. Efter start/nulstilling trappes
        der derfor jævnt op, indtil fremløbet svarer; derfra regulerer PI'en alene."""
        if not self._ramping or error < SHUNT_RAMP_ERROR:
            return
        self._ramp_low = temp if self._ramp_low is None else min(self._ramp_low, temp)
        if temp - self._ramp_low >= SHUNT_RAMP_RISE:
            self._ramping = False
            self._integral = max(0.0, self._integral - SHUNT_BACKOFF)
            return
        # Loft, indtil fremløbet svarer: en hængende føler må ikke få udgangen helt op
        rate = SHUNT_RAMP_FAST if self._integral < SHUNT_RAMP_KNEE else SHUNT_RAMP
        self._integral = min(SHUNT_RAMP_MAX, self._integral + rate * SHUNT_INTERVAL_SECONDS / 60.0)

    def _warming(self, now, temp, error):
        """En telestat, der har været lukket, er mange minutter om at åbne. Imens står udgangen på det
        kendte arbejdspunkt (I-leddet), uden at der skrues højere op: ellers åbner den alt for meget, når den
        først kommer, og fremløbet slår ud i store pigge."""
        if self._ramping:
            self._warm = None               # arbejdspunktet kendes ikke: optrapningen styrer
            return False
        if self._open_at is None or now - self._open_at >= SHUNT_COLD_MINUTES * 60:
            self._warm = (now, temp)
        if self._warm is None:
            return False
        since, low = self._warm
        low = min(low, temp)
        if temp - low >= SHUNT_WARM_RISE or error <= SHUNT_RAMP_ERROR or now - since >= SHUNT_WARM_MINUTES * 60:
            self._warm = None
            return False
        self._warm = (since, low)
        return True

    def _track_rise(self, now, temp):
        """Hvor hurtigt fremløbet stiger. Måles hele tiden, så den er frisk, når reguleringen går i gang."""
        if self._last_flow is not None:
            seconds = now - self._last_flow[0]
            if seconds < SHUNT_INTERVAL_SECONDS / 2:
                return
            rate = (temp - self._last_flow[1]) * 60.0 / seconds if seconds <= 5 * SHUNT_INTERVAL_SECONDS else 0.0
            self._rise = 0.5 * self._rise + 0.5 * rate
        self._last_flow = (now, temp)

    def _brake(self, temp):
        """Telestaten er længe om at lukke igen: luk allerede, mens fremløbet stiger op mod setpunktet,
        i stedet for først når det er passeret. I-leddet røres ikke."""
        if temp < self.target - SHUNT_BRAKE_BELOW:
            return 0.0
        return min(SHUNT_BRAKE_MAX, SHUNT_BRAKE * max(0.0, self._rise))

    def _close(self, status):
        self.duty = 0.0
        self.status = status
        self._high_since = None

    def step(self, now=None):
        """Ét reguleringsskridt. Returnerer udgangen i %."""
        now = time.time() if now is None else now
        other = self.conflict()
        if other:
            if not self._conflict_warned:
                self._conflict_warned = True
                self._warn(
                    f"Shunt-telestaten i **{self.controller.name}** bruger samme kontakt ({self.valve}) som rummet "
                    f"**{other}**. Slå *Telestaten er taget af* til i {other}s indstillinger. Indtil da rører "
                    f"shunt-reguleringen ikke kontakten."
                )
            self._close(f"Står af – kontakten styres også af {other}")
            return self.duty
        self._conflict_warned = False
        temp = self.flow()
        if temp is None:
            self._close(STATUS_NO_SENSOR)
            return self.duty
        self._track_rise(now, temp)
        if temp >= self.max_temp:
            if not self._hot:
                self._warn(
                    f"Fremløbet i **{self.controller.name}** nåede {temp:.1f} °C (grænsen er {self.max_temp:g} °C), "
                    f"så shunt-telestaten er lukket. Tjek telestaten og shunten."
                )
                # Husk omtrent hvor telestaten åbner: gå et stykke under, i stedet for at begynde forfra
                self._integral = max(0.0, self._integral - 2 * SHUNT_BACKOFF)
                self._ramping = False
            self._hot = True
        elif temp <= self.max_temp - SHUNT_MAX_MARGIN:
            self._hot = False
        if self._hot:
            self._close(STATUS_HOT)
            return self.duty
        was_hot = self._hot_room
        self._hot_room = self._overheated_open_room()
        if self._hot_room:
            if was_hot is None and self.follow_demand:
                self.set_target(self.target - SHUNT_AUTO_STEP)     # ellers rammer den bare grænsen igen
            self._close(f"Lukket – gulvet i {self._hot_room} er for varmt")
            return self.duty
        if not self.heating():
            self._close(STATUS_OFF)            # I-leddet gemmes til næste varmekald
            return self.duty
        if self._stuck_until is not None:
            if now < self._stuck_until:
                self._close(STATUS_STUCK)
                return self.duty
            self._stuck_until = None
            self._reset_integral()

        error = self.target - temp
        if self._warming(now, temp, error):
            self.duty = self._integral
            self._open_at = now
            self._high_since = None
            self.status = STATUS_RUN
            return self.duty
        self._ramp(temp, error)
        ki = self.ki * (SHUNT_DOWN_FACTOR if error < 0 else 1.0)
        self._integral = max(0.0, min(100.0, self._integral + ki * error * SHUNT_INTERVAL_SECONDS / 60.0))
        self.duty = max(0.0, min(100.0, self.kp * error + self._integral - self._brake(temp)))
        if error <= -SHUNT_OVERSHOOT:
            # Næsten lukket, men ikke kold: lukkes der helt, går der lang tid, før den kan åbne igen
            self.duty = min(self.duty, max(0.0, self._integral - SHUNT_BACKOFF))
        if self.duty > 0:
            self._open_at = now
        self.status = STATUS_RUN

        # Åben i lang tid, langt under setpunktet og uden at fremløbet stiger: føleren hænger, eller
        # der er ingen varme. Luk, så en død føler ikke får telestaten til at åbne helt.
        if self.duty >= SHUNT_STUCK_DUTY and error >= SHUNT_STUCK_ERROR:
            if self._high_since is None or temp - self._high_since[1] >= SHUNT_STUCK_RISE:
                self._high_since = (now, temp)
            elif now - self._high_since[0] >= SHUNT_STUCK_MINUTES * 60:
                self._stuck_until = now + SHUNT_RETRY_MINUTES * 60
                self._warn(
                    f"Shunt-telestaten i **{self.controller.name}** har været åben i {SHUNT_STUCK_MINUTES} min, "
                    f"uden at fremløbet er steget ({temp:.1f} °C). Den er lukket og prøver igen om "
                    f"{SHUNT_RETRY_MINUTES} min. Tjek føleren, telestaten og varmeforsyningen."
                )
                self._close(STATUS_STUCK)
        else:
            self._high_since = None
        return self.duty

    def adjust_target(self, now=None):
        """Flyt setpunktet efter rummenes behov (kan slås fra).

        Har gruppen et rum uden telestat, sætter rummenes PID'er setpunktet direkte (se _follow_pid).
        Ellers: op, når et rum har ventilen helt åben og er stadig under målet; ned, når alle ventiler har
        rigeligt at give af. Ellers stille.
        """
        from .pump import _active, minimum_supply

        now = time.time() if now is None else now
        if not self.follow_demand:
            self._auto_since = None
            self.leader = None
            return False
        rooms = [r for r in self.controller.rooms() if _active(r)]
        opened = [r for r in self.open_rooms() if r in rooms]
        if opened:
            self._auto_since = None
            return self._follow_pid(opened, rooms)
        self.leader = None
        if self.status != STATUS_RUN:
            self._auto_since = None
            return False
        if self._auto_since is None:
            self._auto_since = now
            return False
        if now - self._auto_since < SHUNT_AUTO_HOURS * 3600:
            return False
        self._auto_since = now
        old = self.target
        spare = bool(rooms) and all(float(r._pid_signal) <= SHUNT_AUTO_SPARE for r in rooms)
        if self.controller.advice_rooms:
            self.set_target(old + SHUNT_AUTO_STEP)
        elif spare:
            # Ikke lavere end det højeste gulvmål kræver
            lowest = minimum_supply(rooms)[0] or SHUNT_TARGET_MIN
            if old > lowest:
                self.set_target(max(lowest, old - SHUNT_AUTO_STEP))
        if self.target != old:
            _LOGGER.info("%s: shunt-setpunkt %s -> %s °C (efter behov)", self.controller.name, old, self.target)
        return self.target != old

    def _follow_pid(self, opened, rooms):
        """Rummenes PID'er sætter shuntens setpunkt, og det rum, der beder om mest, vinder.

        0 % er de almindelige rums højeste gulvindstilling + SUPPLY_MARGIN, 100 % er SHUNT_PID_SPAN grader
        højere. Bunden følger bevidst ikke kaskademålene, som ellers ville holde setpunktet oppe ved 0 %.
        Rummet uden telestat tæller fra 0 %. Et rum med egen telestat kan selv lukke af, så dets udgang
        tæller først over SHUNT_VALVE_FROM (derfra 0 %, helt åben 100 %): en ventil, der blot holder sin
        temperatur på 30 %, må ikke holde varmt vand oppe til rummet uden telestat.
        """
        def ready(room):
            # Lige efter en genstart har PID'en ikke regnet endnu, og uden føler er udgangen 0
            status = room._regulation_status or ""
            return (room._read_temp(room._floor_sensor) is not None
                    and "Initialiserer" not in status and "mangler" not in status)

        if not any(ready(r) for r in opened):
            return False                    # rummet uden telestat er ikke klar: behold setpunktet
        others = [r for r in rooms if r not in opened]
        if others:
            low = max(r.effective_floor_target for r in others) + SUPPLY_MARGIN
        else:
            low = max(r.effective_floor_target for r in opened)
        high = max(low, min(low + SHUNT_PID_SPAN, self.target_limit))

        def demand(room):
            signal = max(0.0, min(100.0, float(room._pid_signal)))
            if room in opened:
                return signal
            return max(0.0, (signal - SHUNT_VALVE_FROM) / (100.0 - SHUNT_VALVE_FROM) * 100.0)

        # Ved lige krav har rummet uden telestat forrang
        leader = max((r for r in rooms if ready(r)), key=lambda r: (demand(r), r in opened))
        self.leader = leader.name
        output = demand(leader)
        target = round(low + (high - low) * output / 100.0, 1)
        target = max(SHUNT_TARGET_MIN, min(self.target_limit, target))
        if abs(target - self.target) < 0.05:
            return False
        _LOGGER.debug("%s: shunt-setpunkt %s -> %s °C (%s: PID %.0f %%)",
                      self.controller.name, self.target, target, leader.name, output)
        self.set_target(target)
        return True

    def _warn(self, message):
        notify(self.hass, f"afh_shunt_valve_{self.controller.entry_id}",
               f"Gulvvarme: shunten i {self.controller.name}", message)

    # ------------------------------------------------------------------------- udgang

    async def _async_tick(self, _now=None):
        self.step()
        self.adjust_target()
        if self.duty <= 0:
            self._cancel_off()
            await self._async_valve(False)
        self.controller.publish()

    def _cancel_off(self):
        if self._off_unsub:
            self._off_unsub()
            self._off_unsub = None

    async def _async_pwm(self, _now=None):
        """Én PWM-periode: tænd i udgangens andel af perioden."""
        self._cancel_off()
        # Grænsen gælder også mellem reguleringsskridtene
        temp = self.flow()
        if temp is None or temp >= self.max_temp:
            self.step()
        on_seconds = SHUNT_PWM_SECONDS * self.duty / 100.0
        if on_seconds < 1.0:
            await self._async_valve(False)
            return
        await self._async_valve(True)
        if on_seconds <= SHUNT_PWM_SECONDS - 1.0:
            self._off_unsub = async_call_later(self.hass, on_seconds, self._async_pwm_off)

    async def _async_pwm_off(self, _now=None):
        self._off_unsub = None
        await self._async_valve(False)

    async def _async_valve(self, on):
        if self.conflict():
            return
        state = self.hass.states.get(self.valve)
        if state is not None and state.state == (STATE_ON if on else STATE_OFF):
            return
        await self.hass.services.async_call(
            "switch", "turn_on" if on else "turn_off", {"entity_id": self.valve}, blocking=False
        )
