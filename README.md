# Home Assistant Templates & Automations

> **Disclaimer:** This codebase was entirely written by [Claude](https://www.anthropic.com/claude) (Anthropic's AI assistant) under human supervision.

A collection of Jinja2 templates and YAML automations for [Home Assistant](https://www.home-assistant.io/), together with a lightweight Python test harness that lets you unit-test both without a running HA instance.

## Table of contents

- [Template groups](#template-groups)
  - [Greeting](#greeting-templatesgreeting)
  - [Weather](#weather-templatesweather)
  - [Family Calendar](#family-calendar-templatesfamily_calendar)
  - [Integration: Morning Summary](#integration-morning-summary-templatesgreeting_day_summaryjinja)
  - [Battery-powered Sensors](#battery-powered-sensors-templatesbattery_sensors)
  - [Humidity](#humidity-templateshumidity)
- [Automations](#automations)
  - [Solar Priority Manager](#solar-priority-manager-automationssolar_priority_manageryaml)
  - [Pebble Index O1 Assistant](#pebble-index-o1-assistant-automationspebble_index_o1_assistantyaml)
- [Deploying to Home Assistant](#deploying-to-home-assistant)
  - [Precondition: File Editor app](#precondition-file-editor-app)
  - [Setting up the custom_templates directory](#setting-up-the-custom_templates-directory)
  - [Copying the templates](#copying-the-templates)
  - [Copying the automations](#copying-the-automations)
  - [Reloading custom templates](#reloading-custom-templates)
  - [Verifying the deployment](#verifying-the-deployment)
- [Automated deployment](#automated-deployment)
  - [How it works](#how-it-works)
  - [Precondition: Terminal & SSH app](#precondition-terminal--ssh-app)
  - [Local deploy script](#local-deploy-script)
  - [GitHub Actions auto-deploy](#github-actions-auto-deploy)
  - [Samba alternative](#samba-alternative)
- [Developer guide](#developer-guide)
  - [Prerequisites](#prerequisites)
  - [Local setup](#local-setup)
  - [Running the tests](#running-the-tests)
  - [VSCode setup](#vscode-setup)
  - [CI](#ci)

## Template groups

### Greeting (`templates/greeting/`)

| Template | Purpose |
|---|---|
| `greeting.jinja` | Produces a German-language time-of-day greeting with the current time |

**Input:** the current time via HA's `now()` global.

**Output examples:**

| Time range | Output |
|---|---|
| before 11:00 | `Guten Morgen, es ist 5Uhr 55.` |
| 11:00 – 12:59 | `Guten Mittag, es ist 11Uhr 30.` |
| 13:00 – 17:59 | `Guten Nachmittag. es ist 15Uhr 5.` |
| 18:00 and later | `Guten Abend, es ist 20Uhr 0.` |

**Home Assistant usage:**

```yaml
action: notify.mobile_app
data:
  message: >
    {% include 'greeting.jinja' %}
```

---

### Weather (`templates/weather/`)

| Template | Purpose |
|---|---|
| `daily_weather_summary.jinja` | Produces a German-language summary of today's weather condition and high temperature |
| `daily_rain_summary.jinja` | Produces a German-language rain summary for the day based on an hourly forecast |
| `evening_cooling.jinja` | Reports from which hour the outside temperature stays below a configurable threshold in the evening |

**`daily_weather_summary.jinja`**

Input: the `forecast` list from a `weather.get_forecasts` action call (daily resolution). Uses `forecast[0]` (today's entry).

Optional variable `daily_max_temperature`: overrides the high temperature taken from `forecast[0].temperature`. The morning summary sets it so the weather line and `evening_cooling.jinja` use the same value.

**Output examples:**

| Scenario | Output |
|---|---|
| Cloudy, 8.8 °C | `Das Wetter ist aktuell bewölkt und es wird höchstens 8.8 Grad warm.` |

**Condition mapping (HA condition → German):**

| HA condition | German |
|---|---|
| `clear-night` | eine klare Nacht |
| `cloudy` | bewölkt |
| `exceptional` | außergewöhnlich |
| `fog` | neblig |
| `hail` | Hagel |
| `lightning` | Gewitter |
| `lightning-rainy` | Gewitter mit Regen |
| `partlycloudy` | Teilweise bewölkt |
| `pouring` | Starker Regen |
| `rainy` | regnerisch |
| `snowy` | Schnee |
| `snowy-rainy` | Schneeregen |
| `sunny` | sonnig |
| `windy` / `windy-variant` | windig |

**Home Assistant usage:**

```yaml
action: weather.get_forecasts
target:
  entity_id: weather.forecast_home
data:
  type: daily
response_variable: daily_forecast

action: notify.mobile_app
data:
  message: >
    {% set forecast = daily_forecast['weather.forecast_home']['forecast'] %}
    {% include 'daily_weather_summary.jinja' %}
```

---

**`daily_rain_summary.jinja`**

Input: the `forecast` list from a `weather.get_forecasts` action call (hourly resolution).

**Output examples:**

| Scenario | Output |
|---|---|
| No precipitation at all | `Heute bleibt es trocken` |
| No precipitation today, rain tomorrow | `Heute bleibt es trocken` |
| Rain in one window | `Heute regnet es von 10 bis 12 Uhr` |
| Rain in multiple windows | `Heute regnet es von 10 bis 12 Uhr und von 14 bis 16 Uhr` |
| Rain all day | `Heute regnet es den ganzen Tag` |

**Home Assistant usage:**

```yaml
action: weather.get_forecasts
target:
  entity_id: weather.forecast_home
data:
  type: hourly
response_variable: hourly_forecast

action: notify.mobile_app
data:
  message: >
    {% set forecast = hourly_forecast['weather.forecast_home']['forecast'] %}
    {% include 'daily_rain_summary.jinja' %}
```

---

**`evening_cooling.jinja`**

Reports from which hour the outside temperature will stay below a configurable threshold in the evening. Useful for deciding when to open windows to cool a room. Renders nothing if the temperature never drops below the threshold that evening, or if the day's maximum temperature (`daily_max_temperature`, when given) is already below the threshold — then there is nothing to cool down.

**Input:** the `forecast` list from a `weather.get_forecasts` action call (hourly resolution).

**Variables:**

| Variable | Default | Description |
|---|---|---|
| `temperature_threshold` | `21` | Temperature in °C below which the evening is considered cool enough |
| `evening_start` | `18` | First hour of the evening window (24 h) |
| `daily_max_temperature` | *(unset)* | Today's maximum temperature in °C. If below `temperature_threshold`, the template renders nothing. Unset → this check is skipped |

**Output examples:**

| Scenario | Output |
|---|---|
| Temperature drops below 21 °C at 20:00 | `Ab 20 Uhr bleibt es unter 21 Grad.` |
| Temperature dips below then rises, finally cool at 22:00 | `Ab 22 Uhr bleibt es unter 21 Grad.` |
| Temperature never drops below threshold | *(empty — no output)* |
| Daily max below threshold | *(empty — no output)* |

**Timezone handling:** forecast `datetime` values are piped through HA's `as_local` filter before the date and hour are extracted. This means all comparisons happen in your configured local timezone, not UTC. Without this, UTC forecast entries late in the evening (e.g. 22:00–23:00 UTC in a UTC+2 timezone) would be treated as "today" even though they represent midnight or 01:00 the next local day — and if those entries happened to be warm, they would incorrectly clear the result and produce empty output.

**Home Assistant usage:**

```yaml
action: weather.get_forecasts
target:
  entity_id: weather.forecast_home
data:
  type: hourly
response_variable: hourly_forecast

action: notify.mobile_app
data:
  message: >
    {% set forecast = hourly_forecast['weather.forecast_home']['forecast'] %}
    {% set temperature_threshold = 21 %}
    {% set evening_start = 18 %}
    {% include 'evening_cooling.jinja' %}
```

---

### Family Calendar (`templates/family_calendar/`)

| Template | Purpose |
|---|---|
| `daily_family_summary.jinja` | Produces a German-language summary of today's family calendar events |

**Input:** the `events` list from a `calendar.get_events` action call.

**Output examples:**

| Scenario | Output |
|---|---|
| No events | `Es sind keine Familientermine für den Rest des Tages geplant.` |
| One full-day event | `Folgende Familientermine sind für heute noch geplant:`<br>`Osterfeier, Ganztagestermin` |
| One timed appointment | `Folgende Familientermine sind für heute noch geplant:`<br>`Kinderarzt von 10 Uhr 30 bis 11 Uhr` |
| Multiple events | Each event on its own line, sorted chronologically |

Time formatting: minutes are shown only when non-zero (`10 Uhr 30`, `11 Uhr`). Events are always rendered in chronological order regardless of the order returned by HA.

**Home Assistant usage:**

```yaml
action: calendar.get_events
target:
  entity_id: calendar.familienkalender
data:
  duration:
    hours: 24
response_variable: agenda

action: notify.mobile_app
data:
  message: >
    {% set events = agenda['calendar.familienkalender']['events'] %}
    {% include 'daily_family_summary.jinja' %}
```

**Required entities:**

| Entity | Purpose |
|---|---|
| `calendar.familienkalender` | Source calendar (adjust entity ID to match your setup) |

---

### Integration: Morning Summary (`templates/greeting_day_summary.jinja`)

Composes all template groups into a single morning briefing: greeting → weather → rain → evening cooling → family calendar → low batteries → humid rooms.

It sets `daily_max_temperature` once from the daily forecast (`daily_forecast[0].temperature`). Both `daily_weather_summary.jinja` and `evening_cooling.jinja` read this value, so the evening cooling line is skipped on days that never get warmer than its threshold.

The humid-rooms line needs `humidity_statistics` (see [Humidity](#humidity-templateshumidity)); without it the line is left out.

**Output example:**

```
Guten Morgen, es ist 5Uhr 55.
Das Wetter ist aktuell bewölkt und es wird höchstens 8.8 Grad warm.
Heute bleibt es trocken
Folgende Familientermine sind für heute noch geplant:
Kinderarzt von 10 Uhr 30 bis 11 Uhr
Zu feuchte Räume gestern: "Küche", "Bad oben"
```

**Home Assistant usage:**

```yaml
action: weather.get_forecasts
target:
  entity_id: weather.forecast_home
data:
  type: daily
response_variable: daily_forecast_response

action: weather.get_forecasts
target:
  entity_id: weather.forecast_home
data:
  type: hourly
response_variable: hourly_forecast_response

action: calendar.get_events
target:
  entity_id: calendar.familienkalender
data:
  duration:
    hours: 24
response_variable: agenda

action: recorder.get_statistics
data:
  statistic_ids: >
    {{ states.sensor
       | selectattr('attributes.device_class', 'defined')
       | selectattr('attributes.device_class', 'eq', 'humidity')
       | map(attribute='entity_id') | list }}
  start_time: "{{ today_at() - timedelta(days=1) }}"
  end_time: "{{ today_at() }}"
  period: hour
  types:
    - mean
response_variable: humidity_stats

action: notify.mobile_app
data:
  message: >
    {% set daily_forecast = daily_forecast_response['weather.forecast_home']['forecast'] %}
    {% set hourly_forecast = hourly_forecast_response['weather.forecast_home']['forecast'] %}
    {% set events = agenda['calendar.familienkalender']['events'] %}
    {% set humidity_statistics = humidity_stats['statistics'] %}
    {% include 'greeting_day_summary.jinja' %}
```

---

### Battery-powered Sensors (`templates/battery_sensors/`)

| Template | Purpose |
|---|---|
| `low_battery_summary.jinja` | Reports all battery-powered sensors below a configurable threshold |

**How battery sensors are discovered:** The template reads `states.sensor` at render time and automatically finds every entity with `device_class: battery`. No manual list is required — new battery-powered devices are picked up immediately.

To see which entities will be included, paste this into **Developer Tools → Template**:

```jinja2
{{ states.sensor
   | selectattr('attributes.device_class', 'eq', 'battery')
   | map(attribute='entity_id') | list }}
```

**Input:** no variables required. Optionally pass `threshold` (integer, default `20`) to change the low-battery cut-off, and `weekly_reminder_weekday` (1–7, default `6` = Saturday) to choose the day for weekly reminders (see **Reminder frequency** below).

**Excluding rechargeable devices (phones, tablets, …):**

HA does not expose battery type metadata natively, so rechargeable devices must be excluded via an HA label. One-time setup:

1. Go to **Settings → Labels** and create a label called `rechargeable`.
2. Go to **Settings → Devices & Services**, open the device (e.g. your phone), and assign the `rechargeable` label to its battery sensor entity.

The template automatically skips any entity carrying that label. New rechargeable devices are excluded the moment you label them.

**Showing the battery type:**

Assign a battery type label to each sensor entity so the template can include it in the output. Supported labels:

| Label | Displayed as |
|---|---|
| `battery_aa` | AA |
| `battery_aa_2` | zwei AA Batterien |
| `battery_aa_3` | drei AA Batterien |
| `battery_aa_4` | vier AA Batterien |
| `battery_aaa` | AAA |
| `battery_aaa_2` | zwei AAA Batterien |
| `battery_aaa_3` | drei AAA Batterien |
| `battery_aaa_4` | vier AAA Batterien |
| `battery_cr2032` | CR2032 |
| `battery_cr2450` | CR2450 |
| `battery_9v` | 9V |

One-time setup per device: **Settings → Devices & Services** → open device → assign the matching label to its battery sensor entity. If no battery type label is set, the type is simply omitted from the output.

To preview which entities carry a given battery type label, use **Developer Tools → Template**:

```jinja2
{{ label_entities('battery_aa') }}
```

**Showing remaining runtime:**

The template can estimate how many days of battery life remain based on the observed discharge rate since the last battery replacement. This requires one `input_datetime` helper per device.

Naming convention: `input_datetime.<entity_suffix>_replaced`

| Sensor entity | Helper entity |
|---|---|
| `sensor.motion_battery` | `input_datetime.motion_battery_replaced` |
| `sensor.door_battery` | `input_datetime.door_battery_replaced` |

One-time setup per device:

1. Go to **Settings → Devices & Services → Helpers** and create a **Date/Time** helper named after the convention above.
2. After replacing the batteries, set the helper value to today's date.

The template computes `days_remaining = current_level / (capacity_used / days_since_replacement)` and appends `~N Tage` to the alert. Guards: if the helper is missing or unavailable, the replacement was less than a day ago, or the sensor is still at 100%, no estimate is shown.

**Reminder frequency:**

The template is meant to run once a day (e.g. in the morning summary). So it doesn't nag every day, a low battery with a runtime estimate is reported less often while plenty of runtime is left:

| Estimated runtime left | Reported |
|---|---|
| 7 days or less | every day |
| 8–14 days | every other day |
| more than 14 days | once a week, on `weekly_reminder_weekday` |
| no estimate (no helper) | every day |

`weekly_reminder_weekday` is an ISO weekday (1 = Monday … 7 = Sunday), default `6` (Saturday). Each device follows its own schedule; the message lists only the devices due today, and is empty if none is due.

**Output examples:**

| Scenario | Output |
|---|---|
| No battery sensors registered | `Keine batteriebetriebenen Sensoren gefunden.` |
| All sensors above threshold | *(empty — no notification)* |
| One sensor low, no labels | `Folgendes Gerät hat einen niedrigen Akkustand: Bewegungsmelder (8%)` |
| One sensor low, type labelled | `Folgendes Gerät hat einen niedrigen Akkustand: Bewegungsmelder (8%, CR2032)` |
| One sensor low, with runtime estimate | `Folgendes Gerät hat einen niedrigen Akkustand: Bewegungsmelder (ungefähr 8 Tage)` |
| One sensor low, type + runtime | `Folgendes Gerät hat einen niedrigen Akkustand: Bewegungsmelder (ungefähr 8 Tage, CR2032)` |
| Multiple sensors low | `Folgende Geräte haben niedrigen Akkustand: Bewegungsmelder (8%, AA), Türsensor (12%)` |
| Low sensor is labelled `rechargeable` | *(excluded — no notification)* |
| One sensor low, 20 days left, not Saturday | *(empty — not due today)* |

**Home Assistant usage:**

```yaml
action: notify.mobile_app
data:
  message: >
    {% set threshold = 20 %}
    {% include 'battery_sensors/low_battery_summary.jinja' %}
```

To use a custom threshold:

```yaml
action: notify.mobile_app
data:
  message: >
    {% set threshold = 30 %}
    {% include 'battery_sensors/low_battery_summary.jinja' %}
```

---

### Humidity (`templates/humidity/`)

| Template | Purpose |
|---|---|
| `humid_rooms_summary.jinja` | Reports rooms that were too humid all of yesterday and risk getting mouldy |

**When a room counts as too humid:** every hour of yesterday, the median of the room's humidity sensors was above `humidity_threshold` (default 70 %). The median is taken hour by hour: the middle value, or the mean of the two middle values for an even number of sensors. A single outlier, such as a sensor next to the shower, cannot decide on its own, and one dry hour (e.g. after airing the room) is enough for the room not to be reported.

**How rooms and sensors are discovered:** a room is a Home Assistant area. The template reads `states.sensor` and takes every entity with `device_class: humidity` that is assigned to an area, directly or through its device. Sensors without an area are ignored.

**Excluding outdoor sensors:** outside air is often above 70 % all day in winter, which says nothing about mould indoors. Label outdoor humidity sensors so they are skipped:

1. Go to **Settings → Labels** and create a label called `outdoor`.
2. Go to **Settings → Devices & Services**, open the device, and assign the `outdoor` label to its humidity sensor entity.

**Input:** `humidity_statistics`, the `statistics` map of a `recorder.get_statistics` response covering yesterday with `types: [mean]` (see the usage below). Only rows that start yesterday in your local timezone count, so a call without `end_time` works too. Sensors need long-term statistics, which most humidity sensors have (`state_class: measurement`); check under **Developer Tools → Statistics**. A sensor without statistics is simply left out of its room's median. Only administrators can call `recorder.get_statistics`.

**Variables:**

| Variable | Default | Description |
|---|---|---|
| `humidity_statistics` | *(unset)* | `statistics` map of the `recorder.get_statistics` response. Unset → renders nothing |
| `humidity_threshold` | `70` | Relative humidity in % that the room's median must stay above for the whole day |

**Output examples:**

| Scenario | Output |
|---|---|
| No room too humid | *(empty — no output)* |
| One room too humid | `Gestern war die Küche zu feucht.` |
| One room, name not recognised | `Gestern war der Raum "Lisas Reich" zu feucht.` |
| Several rooms too humid | `Zu feuchte Räume gestern: "Küche", "Bad oben"` |

Several rooms are listed most humid first, ranked by the average of their hourly medians.

**German article:** area names carry no grammatical gender, so for a single room the template derives the article from how the first word of the area name ends. Compound words take the gender of their last part, so `Waschküche` ends in `küche` and becomes *die Waschküche*. Words after the first, such as `oben` in `Bad oben`, are left alone.

| Name ends in | Article | Examples |
|---|---|---|
| `küche`, `kammer`, `diele`, `garage`, `garderobe`, `toilette`, `dusche`, `ankleide`, `werkstatt`, `stube`, `halle`, `sauna` | die | Küche, Waschküche, Speisekammer |
| `zimmer`, `bad`, `wc`, `büro`, `haus`, `geschoss`, `lager`, `studio`, `atelier` | das | Bad oben, Badezimmer, Gäste-WC, Treppenhaus |
| `keller`, `flur`, `raum`, `gang`, `boden`, `speicher`, `windfang`, `garten` | der | Keller, Flur unten, Hauswirtschaftsraum, Dachboden |

Any other name is announced as `der Raum "<name>"`, which is always correct German.

**Home Assistant usage:**

```yaml
action: recorder.get_statistics
data:
  statistic_ids: >
    {{ states.sensor
       | selectattr('attributes.device_class', 'defined')
       | selectattr('attributes.device_class', 'eq', 'humidity')
       | map(attribute='entity_id') | list }}
  start_time: "{{ today_at() - timedelta(days=1) }}"
  end_time: "{{ today_at() }}"
  period: hour
  types:
    - mean
response_variable: humidity_stats

action: notify.mobile_app
data:
  message: >
    {% set humidity_statistics = humidity_stats['statistics'] %}
    {% include 'humidity/humid_rooms_summary.jinja' %}
```

To use a custom threshold, add `{% set humidity_threshold = 65 %}` before the include. `period: 5minute` works as well and catches shorter dry spells, but short-term statistics are only kept for 10 days by default.

---

## Automations

### Solar Priority Manager (`automations/solar_priority_manager.yaml`)

Distributes surplus solar power across a prioritised list of smart plugs: higher-priority devices are switched on first, and lower-priority ones are shed as soon as the surplus no longer covers them.

**Entities:**

| Entity | Role |
|---|---|
| `sensor.verteilerkasten_treppe_netz_einspeisung_power` | Watts currently being exported to the grid (positive = exporting) |
| `switch.tasmota_a793de_keller_ladegerat` | Priority 1 — 18 V charger (~100 W) |
| `switch.tasmota_a7ef49_keller_ladegerat_12v` | Priority 2 — 12 V charger (~60 W) |

**Logic:**

1. **Reconstruct the true solar output.** The export sensor only shows what currently flows back to the grid; managed devices that are already running consume solar that never appears as export. Their *measured* draw (via each device's optional `power_sensor`, falling back to its rated `watts`) is added back to recover the real budget.
2. **Walk the priority list top to bottom.** Each device is switched on while the remaining budget covers it, and its watts are deducted. The first device that does not fit is switched off — and so is everything below it, since the budget cannot recover further down the list.
3. **Apply the plan, off before on.** Shedding first prevents a momentary grid draw before the lower-priority devices are cut.

**Hysteresis:** a device that is currently off needs 20 % headroom above its rated draw before it is switched on, while a running device only needs its rated draw to stay on. This prevents rapid toggling when the surplus hovers near a threshold — the 100 W charger needs 120 W to start but only 100 W to keep running.

**Triggers:** the export sensor crossing 50 W in either direction (with a 30 s debounce against brief clouds and spikes), plus a `time_pattern` safety net every 5 minutes in case a trigger is missed.

**Adding or reordering devices:**

Everything lives in the `devices` list at the top of the action block — the only place you need to touch. Order is priority (first = highest). Each entry takes:

| Field | Description |
|---|---|
| `entity` | Entity ID of the switch to control |
| `watts` | Worst-case draw, used for the turn-on threshold |
| `power_sensor` | *Optional.* Sensor reporting actual draw, used for budget recovery. Falls back to `watts` when omitted — useful for devices that taper off, such as a battery charger that is nearly full |

The list is written as a Jinja2 expression rather than a YAML list to avoid HA schema validation errors.

---

### Pebble Index O1 Assistant (`automations/pebble_index_o1_assistant.yaml`)

Takes a voice transcript posted by the Pebble Index O1 to a webhook, hands it to the Home Assistant default conversation agent, and pushes the outcome back to the phone via the Companion app.

**Request format:**

The Index O1 posts `multipart/form-data` with the recognised text in a part named `transcription`:

```
POST https://<your-ha-url>/api/webhook/<webhook_id>
Content-Type: multipart/form-data; boundary=<uuid>

--<uuid>
Content-Disposition: form-data; name="transcription"

schalte das Licht im Wohnzimmer ein
--<uuid>--
```

Home Assistant parses the body as JSON only when the `Content-Type` contains "json"; every other body — multipart and urlencoded alike — is parsed as a form and exposed as `trigger.data`. The automation reads `transcription` from there first.

**Accepted sources**, in the order they are checked:

| Source | Field |
|---|---|
| `trigger.data` — `multipart/form-data`, `application/x-www-form-urlencoded` | `transcription` |
| `trigger.json` — `application/json` | `transcription`, then `transcript` |
| `trigger.query` — URL query string | `transcription` |

The JSON and query forms are fallbacks so you can test the webhook by hand:

```bash
curl -F 'transcription=schalte das Licht im Wohnzimmer ein' \
  https://<your-ha-url>/api/webhook/<webhook_id>
```

This expects `transcription` to be an ordinary text field. A part sent with a filename arrives as a file upload object rather than a string and would need decoding instead.

**Flow:**

| Step | Outcome |
|---|---|
| `transcription` missing or empty | Error notification, automation stops |
| `conversation.process` returns `action_done` / `query_answer` | Success notification with the agent's spoken reply (or `Erledigt: <transcript>` when the intent has no reply) |
| `conversation.process` returns `error`, or the call itself fails | Error notification with the agent's message and the error code (e.g. `no_intent_match`) |

Success and error notifications use different `tag` values, so a new answer replaces the previous answer on the phone instead of stacking up, while errors stay visible separately.

**Settings to adjust:**

| Field | Description |
|---|---|
| `trigger.webhook_id` | Replace the placeholder with a long random string (`openssl rand -hex 24`). The webhook ID is the only credential protecting the endpoint — anyone who knows the URL can talk to your assistant, so do not commit the real value. |
| `variables.notify_service` | Your phone's notify service, e.g. `notify.mobile_app_pixel_8`. Look it up under **Developer Tools → Actions**. |
| `variables.assistant_agent` | `conversation.home_assistant` is the built-in default agent. Point it at another agent entity to route the transcript elsewhere. |
| `variables.assistant_language` | The language the sentences are matched in, e.g. `de`. Shown under **Settings → Voice assistants → your assistant → Language**. See the note below — this one is not optional. |

**Why `language` must be set explicitly:** `conversation.process` treats `language` as optional, and when it is omitted the request falls back to `hass.config.language` — the language of the Home Assistant installation itself, *not* the language of the Assist pipeline that the UI dialog uses. On an English HA install with a German pipeline, every German sentence then comes back as `no_intent_match` with an English error message ("Sorry, I couldn't understand that"), even though the identical sentence works when typed into the Assist UI. If you see that mismatch — English error, German phrase, works in the UI — this setting is the cause.

`local_only: false` is set because the watch posts from outside the local network. Set it to `true` if the webhook is only ever called from your LAN or through a VPN.

The notification texts are German, matching the templates in this repository — change the `title` and `message` strings if you want a different language.

> **HA version note:** `allowed_methods` and `local_only` on webhook triggers require Home Assistant 2023.7 or newer.

---

## Deploying to Home Assistant

### Precondition: File Editor app

The templates need to be placed inside the Home Assistant `config/custom_templates/` directory. The easiest way to manage files on your HA instance is the **File Editor** app.

**Install File Editor:**

1. Open Home Assistant and go to **Settings → Apps → App Store**.
2. Search for **File editor** and click **Install**.
3. After installation, enable **Show in sidebar** on the app's info page, then click **Start**.
4. Open **File editor** from the sidebar to confirm it works.

> File Editor only lets you browse within the `config/` directory. All paths below are relative to that root.

---

### Setting up the custom_templates directory

Home Assistant looks for `{% include %}` targets in `config/custom_templates/`. Create the directory if it does not exist yet:

1. Open **File editor**.
2. Click the folder icon in the top-left to open the directory browser.
3. Navigate to the root (`/config/`).
4. Create a new folder called `custom_templates`.

---

### Copying the templates

The repository's `templates/` directory maps directly to `config/custom_templates/`. Copy each file using File Editor:

| Repository path | HA path |
|---|---|
| `templates/greeting/greeting.jinja` | `custom_templates/greeting/greeting.jinja` |
| `templates/weather/daily_weather_summary.jinja` | `custom_templates/weather/daily_weather_summary.jinja` |
| `templates/weather/daily_rain_summary.jinja` | `custom_templates/weather/daily_rain_summary.jinja` |
| `templates/weather/evening_cooling.jinja` | `custom_templates/weather/evening_cooling.jinja` |
| `templates/family_calendar/daily_family_summary.jinja` | `custom_templates/family_calendar/daily_family_summary.jinja` |
| `templates/battery_sensors/low_battery_summary.jinja` | `custom_templates/battery_sensors/low_battery_summary.jinja` |
| `templates/humidity/humid_rooms_summary.jinja` | `custom_templates/humidity/humid_rooms_summary.jinja` |
| `templates/greeting_day_summary.jinja` | `custom_templates/greeting_day_summary.jinja` |

For each file:

1. Open **File editor** and navigate to the target folder (create sub-folders as needed via the folder icon).
2. Click the **+** icon to create a new file with the correct name.
3. Paste the contents from this repository and save.

---

### Copying the automations

HA loads automations from `config/automations.yaml`. The simplest way to add the automations from this repo:

1. Open **File editor** and navigate to `config/automations.yaml` (create it if it does not exist).
2. Paste the contents of the automation you want (`automations/solar_priority_manager.yaml`, `automations/pebble_index_o1_assistant.yaml`) at the end of the file.
3. Adjust the entity IDs and the settings called out in each automation's section above to match your setup.
4. Reload automations: **Developer Tools → Actions → `automation.reload`**, or go to **Settings → Automations & Scenes** and click **Reload automations** in the overflow menu.

If you manage automations as individual files (via `automation: !include_dir_merge_list automations/` in `configuration.yaml`), copy the YAML files directly into your `config/automations/` directory instead.

---

### Reloading custom templates

After adding or changing any file in `custom_templates/`, Home Assistant must reload the directory before the changes take effect. Trigger the reload action once from **Developer Tools → Actions**:

- Action: `homeassistant.reload_custom_templates`

No data payload is required. Click **Perform action** to confirm. HA will re-read all files in `custom_templates/` immediately — no restart needed.

---

### Verifying the deployment

Use the **Template editor** built into Home Assistant to confirm the templates render correctly before wiring them into automations:

1. Go to **Developer Tools → Template**.
2. Paste the following into the template editor and check the output:

```jinja2
{% include 'greeting/greeting.jinja' %}
```

You should see the appropriate greeting for the current time. Repeat for other templates, passing any required variables through `{% set %}` statements.

---

## Automated deployment

### How it works

`scripts/deploy.sh` automates the full deployment cycle:

1. **Change detection** — compares the current `templates/` tree against `.last-deployed` (a file that records the last deployed git commit hash) and lists only what changed. If nothing changed it exits early; pass `--force` to override.
2. **Transfer** — `rsync` over SSH pushes only the changed files to `config/custom_templates/` on your HA instance (fast, delta-only).
3. **Reload** — calls `homeassistant.reload_custom_templates` via the HA REST API so changes take effect immediately, no restart needed.
4. **Record** — writes the current commit hash to `.last-deployed` (gitignored) for the next run.

`.github/workflows/deploy.yml` runs the same script automatically after every successful test run on `main`.

---

### Precondition: Terminal & SSH app

The deploy script connects to HA over SSH. One-time setup:

1. In HA go to **Settings → Apps → App Store**, search for **Terminal & SSH** and install it.
2. Enable **Advanced Mode** in your user profile (**Profile → Advanced Mode**) — the app is hidden without it.
3. Generate an ECDSA key pair on your local machine if you don't have one:
   ```bash
   ssh-keygen -t ecdsa -f ~/.ssh/id_ecdsa
   ```
4. Open the **Terminal & SSH** app configuration and paste the contents of `~/.ssh/id_ecdsa.pub` into the **Authorized keys** field.
5. Start the app and confirm you can connect:
   ```bash
   ssh -i ~/.ssh/id_ecdsa root@homeassistant.local
   ```

---

### Local deploy script

1. Copy `.env.example` to `.env` and fill in the values:

   ```bash
   cp .env.example .env
   ```

   | Variable | Description |
   |---|---|
   | `HA_HOST` | Hostname or IP of your HA instance (e.g. `homeassistant.local`) |
   | `HA_USER` | SSH user — always `root` on HA OS |
   | `HA_SSH_PORT` | SSH port — default `22` |
   | `HA_SSH_KEY` | Path to your ECDSA private key — default `~/.ssh/id_ecdsa` |
   | `HA_TOKEN` | Long-lived access token — create one at **Profile → Security → Long-lived access tokens** |

2. Run the script:
   ```bash
   bash scripts/deploy.sh
   ```

   First run deploys everything. Subsequent runs deploy only what changed since the last deploy. Use `--force` to redeploy all files regardless:
   ```bash
   bash scripts/deploy.sh --force
   ```

---

### GitHub Actions auto-deploy

The workflow in `.github/workflows/deploy.yml` triggers automatically after every successful test run on `main`. It requires five **GitHub Secrets** (Settings → Secrets and variables → Actions):

| Secret | Value |
|---|---|
| `HA_HOST` | Hostname or IP of your HA instance — **must be reachable from GitHub's runners** (public IP or port-forwarded) |
| `HA_USER` | SSH user (`root`) |
| `HA_SSH_PORT` | SSH port (usually `22`) |
| `HA_SSH_KEY` | Full contents of your ECDSA **private** key (`cat ~/.ssh/id_ecdsa`) |
| `HA_TOKEN` | Long-lived access token |

> **Note on reachability:** GitHub Actions runners are hosted on Microsoft Azure and cannot reach a private home network directly. Options to make your HA reachable:
> - **Port forwarding** — forward the SSH port (and optionally 8123) on your router to your HA machine.
> - **Tailscale** — install the Tailscale add-on on HA and the [Tailscale GitHub Action](https://github.com/tailscale/github-action) in the workflow for a zero-config VPN tunnel (no port forwarding needed, recommended).
> - **Cloudflare Tunnel** — expose HA via a Cloudflare Tunnel without opening router ports.

---

### Samba alternative

If you prefer not to set up SSH, the **Samba** app lets you access `config/` as a network share. Install it from **Settings → Apps → App Store**, then:

1. Mount the share on your machine (`\\<ha-ip>\homeassistant` on Windows, `smb://<ha-ip>/homeassistant` on macOS).
2. Copy the contents of `templates/` into `homeassistant/custom_templates/` in the mounted share.
3. Trigger a reload manually: **Developer Tools → Actions → `homeassistant.reload_custom_templates`**.

This approach is LAN-only and does not support automated deployment from GitHub Actions.

---

## Developer guide

### Prerequisites

- Python 3.10 or newer
- [pip](https://pip.pypa.io/)

### Local setup

```bash
git clone https://github.com/chr1shaefn3r/home-Assistant-templates.git
cd home-Assistant-templates
pip install jinja2 pytest pyyaml
```

### Running the tests

```bash
pytest -v
```

Tests are split into two layers that mirror the repo structure:

**Template tests** (`tests/`) — use the `render()` fixture from `tests/conftest.py`, which sets up a Jinja2 environment with all HA globals and filters stubbed out (`states`, `is_state`, `state_attr`, `now`, `as_datetime`, `as_local`, `label_entities`, `area_name`, `float`, `int`, …):

```
templates/greeting/greeting.jinja                    →  tests/greeting/test_*.py
templates/weather/daily_weather_summary.jinja        →  tests/weather/test_simple_daily.py
templates/weather/daily_rain_summary.jinja           →  tests/weather/test_*rain*.py
templates/weather/evening_cooling.jinja              →  tests/weather/test_evening_cooling.py
templates/family_calendar/daily_family_summary.jinja →  tests/family_calendar/test_*.py
templates/battery_sensors/low_battery_summary.jinja  →  tests/battery_sensors/test_*.py
templates/humidity/humid_rooms_summary.jinja         →  tests/humidity/test_*.py
templates/greeting_day_summary.jinja                 →  tests/test_greeting_day_summary.py
```

```python
def test_example(render):
    result = render(
        "weather/daily_rain_summary.jinja",
        variables={"forecast": [...]},
    )
    assert "Heute bleibt es trocken" in result
```

**`local_tz` parameter:** pass a `datetime.timezone` (or any `tzinfo`) to simulate a non-UTC local timezone. When set, the `as_local` stub converts timezone-aware forecast datetimes into that timezone before date/hour extraction — matching what HA does at runtime:

```python
from datetime import timezone, timedelta

CEST = timezone(timedelta(hours=2))

def test_late_evening_no_reset(render):
    result = render(
        "weather/evening_cooling.jinja",
        now=datetime(2026, 4, 12, 22, 25, 0),
        variables={"forecast": [...]},
        local_tz=CEST,
    )
    assert result == "Ab 21 Uhr bleibt es unter 21 Grad."
```

When `local_tz` is omitted, `as_local` is a no-op (datetimes are returned unchanged), which matches the default behaviour of HA instances running in UTC.

**`areas` parameter:** maps entity IDs to area names for the `area_name()` stub, which returns `None` for any entity not listed — just like an entity without an area in HA. `labels` does the same for `label_entities()`:

```python
def test_example(render):
    result = render(
        "humidity/humid_rooms_summary.jinja",
        state_objects=[_State("sensor.kueche_humidity", "75", {"device_class": "humidity"})],
        areas={"sensor.kueche_humidity": "Küche"},
        variables={"humidity_statistics": {...}},
    )
```

`tests/humidity/helpers.py` builds the `recorder.get_statistics` rows for these tests.

The automations in `automations/` are not covered by the test suite — they are validated against a running Home Assistant instance.

### VSCode setup

Install the following extensions:

| Extension | ID | Purpose |
|---|---|---|
| [Python](https://marketplace.visualstudio.com/items?itemName=ms-python.python) | `ms-python.python` | Python language support, IntelliSense |
| [Pylance](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance) | `ms-python.vscode-pylance` | Fast type checking and auto-imports |
| [Python Test Explorer](https://marketplace.visualstudio.com/items?itemName=ms-python.python) | built into the Python extension | Discover and run pytest tests from the sidebar |
| [Better Jinja](https://marketplace.visualstudio.com/items?itemName=samuelcolvin.jinjahtml) | `samuelcolvin.jinjahtml` | Syntax highlighting for `.jinja` template files |
| [Home Assistant Config Helper](https://marketplace.visualstudio.com/items?itemName=keesschollaart.vscode-home-assistant) | `keesschollaart.vscode-home-assistant` | HA-aware autocomplete and validation in YAML files |

#### Recommended workspace settings

Create `.vscode/settings.json` in the project root:

```json
{
  "python.testing.pytestEnabled": true,
  "python.testing.pytestArgs": ["-v"],
  "python.testing.unittestEnabled": false,
  "files.associations": {
    "*.jinja": "jinja-html"
  }
}
```

This enables the built-in pytest test runner in the sidebar and associates `.jinja` files with the Better Jinja syntax highlighter.

### CI

A GitHub Actions workflow (`.github/workflows/test.yml`) runs the full test suite on every push to `main` and on every pull request targeting `main`. No configuration is required — GitHub provides free runner minutes for public repositories.
