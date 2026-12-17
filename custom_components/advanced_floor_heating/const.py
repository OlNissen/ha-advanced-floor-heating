"""Constants for the Advanced Floor Heating integration."""

DOMAIN = "advanced_floor_heating"

# Configuration Keys
CONF_ROOM_SENSOR = "room_sensor"
CONF_FLOOR_SENSOR = "floor_sensor"
CONF_HEATER_SWITCH = "heater_switch"
CONF_CASCADE = "cascade"                # rummet flytter gulvets mål, og PID'en regulerer efter gulvet (standard: til)
CONF_VALVE_REMOVED = "valve_removed"     # telestaten er taget af: kredsen står altid åben, kontakten styres ikke
CONF_PUMP_SWITCH = "pump_switch"
CONF_MAX_FLOOR_TEMP = "max_floor_temp"
CONF_WINDOW_SENSOR = "window_sensor"

# Defaults
DEFAULT_MAX_FLOOR_TEMP = 32.0

# Ventilmotion: åbn ventilen kort, hvis den ikke har været åben i så mange dage (0 = slået fra)
CONF_VALVE_EXERCISE_DAYS = "valve_exercise_days"
DEFAULT_VALVE_EXERCISE_DAYS = 7
# Samme som IHC-programmet: 3 cyklusser, hver 10 min åben og 10 min lukket
VALVE_EXERCISE_CYCLES = 3
VALVE_EXERCISE_PHASE_SECONDS = 600

# Operating Modes (Presets)
# Note: These must match the strings used in climate.py exactly
PRESET_ROOM_ONLY = "Kun Rum"
PRESET_FLOOR_ONLY = "Kun Gulv"
PRESET_BOTH_1_MET = "Rum & Gulv (1 Opfyldt)"
PRESET_BOTH_BOTH_MET = "Rum & Gulv (Begge Opfyldt)"
CASCADE_KP = 1.5            # gulvmålet stiger så mange grader pr. grads rumfejl
CASCADE_TI_HOURS = 2.0      # ... og I-leddet fylder op over så mange timer (rummet er langsomt)

# Attributes
ATTR_PID_SIGNAL = "pid_signal"
ATTR_CURRENT_PRIORITY = "current_priority_sensor"

# ---------------------------------------------------------------- Master (som i IHC)
# Et config-entry kan vaere et rum (standard) eller husets Master. Masteren sender
# husets tilstand ud til alle rum; hvert rum kan overstyre den med sin egen "Tilstand".
CONF_ENTRY_TYPE = "entry_type"
TYPE_ROOM = "room"
TYPE_MASTER = "master"
MASTER_KEY = "master"  # noegle i hass.data[DOMAIN]
DEFAULT_MASTER_NAME = "Gulvvarme Master"

MODE_OCCUPIED = "Beboet"       # rummet regulerer efter sine egne setpunkter
MODE_UNOCCUPIED = "Ubeboet"    # rum- og gulv-setpunkt saenkes, saa rummet holder "Ubeboet temperatur"
MODE_FROST = "Frostsikker"     # som Ubeboet, men holder kun "Frost temperatur"
MODE_OFF = "Slukket"           # ingen varme (ventilmotion koerer stadig)
HOUSE_MODES = [MODE_OCCUPIED, MODE_UNOCCUPIED, MODE_FROST, MODE_OFF]
MODE_FOLLOW = "Fælles"         # kun for rum: foelg Masteren
ROOM_MODE_OPTIONS = [MODE_FOLLOW] + HOUSE_MODES

DEFAULT_UNOCCUPIED_TEMP = 19.0
DEFAULT_FROST_TEMP = 16.0

# Udekompensation (valgfri; ke = 0 -> slaaet fra) og gamle foelere
CONF_OUTDOOR_SENSOR = "outdoor_sensor"   # sat paa Masteren
CONF_OUTDOOR_KE = "outdoor_ke"           # sat paa hvert rum, % udgang pr. grad (maal - ude)
CONF_STALE_HOURS = "stale_hours"         # foeler uden opdatering i saa mange timer -> mangler (0 = fra)
DEFAULT_STALE_HOURS = 0

# Alarmer
# Blød gulvgrænse: nær maks. gulvtemperatur regulerer PID'en efter gulvet i stedet for at slå fra og til
FLOOR_LIMIT_MARGIN = 0.3      # gulvet holdes så mange grader under maks.; det hårde stop ved maks. gælder stadig
STATUS_FLOOR_LIMIT = "Gulvgrænse"
# Er gulvet over holdepunktet, tages I-leddet hurtigt ned, så udgangen ikke bliver hængende højt og
# rammer det hårde stop igen og igen (%-point udgang pr. time pr. grad over holdepunktet)
FLOOR_UNWIND_RATE = 60.0

