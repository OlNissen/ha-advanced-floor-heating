/*
 * Advanced: ét dashboard med en fane til hver Advanced-integration, der er installeret.
 * Fanerne findes i Home Assistants entitetsliste, så nye rum og personer kommer med af sig selv.
 *
 * Kan udvides i dashboardets rå konfiguration (alt er valgfrit):
 *   strategy:
 *     type: custom:advanced
 *     persons:            # flere felter til personkortet, fx calendars; "entity" er personens status
 *       - entity: sensor.anna_status
 *         calendars: [{ entity: calendar.anna }]
 *     extra_cards:        # ekstra kort på en fane: house, rooms, heating, persons eller hot_tub
 *       house: []
 *     extra_views: []     # hele faner
 *
 * Filen er ens i alle integrationerne (se dashboard.py).
 */
const ADV_TEXT = {
  da: {
    house: "Hus", rooms: "Rum", persons: "Personer", tub: "Vildmarksbad",
    night: "Husets godnat", status: "Status", why: "Hvorfor", autoNight: "Automatisk godnat",
    empty: "Her er ikke noget endnu. Tilføj en af Advanced-integrationerne under **Indstillinger → Enheder og tjenester**.",
    now: "Badet nu", plan: "Bade i ugen", care: "Vandpleje", measure: "Mål vandet", use: "Forbrug", settings: "Indstillinger",
    water: "Vandet er", graph: "Strøm pr. dag", extra: "Vi vil bade: vælg dag og tid",
    tooHot: "## 🌡️ Vandet er for varmt\n**Bad ikke**, før det er kølet ned.",
    fault: "## ⚠️ Badet har en fejl\nFind årsagen, før du nulstiller fejlen.",
    trial: "**Prøvekørsel:** Styringen viser kun, hvad den ville gøre. Slå prøvekørsel fra under Indstillinger, når du vil have den til at styre badet.",
    relay: "🔥 **Varmerelæet er for varmt.** Få det tjekket. Lugter der brændt, så sluk på sikringen.",
    lid: "🧊 **Er låget glemt?** Badet taber varme meget hurtigere end normalt.",
    added: "## 🔴 Bad ikke endnu\nDer er hældt klor i. **Mål vandet**, før nogen går i.",
    high: "## 🔴 Bad ikke\nFor meget klor i vandet.", low: "## 🔴 Bad ikke\nFor lidt klor. Vandet er ikke desinficeret.",
    none: "## ⚪ Vandet er ikke målt\nMål vandet, før I går i.", old: "## 🟡 Mål vandet\nDet er over en uge siden sidst.",
    change: "## 🟡 Vandet skal skiftes", adjust: "## 🟡 pH eller alkalinitet skal justeres", fine: "## 🟢 Vandet er fint",
    measured: "Målt", chlorine: "klor",
    heating: "Varme", heatAlarm: "Problem i gulvvarmen", mode: "Husets tilstand", overview: "Overblik", pump: "Pumpe",
    room: "Rum", floor: "Gulv", valve: "Ventil", open: "åben", closed: "lukket", off: "fra", missing: "mangler",
    heatNote: "Målt/ønsket i °C · % er, hvor meget varme rummet beder om · 🪟 vindue åbent · ⚠️ problem",
  },
  en: {
    house: "House", rooms: "Rooms", persons: "People", tub: "Hot tub",
    night: "Good night", status: "Status", why: "Why", autoNight: "Automatic good night",
    empty: "Nothing here yet. Add one of the Advanced integrations under **Settings → Devices & services**.",
    now: "Right now", plan: "Baths this week", care: "Water care", measure: "Test the water", use: "Consumption", settings: "Settings",
    water: "Water temperature", graph: "Energy per day", extra: "We want to bathe: pick day and time",
    tooHot: "## 🌡️ The water is too hot\n**Do not bathe** until it has cooled down.",
    fault: "## ⚠️ The hot tub has a fault\nFind the cause before you reset it.",
    trial: "**Trial run:** The integration only shows what it would do. Turn trial off under Settings when you want it to control the tub.",
    relay: "🔥 **The heater relay is too hot.** Have it checked. If you smell burning, switch it off at the breaker.",
    lid: "🧊 **Is the lid off?** The tub is losing heat much faster than normal.",
    added: "## 🔴 Do not bathe yet\nChlorine has been added. **Test the water** before anyone gets in.",
    high: "## 🔴 Do not bathe\nToo much chlorine in the water.", low: "## 🔴 Do not bathe\nToo little chlorine. The water is not disinfected.",
    none: "## ⚪ The water has not been tested\nTest it before you get in.", old: "## 🟡 Test the water\nThe last test is over a week old.",
    change: "## 🟡 The water needs changing", adjust: "## 🟡 pH or alkalinity needs adjusting", fine: "## 🟢 The water is fine",
    measured: "Tested", chlorine: "chlorine",
    heating: "Heating", heatAlarm: "Floor heating problem", mode: "House mode", overview: "Overview", pump: "Pump",
    room: "Room", floor: "Floor", valve: "Valve", open: "open", closed: "closed", off: "off", missing: "missing",
    heatNote: "Measured/target in °C · % is how much heat the room asks for · 🪟 window open · ⚠️ problem",
  },
};
const ADV_DAYS = ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "loerdag", "soendag"];
const ADV_CARE = ["water_test", "filter_clean", "water_partial", "water_change"];
const ADV_VALUES = ["ph", "chlorine", "total_chlorine", "alkalinity", "hardness", "cyanuric", "bromine"];
const ADV_ADDED = ["add_chlorine", "add_tablets", "add_shock", "add_ph_minus", "add_ph_plus"];

class AdvancedDashboardStrategy extends HTMLElement {
  static async generate(config, hass) {
    const t = ADV_TEXT[(hass.language || "").startsWith("da") ? "da" : "en"];
    const all = Object.values(hass.entities).filter((e) => !e.hidden);
    const of = (platform, key) => all.filter((e) => e.platform === platform && e.translation_key === key);
    const sensors = (platform, key) => of(platform, key).filter((e) => e.entity_id.startsWith("sensor.")).map((e) => e.entity_id);
    const extra = config.extra_cards || {};

    const house = sensors("advanced_house_control", "status").map((entity) => ({ type: "custom:advanced-house-card", entity }));
    const rooms = sensors("advanced_room_control", "status")
      .map((entity) => ({ entity, name: this._name(hass, entity, "room") }))
      .sort((a, b) => a.name.localeCompare(b.name, hass.language, { numeric: true }))
      .map(({ entity }) => ({ type: "custom:advanced-room-card", entity }));
    const persons = this._persons(hass, all, sensors("advanced_person", "person_status"), config.persons || [])
      .map((p) => ({ type: "custom:advanced-persons-card", persons: [p] }));
    const night = this._night(t, all);
    (house.length ? house : persons).push(...night);

    const views = [];
    const add = (path, title, icon, cards) => {
      if (cards.length) views.push({ title, path, icon, type: "masonry", cards });
    };
    add("hus", t.house, "mdi:home", [...house, ...(extra.house || [])]);
    add("rum", t.rooms, "mdi:floor-plan", [...rooms, ...(extra.rooms || [])]);
    // Rummenes termostater fylder mest, så de ekstra kort står før dem
    const heating = this._heating(hass, t, all.filter((e) => e.platform === "advanced_floor_heating"));
    add("varme", t.heating, "mdi:radiator", [...heating.overview, ...(extra.heating || []), ...heating.rooms]);
    add("personer", t.persons, "mdi:account-group", [...persons, ...(extra.persons || [])]);
    const tubs = [...new Set(of("vildmarksbad", "status").map((e) => e.device_id))];
    tubs.forEach((device, i) => {
      const view = this._tub(hass, t, all.filter((e) => e.platform === "vildmarksbad" && e.device_id === device));
      if (i === 0 && (extra.hot_tub || []).length) view.sections.push({ type: "grid", cards: extra.hot_tub });
      views.push({ title: i ? `${t.tub} ${i + 1}` : t.tub, path: i ? `bad-${i + 1}` : "bad", icon: "mdi:hot-tub", ...view });
    });
    views.push(...(config.extra_views || []));
    if (!views.length) add("start", "Advanced", "mdi:home-automation", [{ type: "markdown", content: t.empty }]);
    return { title: "Advanced", views };
  }

  static _name(hass, id, attribute) {
    const s = hass.states[id];
    const entry = hass.entities[id];
    const device = entry && hass.devices[entry.device_id];
    return (s && s.attributes[attribute]) || (device && (device.name_by_user || device.name)) || id;
  }

  // "Advanced Hot Tub Næste bad" bliver til "Næste bad", så navnet kan være på en smal flise
  static _short(hass, id) {
    const s = hass.states[id];
    const device = `${this._name(hass, id)} `;
    const name = (s && s.attributes.friendly_name) || "";
    return name.startsWith(device) ? { name: name.slice(device.length) } : {};
  }