# Målinger uden for dette område er følerfejl (fx -157 °C eller 85 °C) og tæller ikke
TEMP_VALID_MIN = -30.0
TEMP_VALID_MAX = 60.0

STUCK_VALVE_MINUTES = 90      # fuld udgang saa laenge uden at gulvet stiger ...
STUCK_VALVE_MIN_RISE = 0.5    # ... mindst saa mange grader
SUPPLY_MARGIN = 3.0           # shuntens fremloeb skal vaere mindst saa mange grader over gulvmaalet, ellers ingen "ventil fast"-alarm
SENSOR_ALARM_MINUTES = 15     # foeler (eller telestat) maa mangle saa laenge, foer det er en alarm
BATTERY_LOW = 15.0            # % - alarm under denne ...
BATTERY_OK = 20.0             # ... og i orden igen fra denne

# Kontrol af kommandoer til telestaten (PWM-tiderne er uaendrede)
VERIFY_DELAY_SECONDS = 5      # saa laenge faar kontakten til at melde den nye tilstand (3 tjek = 15 s, saa det naas inden for en kort PWM-fase)
VERIFY_RETRIES = 2            # saa mange gensendelser, foer det er en alarm

# Sommerstop (graensen saettes paa Masteren; 0 = fra)
SUMMER_TAU_HOURS = 24.0       # udetemperaturen midles over ca. et doegn
SUMMER_MIN_AGE_HOURS = 6.0    # saa meget historik kraeves, foer varmen kan stoppes
SUMMER_HYSTERESIS = 1.0       # varmen taendes igen, naar middelet er saa mange grader under graensen
CONF_SUMMER_APPLIES = "summer_stop"   # paa et rum: gaelder sommerstop for rummet (standard ja)
STATUS_SUMMER = "Sommerstop (Slukket)"

# Ferie: forvarmning foer hjemkomst
PREHEAT_MARGIN_HOURS = 1.0    # laegges oven i det beregnede
PREHEAT_MAX_HOURS = 72
MASTER_TICK_MINUTES = 5

# Laert varmemodel
THERMAL_WINDOW_MINUTES = 30
THERMAL_MAX_WINDOWS = 1000          # ca. 20 doegn
THERMAL_MAX_DELAY_WINDOWS = 24      # op til 12 timers forsinkelse i gulvet
THERMAL_MIN_WINDOWS = 48
THERMAL_MIN_HEATING = 8             # vinduer med ventilen mest aaben
THERMAL_MIN_IDLE = 8                # vinduer med ventilen mest lukket
THERMAL_FALLBACK_RATE = 0.25        # °C pr. time, indtil modellen er laert
THERMAL_SAVE_DELAY = 600

# Tavs batterifoeler: ingen af enhedens vaerdier har aendret sig i saa mange timer (0 = fra).
# HA's MQTT-foelere opdaterer kun tidsstemplet, naar en vaerdi aendrer sig, saa graensen skal vaere rummelig.
CONF_SILENT_HOURS = "silent_hours"
DEFAULT_SILENT_HOURS = 12.0

# Reserve-rumfoeler: tager over, naar den almindelige rumfoeler mangler
CONF_BACKUP_SENSOR = "backup_room_sensor"

# Vaern mod hurtige stigninger paa rumfoeleren (sol paa foeleren, TV foran den)
CONF_SPIKE_GUARD = "spike_guard"
SPIKE_RISE = 0.4            # saa mange grader ...
SPIKE_WINDOW_MIN = 30       # ... inden for saa mange minutter er et hop
SPIKE_HISTORY_HOURS = 3     # niveauet foer hoppet maa ikke ligge under snittet saa langt tilbage
SPIKE_RELEASE = 0.15        # foeleren stoles paa igen, naar den er saa taet paa vaerdien fra foer
SPIKE_MAX_HOURS = 6         # og senest efter saa mange timer

# Skimmelrisiko (kraever en fugtfoeler valgt paa rummet)
CONF_HUMIDITY_SENSOR = "humidity_sensor"
MOLD_FRSI = 0.7               # DIN 4108-2: temperaturfaktor for den koldeste vaeg
MOLD_ALARM_RH = 80.0
MOLD_CLEAR_RH = 75.0
MOLD_HOLD_MINUTES = 60

# ---------------------------------------------------------------- Ude-kilde, prognose og sol
CONF_WEATHER_ENTITY = "weather_entity"     # sat paa Masteren (weather.*)
CONF_FORECAST_HOURS = "forecast_hours"     # hvor mange timer frem prognosen midles over
DEFAULT_FORECAST_HOURS = 4
CONF_SOLAR_GAIN = "solar_gain"             # sat paa hvert rum: % udgang fratrukket ved fuld sol (ks)