  // Personens telefon findes gennem de trackere, der er valgt på personen i Home Assistant
  static _phone(hass, all, person) {
    const s = hass.states[person];
    for (const tracker of (s && s.attributes.device_trackers) || []) {
      const entry = hass.entities[tracker];
      if (!entry || entry.platform !== "mobile_app" || !entry.device_id) continue;
      const own = all.filter((e) => e.device_id === entry.device_id && e.entity_id.startsWith("sensor.")).map((e) => e.entity_id);
      const battery = own.find((id) => hass.states[id] && hass.states[id].attributes.device_class === "battery");
      if (battery) return { battery, battery_state: own.find((id) => id.endsWith("_battery_state")) };
    }
    return {};
  }

  static _persons(hass, all, found, chosen) {
    const auto = Object.fromEntries(found.map((entity) => {
      const s = hass.states[entity];
      const person = s && s.attributes.person;
      const name = (hass.states[person] && hass.states[person].attributes.friendly_name) || this._name(hass, entity);
      return [entity, { name, entity, ...(person ? { person, ...this._phone(hass, all, person) } : {}) }];
    }));
    const listed = chosen.map((p) => ({ ...(auto[p.entity] || {}), ...p }));
    const rest = found.filter((id) => !chosen.some((p) => p.entity === id)).map((id) => auto[id])
      .sort((a, b) => a.name.localeCompare(b.name, hass.language));
    return [...listed, ...rest];
  }

  static _night(t, all) {
    return all.filter((e) => e.platform === "advanced_person" && e.translation_key === "night_status").map((status) => {
      const auto = all.find((e) => e.device_id === status.device_id && e.translation_key === "auto_night");
      const entity = status.entity_id;
      return { type: "entities", title: t.night, show_header_toggle: false, entities: [
        { entity, name: t.status },
        { type: "attribute", entity, attribute: "reason", name: t.why, icon: "mdi:information-outline" },
        ...(auto ? [{ entity: auto.entity_id, name: t.autoNight }] : []),
      ] };
    });
  }

  // Enhederne kendes på deres entiteter: et rum har en termostat, masteren en vælger, og resten er pumpegrupper
  static _heating(hass, t, entities) {
    const devices = new Map();
    for (const e of entities) devices.set(e.device_id, [...(devices.get(e.device_id) || []), e.entity_id]);
    const domain = (id) => id.split(".")[0];
    const order = ["select", "sensor", "binary_sensor", "number", "datetime", "switch"];
    const list = (ids) => ids.filter((id) => order.includes(domain(id)))
      .sort((a, b) => order.indexOf(domain(a)) - order.indexOf(domain(b)));
    const rooms = [], masters = [], pumps = [];
    for (const ids of devices.values()) {
      const climate = ids.find((id) => domain(id) === "climate");
      const name = this._name(hass, climate || ids[0]);
      if (climate) rooms.push({ name, climate, alarm: ids.find((id) => domain(id) === "binary_sensor") });
      else (ids.some((id) => domain(id) === "select") ? masters : pumps).push({ name, ids: list(ids) });
    }
    const byName = (a, b) => a.name.localeCompare(b.name, hass.language, { numeric: true });
    [rooms, masters, pumps].forEach((found) => found.sort(byName));

    const alarms = rooms.filter((r) => r.alarm);
    const cards = [];
    if (alarms.length) cards.push({ type: "conditional",
      conditions: [{ condition: "or", conditions: alarms.map((r) => ({ condition: "state", entity: r.alarm, state: "on" })) }],
      card: { type: "markdown", content: this._heatAlarms(t, alarms) } });
    for (const { name, ids } of masters) {
      cards.push({ type: "entities", title: name, show_header_toggle: false, entities: ids.map((entity) => ({
        entity, ...(domain(entity) === "select" && hass.states[entity]?.attributes.friendly_name === name
          ? { name: t.mode } : this._short(hass, entity)) })) });
    }
    if (rooms.length) cards.push({ type: "markdown", title: t.overview, content: this._heatTable(t, rooms) });
    for (const { name, ids } of pumps) {
      cards.push({ type: "entities", title: `${t.pump}: ${name}`, show_header_toggle: false,
        entities: ids.map((entity) => ({ entity, ...this._short(hass, entity) })) });
    }
    return { overview: cards, rooms: rooms.map(({ name, climate }) => {
      const valve = hass.states[climate]?.attributes.heater_switch;
      return { type: "custom:advanced-floor-heating-card", entity: climate, name, show_name: true,
        ...(typeof valve === "string" ? { switch_entity: valve } : {}) };
    }) };
  }

  static _heatRooms(rooms) {
    return `{% set rooms = ${JSON.stringify(rooms.map((r) => [r.name.replace(/[|{}<>]/g, " "), r.climate]))} %}`;
  }

  static _heatAlarms(t, rooms) {
    return `${this._heatRooms(rooms)}<ha-alert alert-type="error" title="${t.heatAlarm}">
{% for name, c in rooms if state_attr(c, 'alarm') %}<b>{{ name }}:</b> {{ (state_attr(c, 'alarms') or []) | join(', ') }}<br>{% endfor %}
</ha-alert>`;
  }

  static _heatTable(t, rooms) {
    return `${this._heatRooms(rooms)}
{% macro tal(v) %}{{ '%g' | format(v | float | round(1)) if v is number else '–' }}{% endmacro %}
| | ${t.room} | ${t.floor} | % | ${t.valve} |
|:--|:-:|:-:|--:|:-:|
{% for name, c in rooms -%}
{%- set a = states[c].attributes if states[c] else {} -%}
{%- set gulv = a.get('floor_sensor') and states(a.floor_sensor) in ['unavailable', 'unknown'] -%}
{%- set ventil = states(a.heater_switch) if a.get('heater_switch') is string else '' -%}
| {{ '⚠️ ' if a.get('alarm') or a.get('room_sensor_problem') or gulv }}{{ name }}{{ ' 🪟' if a.get('window_open') }} \
| {% if a.get('room_sensor') %}{{ tal(a.get('room_temperature')) }}/{{ tal(a.get('room_target_temperature')) }}{% else %}–{% endif %} \
| {% if gulv %}${t.missing}{% elif a.get('floor_sensor') %}{{ tal(a.get('floor_temperature')) }}/{{ tal(a.get('floor_target_temperature')) }}{% else %}–{% endif %} \
| {{ '${t.off}' if is_state(c, 'off') else (a.get('control_output') or 0) | round(0) | int }} \
| {{ {'on': '${t.open}', 'off': '${t.closed}'}.get(ventil, '–') }} |
{% endfor %}

<sub>${t.heatNote}</sub>`;
  }

  static _tub(hass, t, entities) {
    const ids = Object.fromEntries(entities.map((e) => [`${e.entity_id.split(".")[0]}.${e.translation_key}`, e.entity_id]));
    const status = ids["sensor.status"];
    const water = hass.states[status] && hass.states[status].attributes.temperatur_sensor;
    const full = { grid_options: { columns: "full" } };
    const when = (key, condition) => ({ visibility: [{ entity: ids[key], ...condition }] });
    const is = (key, state) => when(key, { condition: "state", state });
    const short = (id) => this._short(hass, id);
    const tile = (key, options = {}) => (ids[key] ? [{ type: "tile", entity: ids[key], ...short(ids[key]), ...options }] : []);
    const note = (key, content, visible) => (ids[key] ? [{ type: "markdown", content, ...full, ...visible }] : []);
    const rows = (keys) => keys.filter((k) => ids[k]).map((k) => ({
      type: "conditional", conditions: [{ entity: ids[k], state_not: "unavailable" }], row: { entity: ids[k], ...short(ids[k]) } }));
    const list = (keys) => {
      const found = rows(keys);
      return found.length ? [{ type: "entities", show_header_toggle: false, entities: found, ...full }] : [];
    };
    const section = (title, icon, cards) => ({ type: "grid", cards: [{ type: "heading", heading: title, icon }, ...cards] });

    const tooHot = water ? [{ type: "markdown", content: t.tooHot, ...full,
      visibility: [{ condition: "numeric_state", entity: water, above: 41.2 }] }] : [];
    const gauge = water ? [{ type: "gauge", entity: water, name: t.water, min: 10, max: 42, needle: true, ...full,
      segments: [{ from: 10, color: "#2196f3" }, { from: 36, color: "#ffb300" }, { from: 39, color: "#43a047" }] }] : [];
    const quality = ids["sensor.measurement_log"] ? note("sensor.last_chlorine", this._quality(t, ids),
      when("sensor.last_chlorine", { condition: "state", state_not: "unavailable" })) : [];

    return { type: "sections", max_columns: 3, sections: [
      section(t.now, "mdi:hot-tub", [
        ...tooHot,
        ...note("binary_sensor.fault", t.fault, is("binary_sensor.fault", "on")),
        ...(ids["binary_sensor.fault"] ? tile("button.reset_fault", { ...full, ...is("binary_sensor.fault", "on") }) : []),
        ...note("sensor.relay", t.relay, is("sensor.relay", "for_varm")),
        ...note("sensor.lid_ratio", t.lid, when("sensor.lid_ratio", { condition: "numeric_state", above: 160 })),
        ...note("switch.trial", t.trial, is("switch.trial", "on")),
        ...quality, ...gauge,
        ...tile("switch.bathing", { ...full, color: "orange", tap_action: { action: "toggle" } }),
        ...tile("sensor.status"), ...tile("sensor.ready_time"),
        ...tile("sensor.next_bath"), ...tile("sensor.next_heat"),
        ...tile("number.target", { ...full, features: [{ type: "numeric-input", style: "buttons" }] }),
        ...tile("select.mode", { ...full, features: [{ type: "select-options" }] }),
      ]),
      section(t.plan, "mdi:calendar-clock", [
        ...tile("datetime.extra", { ...full, name: t.extra }),
        ...ADV_DAYS.flatMap((day) => [...tile(`switch.day_${day}`, { tap_action: { action: "toggle" } }), ...tile(`time.time_${day}`)]),
      ]),
      section(t.care, "mdi:water-check", [
        ...tile("sensor.water_wear", full),
        ...list(ADV_CARE.flatMap((k) => [`sensor.${k}_due`, `button.${k}_done`])),
      ]),
      section(t.measure, "mdi:test-tube", [
        ...list([...ADV_VALUES.map((k) => `number.value_${k}`), ...ADV_ADDED.map((k) => `number.${k}`), "number.bathers", "button.save_measurement"]),
      ]),
      section(t.use, "mdi:cash", [
        ...tile("sensor.cost_today"), ...tile("sensor.cost_week"), ...tile("sensor.cost_month"), ...tile("sensor.forecast_cost"),
        ...(ids["sensor.energy_today"] ? [{ type: "statistics-graph", title: t.graph, entities: [ids["sensor.energy_today"]],
          chart_type: "bar", period: "day", days_to_show: 14, stat_types: ["change"], hide_legend: true, ...full }] : []),
      ]),
      section(t.settings, "mdi:cog", [
        ...list(["switch.trial", "switch.empty", "switch.vacation", "date.vacation_from", "date.vacation_back",
          "switch.ready_notice", "number.duration", "number.smart_min", "number.max_price", "switch.cheap_boost", "button.mix"]),
      ]),
    ].filter((s) => s.cards.length > 1) };
  }