SOURCE_MEASURED = "Måling"
SOURCE_FORECAST = "Prognose"
SOURCE_BOTH = "Begge"
OUTDOOR_SOURCES = [SOURCE_MEASURED, SOURCE_FORECAST, SOURCE_BOTH]
DEFAULT_OUTDOOR_SOURCE = SOURCE_MEASURED

FORECAST_REFRESH_MINUTES = 30
FORECAST_MAX_AGE_HOURS = 3       # aeldre prognose bruges ikke
SOLAR_FULL_ELEVATION = 30.0      # solhoejde (grader), hvor solen regnes for "fuld"

# ---------------------------------------------------------------- Koblede rum
CONF_LINKED_ROOMS = "linked_rooms"     # climate-entiteter i samme luftrum (hvert rum vælger selv)
CONF_LINK_WEIGHT = "link_weight"       # rummets vægt i det fælles middel (f.eks. m2)
DEFAULT_LINK_WEIGHT = 1.0

# ---------------------------------------------------------------- Gennemgang, udsving og AI
REVIEW_KEY = "review"                       # noegle i hass.data[DOMAIN]
CONF_REVIEW_DAYS = "review_days"            # paa Masteren: foreslaa foerste gennemgang efter saa mange dages drift
DEFAULT_REVIEW_DAYS = 14
CONF_ALLOW_AI_CHANGES = "allow_ai_changes"  # paa Masteren: maa en AI aendre indstillinger direkte (standard nej)
REVIEW_REPEAT_DAYS = 30                     # ny gennemgang foreslaas, naar den sidste er saa gammel
HUNT_WINDOW_HOURS = 24
HUNT_BAND = 0.2                             # graders hysterese om setpunktet
HUNT_MIN_CROSSINGS = 6                      # skift mellem for koldt/for varmt i vinduet
HUNT_MIN_OUTPUT_SWING = 40.0                # procentpoint mellem laveste og hoejeste udgang
HUNT_NOTIFY_COOLDOWN_DAYS = 7
HUNT_MIN_RUNNING_DAYS = 2                   # ingen udsvings-besked de foerste dage
EVENT_REVIEW = "advanced_floor_heating_review_suggested"
# Graenser for AI-forslag (mindre aendringer ad gangen)
PARAM_BOUNDS = {
    "kp": (0.0, 200.0), "ki": (0.0, 200.0), "kd": (0.0, 200.0),
    "outdoor_ke": (0.0, 5.0), "solar_gain": (0.0, 100.0), "link_weight": (0.1, 1000.0),
}
PARAM_MAX_FACTOR = 4.0   # kp/ki/kd maa hoejst ganges/divideres med dette pr. forslag

# ---------------------------------------------------------------- Pumpegruppe (pumpestyring + shunt-raad)
TYPE_PUMP = "pump_group"
CONF_GROUP_ROOMS = "group_rooms"            # climate-entiteter i gruppen
CONF_PUMP_SWITCHES = "pump_switches"        # switches der taender pumpen (IHC "pumpestyring")
CONF_PUMP_FEEDBACK = "pump_feedback"        # binary_sensor: koerer pumpen? (valgfri, bruges til motion)
CONF_SHUNT_SENSOR = "shunt_sensor"          # sensor: shuntens fremloeb (valgfri, kun til visning/besked)
CONF_PUMP_STOP_MINUTES = "pump_stop_minutes"
DEFAULT_PUMP_STOP_MINUTES = 5               # som IHC: pumpen staar 5 min efter sidste ventil lukkede
CONF_PUMP_MOTION_DAYS = "pump_motion_days"
DEFAULT_PUMP_MOTION_DAYS = 7                # motion, hvis pumpen ikke har koert i saa mange dage (0 = fra)
PUMP_MIN_OUTPUT = 1.0        # % udgang, der tæller som varmekald (PWM'en tænder ikke under 1 %)
PUMP_MOTION_MINUTES = 5
PUMP_MOTION_HOUR = 3