  // Samme regler som i vildmarksbadets eget dashboard: kun målinger efter sidste vandskift tæller
  static _quality(t, ids) {
    return `{% set changed = states('${ids["date.water_changed"] || "date.none"}') %}
{% set changed = '' if changed in ['unknown', 'unavailable'] else changed %}
{% set ns = namespace(cl=none, dato=none, ph=none, alk=none, added=false) %}
{% for row in state_attr('${ids["sensor.measurement_log"]}', 'maalinger') or [] if row.dato >= changed %}
{% if ns.cl is none %}
{% if row.get('add_chlorine') or row.get('add_shock') or row.get('add_tablets') %}{% set ns.added = true %}{% endif %}
{% if 'chlorine' in row %}{% set ns.cl = row.chlorine %}{% set ns.dato = row.dato %}{% endif %}
{% endif %}
{% if ns.ph is none and 'ph' in row %}{% set ns.ph = row.ph %}{% endif %}
{% if ns.alk is none and 'alkalinity' in row %}{% set ns.alk = row.alkalinity %}{% endif %}
{% endfor %}
{% if ns.added %}
${t.added}
{% elif ns.cl is not none and ns.cl > 5 %}
${t.high}
{% elif ns.cl is not none and ns.cl < 1 %}
${t.low}
{% elif ns.cl is none %}
${t.none}
{% elif (now().date() - as_datetime(ns.dato).date()).days > 7 %}
${t.old}
{% elif states('${ids["sensor.water_wear"] || "sensor.none"}') | int(0) >= 100 %}
${t.change}
{% elif (ns.ph is not none and (ns.ph < 7.0 or ns.ph > 7.6)) or (ns.alk is not none and (ns.alk < 80 or ns.alk > 120)) %}
${t.adjust}
{% else %}
${t.fine}
{% endif %}
{% if ns.dato %}

${t.measured} {{ ns.dato }}: ${t.chlorine} {{ '%g' % ns.cl }}{% if ns.ph is not none %}, pH {{ '%g' % ns.ph }}{% endif %}
{% endif %}`;
  }
}

// Home Assistant udskifter elementlisten under opstart. Meldes kortet til før det, bliver det glemt igen.
const advReady = Promise.race([customElements.whenDefined("home-assistant"), new Promise((done) => { setTimeout(done, 3000); })]);
advReady.then(() => {
  if (!customElements.get("ll-strategy-dashboard-advanced")) {
    customElements.define("ll-strategy-dashboard-advanced", AdvancedDashboardStrategy);
  }
});