# Valgfri regulering af shuntens fremløb med en telestat (kræver også fremløbsføleren)
CONF_SHUNT_VALVE = "shunt_valve"            # switch: telestaten på shunten (strømløst lukket)
CONF_SHUNT_MAX = "shunt_max"                # luk altid ved dette fremløb
CONF_SHUNT_KP = "shunt_kp"                  # %-point pr. grad
CONF_SHUNT_KI = "shunt_ki"                  # %-point pr. minut pr. grad
DEFAULT_SHUNT_MAX = 40.0
DEFAULT_SHUNT_KP = 1.0
DEFAULT_SHUNT_KI = 0.04
DEFAULT_SHUNT_TARGET = 30.0
SHUNT_TARGET_MIN = 20.0
SHUNT_TARGET_MAX = 45.0
SHUNT_MAX_MARGIN = 3.0       # setpunktet er mindst så meget under grænsen, og der åbnes først igen herunder
SHUNT_PWM_SECONDS = 30       # samme periode som rummenes telestater
SHUNT_INTERVAL_SECONDS = 60
SHUNT_STUCK_MINUTES = 20     # åben så længe, langt under setpunktet og uden stigning -> luk
SHUNT_STUCK_ERROR = 3.0      # "langt under": så mange grader
SHUNT_STUCK_DUTY = 40.0      # "åben": mindst så meget udgang (en telestat åbner først omkring 25-40 %)
SHUNT_RAMP_FAST = 1.0        # opstart under knækket (ingen telestat har åbnet endnu)
SHUNT_RAMP_KNEE = 25.0
SHUNT_RAMP = 0.25            # opstart: %-point pr. minut oven i I-leddet, indtil fremløbet reagerer
SHUNT_RAMP_ERROR = 0.5       # ... kun når fremløbet er så meget under setpunktet
SHUNT_RAMP_RISE = 0.5        # ... og så snart det er steget så meget, overtager reguleringen
SHUNT_RAMP_MAX = 45.0
SHUNT_BACKOFF = 8.0          # dødgang: træk I-leddet så meget tilbage, når telestaten har åbnet
SHUNT_OVERSHOOT = 3.0        # så meget over setpunktet: luk helt, vent ikke på PI'en
SHUNT_DOWN_FACTOR = 2.0      # I-leddet går så mange gange hurtigere ned end op
SHUNT_BRAKE = 6.0            # tidlig opbremsning: %-point fra udgangen pr. grad/minut, fremløbet stiger
SHUNT_BRAKE_MAX = 10.0
SHUNT_BRAKE_BELOW = 3.0      # ... først så tæt på setpunktet (opstart fra koldt bremses ikke)
SHUNT_STUCK_RISE = 1.0
SHUNT_COLD_MINUTES = 3       # lukket saa laenge: telestaten er kold og lang tid om at aabne igen
SHUNT_WARM_MINUTES = 25      # saa laenge holdes udgangen hoejst paa arbejdspunktet, mens den varmer op
SHUNT_WARM_RISE = 1.0        # ... og saa meget stigning viser, at den har aabnet
SHUNT_RETRY_MINUTES = 60
SHUNT_AUTO_HOURS = 6         # "følg behov": højst et skridt så ofte
SHUNT_AUTO_SPARE = 45.0      # alle ventiler højst så meget åbne: fremløbet kan sænkes
SHUNT_AUTO_STEP = 0.5        # små, sjældne skridt: større giver savtakkede gulve
SHUNT_VIEW_SLACK = 1.5       # naar HA styrer shunten, svinger fremloebet om setpunktet: saa meget under er stadig i orden
SHUNT_PID_SPAN = 10.0        # rum uden telestat: dets PID (0-100 %) flytter setpunktet saa mange grader
SHUNT_VALVE_FROM = 70.0      # rum med egen telestat traekker først shunten op, naar udgangen er over saa mange %
OPEN_ROOM_HYSTERESIS = 0.5   # rum uden telestat: shunten åbner igen, når gulvet er så meget under maks.
ADVICE_UP_HOURS = 3                         # "Skru op" skal have holdt saa laenge foer der gives besked
ADVICE_DOWN_HOURS = 6
ADVICE_COOLDOWN_HOURS = 24
ADVICE_OUTPUT_HIGH = 95.0                   # ventilen regnes for "helt aaben"
ADVICE_OUTPUT_LOW = 25.0
ADVICE_SHORT = 0.3                          # grader under maal
ADVICE_FLOOR_HEADROOM = 3.0                 # gulvet maa hoejst vaere saa mange grader over sit maal
ADVICE_LOW_SHARE = 0.7
EVENT_SHUNT_ADVICE = "advanced_floor_heating_shunt_advice"

# Farvezoner til målerne (beregnes af styringen, så dashboardet viser det samme, som den mener)
SHUNT_BAND = 10.0          # det grønne område går fra mindste fremløb og så mange grader op
SHUNT_STEP = 2.0           # rådet er at skrue ca. så mange grader, så det grønne område flyttes tilsvarende
COLOR_GREEN = "#43a047"
COLOR_ORANGE = "#ffa600"
COLOR_RED = "#db4437"
COLOR_GREY = "#9e9e9e"

# ---------------------------------------------------------------- Notifikationer (paa Masteren) og pumpegruppe pr. rum
CONF_NOTIFY_IN_HA = "notify_in_ha"          # vis beskeder som HA-notifikation (standard ja)
CONF_NOTIFY_MOBILES = "notify_mobiles"      # notify-services (mobile_app_...) der faar en push
CONF_PUMP_GROUP = "pump_group"              # paa et rum: hvilken pumpegruppe (entry_id) det hoerer til
CONF_ROOM_PUMP_SWITCH = "pump_switch"       # paa et rum: kontakten der taender pumpen for dette rum
