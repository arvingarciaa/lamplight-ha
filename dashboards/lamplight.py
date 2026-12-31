"""Lamplight v2 "Vivid" — generates every Lamplight dashboard from one source.

Inputs : ../packages/lamplight_scripts.yaml (scene definitions) and data/*.json (positions of the house layers and sprites).
Outputs: out/<url_path>.json (Lovelace config per dashboard) + out/dashboards.json (list) + out/lamplight.yaml (theme).
All dashboards share the same button_card_templates (TEMPLATES below).
JS in templates is written with {{token}} placeholders, filled from T (colours) and E (entity ids) by J().
"""
import json, math, os, re
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- tokens
T = {
    "bg": "#111a3b", "solid": "#1c2552", "surface": "rgba(255,255,255,0.07)", "raised": "rgba(255,255,255,0.12)",
    "line": "rgba(255,255,255,0.12)", "ink": "#f5f7ff", "muted": "#b3bbdc",
    "lamp": "#ffc65c", "lamp-glow": "rgba(255,198,92,0.22)", "on-lamp": "#2b1d00",
    "ok": "#34d399", "alert": "#ff6b81", "on-alert": "#2a0610", "info": "#60a5fa", "live": "#ff5a6e",
    # lively hues: one per kind of thing, used for icon bubbles and tints
    "amber": "#fbbf24", "teal": "#2dd4bf", "sky": "#38bdf8", "violet": "#a78bfa", "pink": "#f472b6",
    "green": "#4ade80", "coral": "#fb7185", "orange": "#fb923c", "indigo": "#818cf8",
}
T["nav"] = "rgba(22,24,64,.92)"
T["clock-a"], T["clock-b"] = "#ffffff", "#7dd3fc"
DAY = dict(T, **{"bg": "#f3f5ff", "solid": "#ffffff", "surface": "rgba(255,255,255,0.80)", "raised": "rgba(40,52,110,0.07)",
                 "line": "rgba(40,52,110,0.10)", "ink": "#161b3d", "muted": "#5b6488", "nav": "rgba(255,255,255,.92)", "clock-a": "#161b3d", "clock-b": "#3b82f6",
                 # deeper hues so text and icons stay readable on white
                 "amber": "#f59e0b", "teal": "#14b8a6", "sky": "#0ea5e9", "green": "#22c55e", "info": "#3b82f6", "indigo": "#6366f1"})
PAGE_BG = ("radial-gradient(900px 560px at 0% 0%, rgba(59,91,219,.55), transparent 65%),"
           " radial-gradient(820px 620px at 100% 8%, rgba(168,60,190,.45), transparent 62%),"
           " radial-gradient(900px 520px at 35% 105%, rgba(16,170,140,.32), transparent 62%),"
           " linear-gradient(160deg, #0f1a40 0%, #171342 100%) fixed")
PAGE_BG_DAY = ("radial-gradient(900px 560px at 0% 0%, rgba(120,150,255,.30), transparent 65%),"
               " radial-gradient(820px 620px at 100% 8%, rgba(236,140,220,.24), transparent 62%),"
               " radial-gradient(900px 520px at 35% 105%, rgba(80,220,180,.22), transparent 62%),"
               " linear-gradient(160deg, #f6f7ff 0%, #f4f0ff 100%) fixed")
FONT = "Manrope, 'Segoe UI', system-ui, sans-serif"


def v(name):
    return f"var(--ll-{name}, {T[name]})"


# ---------------------------------------------------------------- house data
SCRIPTS = yaml.safe_load(open(os.path.join(HERE, "..", "packages", "lamplight_scripts.yaml"), encoding="utf-8"))["script"]


def gsw(group, members, others=None, state="toggle"):
    return {"action": "perform-action", "perform_action": "script.turn_on",
            "target": {"entity_id": "script.zigbee_group_switch"},
            "data": {"variables": {"group": group, "members": members, "others": others or [], "state": state}}}


Alex_LIGHTS = ["switch.alex_bedroom_big_light", "switch.alex_bedroom_cabinet_light",
             "switch.alex_bedroom_small_lights_l1", "switch.alex_bedroom_small_lights_l2",
             "switch.alex_bedroom_small_lights_l3", "light.alex_bedroom_big_lamp",
             "light.alex_bedroom_small_lamp"]
MASTER = ["switch.2f_master_bedroom_balcony_switch_relay_left", "switch.2f_master_bedroom_balcony_switch_relay_right"]
XMAS = ["switch.outdoor_string_lights", "switch.porch_lantern", "switch.christmas_tree"]

EMMA_LAMP = "light.emma_bedroom_big_lamp"
EMMA = ["switch.2f_emma_switch_2_relay_left", "switch.2f_emma_switch_2_relay_right",
          "switch.2f_emma_switch_3_relay_left", "switch.2f_emma_switch_3_relay_right"]
# key: (name, icon, light ids, hue)
ROOMS = {
    "front": ("Front porch", "mdi:coach-lamp",
              ["switch.1f_door_switch_3_left", "switch.1f_door_switch_3_right", "switch.1f_door_switch_4_right",
               "switch.1f_door_switch_5_center", "switch.1f_door_switch_4_left"], "teal"),
    "entry": ("Foyer", "mdi:door-open",
              ["switch.1f_door_switch_4_center", "switch.1f_door_switch_2_center",
               "switch.1f_door_switch_2_right"], "sky"),
    "chandelier": ("Chandelier", "mdi:chandelier", ["switch.1f_door_switch_2_left"], "amber"),
    "fireplace": ("Fireplace", "mdi:fireplace", ["switch.fireplace"], "orange"),
    "kitchen": ("Kitchen", "mdi:stove", ["switch.1f_kitchen_switch_2_left", "switch.1f_kitchen_switch_2_right",
                                          "switch.kitchen_sink_lights"], "orange"),
    "dining": ("Dining", "mdi:silverware-fork-knife",
               ["switch.1f_dining_switch_1_left", "switch.1f_dining_switch_1_right",
                "switch.1f_dining_switch_2_left"], "pink"),
    "living": ("TV Room", "mdi:sofa-outline",
               ["switch.2f_living_switch_1_left", "switch.2f_living_switch_2_left",
                "switch.2f_living_switch_2_center", "switch.2f_living_switch_2_right"], "violet"),
    "yard": ("Yard", "mdi:grass", ["switch.2f_living_switch_1_right", "switch.2f_living_switch_1_center", "switch.outdoor_string_lights",
                                   "switch.1f_door_switch_5_right"], "green"),
    "outdoor": ("Night lights", "mdi:outdoor-lamp",
                ["switch.1f_door_switch_3_center",
                 "switch.1f_door_switch_5_left", "switch.2f_master_bedroom_balcony_switch_relay_left",
                 "switch.1f_door_switch_3_left", "switch.1f_door_switch_3_right", "switch.1f_door_switch_4_right",
                 "switch.1f_door_switch_5_center", "switch.alex_bedroom_window_light"], "green"),
    "alex": ("Alex's room", "mdi:bed-outline", Alex_LIGHTS, "sky"),
    "master": ("Master's balcony", "mdi:balcony", MASTER, "coral"),
    "emma": ("Emma's room", "mdi:bed-outline", EMMA + [EMMA_LAMP], "pink"),
    "christmas": ("Christmas", "mdi:pine-tree-variant", ["switch.christmas_tree", "switch.porch_lantern"], "green"),
}
GROUPS = {
    "front": ("switch.1f_front_door_entry_lights", ROOMS["front"][2][:4], ROOMS["front"][2][4:]),
    "kitchen": ("switch.1f_kitchen_lights", ROOMS["kitchen"][2][:2], ROOMS["kitchen"][2][2:]),
    "dining": ("switch.1f_dining_lights", ROOMS["dining"][2][:2], ROOMS["dining"][2][2:]),
    "living": ("switch.2f_living_lights", ROOMS["living"][2], []),
    "emma": ("switch.2f_emma_lights", EMMA, [EMMA_LAMP]),
}


def room_tap(key, state="toggle"):
    if key == "outdoor":   # tile: off when any is on, else Minimal (= the sunset lights)
        return {"action": "perform-action", "perform_action": {"on": "script.scene_outdoor_full", "off": "script.scene_outdoor_off"}.get(state) or
                "[[[ return JSON.parse(variables.ids || '[]').some(i => states[i] && states[i].state === 'on') ? 'script.scene_outdoor_off' : 'script.scene_outdoor_minimal'; ]]]"}
    if key in GROUPS:
        g, m, o = GROUPS[key]
        return gsw(g, m, o, state)
    ids = ROOMS[key][2]
    if key == "alex" and state == "toggle":   # Alex's own presets: relax when all off, off otherwise
        return {"action": "perform-action",
                "perform_action": "[[[ return JSON.parse(variables.ids || '[]').some(i => states[i] && states[i].state === 'on') ? 'script.scene_alex_off' : 'script.scene_alex_relax'; ]]]"}
    svc = {"on": "homeassistant.turn_on", "off": "homeassistant.turn_off"}.get(state)
    return {"action": "perform-action",
            "perform_action": svc or "[[[ return JSON.parse(variables.ids || '[]').some(i => states[i] && states[i].state === 'on') ? 'homeassistant.turn_off' : 'homeassistant.turn_on'; ]]]",
            "target": {"entity_id": ids}}


SCENES = {  # key: (name, icon, hue, script)
    "welcome": ("Guests", "mdi:home-heart", "orange", "script.scene_welcome"),
    "dinner": ("Dinner", "mdi:silverware-fork-knife", "pink", "script.scene_dinner"),
    "night": ("Good night", "mdi:weather-night", "indigo", "script.scene_night"),
    "garden": ("Yard", "mdi:grass", "green", "script.scene_garden"),   # replaced All on
    "alloff": ("All off", "mdi:power", "violet", "script.scene_all_off"),
    "welcome_relax": ("Relax", "mdi:sofa-single", "violet", "script.scene_welcome_relax"),
    "welcome_cozy": ("Cozy", "mdi:fireplace", "orange", "script.scene_welcome_cozy"),
    "welcome_off": ("Lights off", "mdi:power", "indigo", "script.scene_welcome_off"),
    "dinner_relax": ("Relax", "mdi:sofa-single", "violet", "script.scene_dinner_relax"),
    "dinner_cozy": ("Cozy", "mdi:fireplace", "orange", "script.scene_dinner_cozy"),
    "dinner_off": ("Lights off", "mdi:power", "indigo", "script.scene_dinner_off"),
    "alex_bright": ("Bright", "mdi:brightness-7", "sky", "script.scene_alex_bright"),
    "alex_relax": ("Relax", "mdi:sofa-single", "violet", "script.scene_alex_relax"),
    "alex_dim": ("Dim", "mdi:lamp", "orange", "script.scene_alex_dim"),
    "alex_off": ("Lights off", "mdi:power", "indigo", "script.scene_alex_off"),
    "outdoor_minimal": ("Minimal", "mdi:weather-night", "indigo", "script.scene_outdoor_minimal"),
    "outdoor_welcome": ("Welcome", "mdi:hand-wave", "orange", "script.scene_outdoor_welcome"),
    "outdoor_full": ("Full", "mdi:brightness-7", "sky", "script.scene_outdoor_full"),
    "outdoor_off": ("Lights off", "mdi:power", "violet", "script.scene_outdoor_off"),
    "yard_bright": ("Bright", "mdi:brightness-7", "sky", "script.scene_yard_bright"),
    "yard_relax": ("Relax", "mdi:sofa-single", "violet", "script.scene_yard_relax"),   # no flood lights
    "yard_off": ("Lights off", "mdi:power", "indigo", "script.scene_yard_off"),
    "living_bright": ("Bright", "mdi:brightness-7", "sky", "script.scene_living_bright"),
    "living_relax": ("Relax", "mdi:sofa-single", "violet", "script.scene_living_relax"),
    "living_off": ("Lights off", "mdi:power", "indigo", "script.scene_living_off"),
    "kitchen_bright": ("Bright", "mdi:brightness-7", "sky", "script.scene_kitchen_bright"),
    "kitchen_relax": ("Relax", "mdi:sofa-single", "violet", "script.scene_kitchen_relax"),
    "kitchen_off": ("Lights off", "mdi:power", "indigo", "script.scene_kitchen_off"),
    "dining_bright": ("Bright", "mdi:brightness-7", "sky", "script.scene_dining_bright"),
    "dining_relax": ("Relax", "mdi:sofa-single", "violet", "script.scene_dining_relax"),
    "dining_off": ("Lights off", "mdi:power", "indigo", "script.scene_dining_off"),
    "emma_all": ("Bright", "mdi:brightness-7", "sky", "script.scene_emma_all"),   # same names as Alex's room
    "emma_corner": ("Relax", "mdi:sofa-single", "violet", "script.scene_emma_corner"),   # corner lights only
    "emma_dim": ("Dim", "mdi:lamp", "orange", "script.scene_emma_dim"),   # big lamp only
    "emma_off": ("Lights off", "mdi:power", "indigo", "script.scene_emma_off"),
}

PEOPLE = {  # person entity, avatar colour, own room key (None = no smart lights yet)
    "alex": ("person.alex", "Alex", "#60a5fa", "alex"),
    "mom": ("person.mom", "Mom", "#fb923c", None),
    "dad": ("person.dad", "Dad", "#2dd4bf", None),
    "chris": ("person.chris", "Chris", "#a78bfa", None),
    "emma": ("person.emma", "Emma", "#f472b6", "emma"),
}
# camera entity, name, frigate prefix (motion / person / car sensors)
CAMERAS = [("camera.doorbell", "Front gate", "doorbell"), ("camera.front_door", "Front door", "front_door"),
           ("camera.living_room", "Living room", "living_room")]
VACP = "robot_vacuum"
MASTER_AC = "climate.master_bedroom_ac"
E = {
    "LOCK": "lock.front_gate",
    "VAC": f"vacuum.{VACP}", "VBAT": f"sensor.{VACP}_battery", "VSTAT": f"sensor.{VACP}_status",
    "VPROG": f"sensor.{VACP}_cleaning_progress", "VROOM": f"sensor.{VACP}_current_room",
    "VEND": f"sensor.{VACP}_last_clean_end", "VERR": f"sensor.{VACP}_vacuum_error",
    "VMODE": f"select.{VACP}_cleaning_mode", "VMOP": f"select.{VACP}_mop_intensity", "VMAP": f"select.{VACP}_selected_map", "VFLOOR": "input_select.vacuum_floor", "VJOB": "input_text.vacuum_job", "VCLEAN": "binary_sensor.robot_vacuum_cleaning", "WMODE": "input_select.vacuum_mode", "WFAN": "input_select.vacuum_suction", "WMOP": "input_select.vacuum_mop",
    "VFILTER": f"sensor.{VACP}_filter_time_left", "VMAIN": f"sensor.{VACP}_main_brush_time_left",
    "VSIDE": f"sensor.{VACP}_side_brush_time_left", "VSENS": f"sensor.{VACP}_sensor_time_left",
    "PASSES": "input_select.vacuum_passes",
    "PV": "sensor.solar_inverter_total_pv_power", "SOC": "sensor.solar_inverter_battery_soc",
    "LOAD": "sensor.solar_inverter_backup_load_power", "GRID": "sensor.solar_inverter_grid_power_net",
    "BCHG": "sensor.solar_inverter_battery_charge_power", "BDIS": "sensor.solar_inverter_battery_discharge_power",
    "TODAY": "sensor.solar_inverter_backup_load_today_energy",
    "LIGHTS_ON": "sensor.lights_on_inside", "LIGHTS_OUT": "sensor.lights_on_outside",
    "WEATHER": "weather.forecast_home", "FC": "sensor.weather_forecast", "CLOCK": "sensor.lamplight_clock",
    "AC": "climate.alex_bedroom_ac",
   
    "BACKUP_NEXT": "sensor.backup_next_scheduled_automatic_backup",
}
VAC_ROOMS = {  # map name -> [(input_boolean, label, icon)]
    "1st Floor": [("input_boolean.vacuum_room_kitchen", "Kitchen", "mdi:stove"),
                  ("input_boolean.vacuum_room_living_room", "Living room", "mdi:sofa-outline"),
                  ("input_boolean.vacuum_room_room", "Alex's room", "mdi:bed-outline")],
    "2nd Floor": [("input_boolean.vacuum_room_2f_master", "Master bedroom", "mdi:bed-king-outline"),
                  ("input_boolean.vacuum_room_2f_emma", "Emma's room", "mdi:bed-outline"),
                  ("input_boolean.vacuum_room_2f_living_room", "TV Room", "mdi:sofa-outline")],
}
VAC_ROOM_IDS = [r[0] for rs in VAC_ROOMS.values() for r in rs]
# robot's own room names (sensor current_room) per map -> our labels; other names are not shown
VAC_ROBOT_ROOMS = {"1st Floor": {"Kitchen": "Kitchen", "Living room": "Living room", "Room": "Alex's room"},
                   "2nd Floor": {"Master bedroom": "Master bedroom", "Emma's Room": "Emma's room", "Room": "TV Room"}}


THEMED = ("ink", "muted", "surface", "raised", "line", "solid", "bg", "nav")


def J(body):
    """JS template: fills {{token}} from T (colours) and E (entity ids)."""
    def rep(m):
        k = m.group(1)
        if k in THEMED:   # neutral colours follow the day/night theme
            return f"var(--ll-{k}, {T[k]})"
        return T[k] if k in T else E[k]
    return "[[[ " + re.sub(r"\{\{([\w-]+)\}\}", rep, body) + " ]]]"


# ---------------------------------------------------------------- shared JS snippets
ANY_ON = "const ids = JSON.parse(variables.ids || '[]').filter(i => states[i]); const n = ids.filter(i => states[i].state === 'on').length; const on = n > 0; "
WX = r"""
const WN = {'clear-night':'Clear night','sunny':'Sunny','partlycloudy':'Partly cloudy','cloudy':'Cloudy','rainy':'Rainy',
  'pouring':'Pouring rain','lightning':'Thunder','lightning-rainy':'Thunderstorms','fog':'Foggy','windy':'Windy',
  'windy-variant':'Windy','hail':'Hail','snowy':'Snow','snowy-rainy':'Sleet','exceptional':'Unusual weather'};
const WI = {'clear-night':'weather-night','sunny':'weather-sunny','partlycloudy':'weather-partly-cloudy','cloudy':'weather-cloudy',
  'rainy':'weather-rainy','pouring':'weather-pouring','lightning':'weather-lightning','lightning-rainy':'weather-lightning-rainy',
  'fog':'weather-fog','windy':'weather-windy','windy-variant':'weather-windy-variant','hail':'weather-hail','snowy':'weather-snowy'};
const WC = (c) => ['sunny'].includes(c) ? '{{amber}}' : c === 'clear-night' ? '{{indigo}}' : ['rainy','pouring','lightning-rainy','lightning'].includes(c) ? '{{sky}}' : '{{muted}}';
const wname = (c) => WN[c] || (c || '').replace(/-/g, ' ');
const wico = (c, sz, col) => `<ha-icon icon='mdi:${WI[c] || 'weather-partly-cloudy'}' style='--mdc-icon-size:${sz}px;width:${sz}px;color:${col || WC(c)}'></ha-icon>`;
const tf = (d) => d.toLocaleTimeString('en-US', {hour: 'numeric', minute: '2-digit'});
const hf = (d) => d.toLocaleTimeString('en-US', {hour: 'numeric'}).replace(' ', '\u202f');
const sun = states['sun.sun']; const elev = sun ? Number(sun.attributes.elevation) : -10;
const rise = sun ? new Date(sun.attributes.next_rising) : new Date(); const sset = sun ? new Date(sun.attributes.next_setting) : new Date();
const isDay = elev > 0;
const dayLen = (((sset - rise) % 86400000) + 86400000) % 86400000;
const wx = states['{{WEATHER}}']; const cond = wx ? wx.state : 'sunny'; const temp = wx ? Math.round(wx.attributes.temperature) : null;
const fc = states['{{FC}}'] ? states['{{FC}}'].attributes : {}; const hourly = fc.hourly || []; const daily = fc.daily || [];
"""
# House scene: sky follows the sun, clouds/rain follow the weather, windows glow when lights are on.
SCENE_SVG = r"""
const skyc = elev > 12 ? ['#1d4ed8','#3b82f6','#7dd3fc'] : elev > 0 ? ['#6d28d9','#ec4899','#fdba74'] : elev > -8 ? ['#312e81','#7c3aed','#f472b6'] : ['#0a1033','#1e1b4b','#3730a3'];
const at = (d, o = 0) => `animation-duration:${d}s;animation-delay:-${((Date.now() / 1000 + o) % (d * 2)).toFixed(2)}s`;   // follows the clock, so a redraw every minute doesn't restart it
const cloudy = ['cloudy','partlycloudy','rainy','pouring','lightning-rainy','lightning','fog','windy','windy-variant'].includes(cond);
const windy = ['windy','windy-variant'].includes(cond), thunder = ['lightning','lightning-rainy'].includes(cond), clear = ['sunny','clear-night','partlycloudy'].includes(cond);
const rain = ['rainy','pouring','lightning-rainy'].includes(cond);
const lit = Number((states['{{LIGHTS_ON}}'] || {}).state) > 0;
let sx = 200, sy = 52;
if (isDay) { const r0 = rise - 86400000; const f = Math.max(0, Math.min(1, (Date.now() - r0) / (sset - r0))); sx = 40 + f * 320; sy = 150 - Math.sin(f * Math.PI) * 112; }
const stars = isDay ? '' : [[30,30,1.2],[70,58,.9],[115,22,1.4],[160,48,1],[205,18,1.1],[245,62,.8],[350,28,1.2],[380,70,.9],[95,88,.8],[190,80,1],[-150,40,1.1],[-90,74,.9],[-40,20,1.2],[440,36,1],[500,80,.9],[560,24,1.2]]
  .map((s, i) => `<circle cx='${s[0]}' cy='${s[1]}' r='${s[2]}' fill='#fff' class='tw' style='${at(2.4 + (i % 4) * .7, i)}'/>`).join('');
const orb = isDay
  ? `<circle cx='${sx}' cy='${sy}' r='34' fill='#fde68a' class='hl' style='${at(5)}'/>${clear ? `<g class='ry' style='${at(60)}' stroke='#fde68a' stroke-width='2.5' stroke-linecap='round' opacity='.55'>${[0,45,90,135,180,225,270,315].map(a => `<line x1='${sx}' y1='${sy - 26}' x2='${sx}' y2='${sy - 32}' transform='rotate(${a} ${sx} ${sy})'/>`).join('')}</g>` : ''}<circle cx='${sx}' cy='${sy}' r='20' fill='url(#sg)'/>`
  : `<circle cx='${sx}' cy='${sy}' r='26' fill='#c7d2fe' class='hl' style='${at(6)}'/><circle cx='${sx}' cy='${sy}' r='14' fill='#eef2ff'/><circle cx='${sx - 4}' cy='${sy - 3}' r='3' fill='#c7d2fe'/><circle cx='${sx + 5}' cy='${sy + 4}' r='2.2' fill='#c7d2fe'/>`;
const cloud = (x, y, s, o) => `<g class='dr' style='${at(windy ? 9 : 20 + x / 25, x)}' opacity='${o}'><ellipse cx='${x}' cy='${y}' rx='${30 * s}' ry='${12 * s}' fill='#fff'/><ellipse cx='${x - 12 * s}' cy='${y - 8 * s}' rx='${16 * s}' ry='${12 * s}' fill='#fff'/><ellipse cx='${x + 10 * s}' cy='${y - 11 * s}' rx='${18 * s}' ry='${14 * s}' fill='#fff'/></g>`;
const clouds = cloudy ? cloud(150, 100, 1, isDay ? .9 : .35) + cloud(245, 64, .75, isDay ? .75 : .3) + (cond === 'cloudy' || rain ? cloud(60, 116, .9, isDay ? .8 : .3) : '') : '';
const drops = rain ? Array.from({length: 26}, (_, i) => `<line x1='${15 + i * 15}' y1='${70 + (i % 3) * 12}' x2='${11 + i * 15}' y2='${80 + (i % 3) * 12}' stroke='#bae6fd' stroke-width='2' stroke-linecap='round' class='rn' style='${at(.9, (i % 5) * .18)}'/>`).join('') : '';
const shoot = !isDay && clear ? `<g class='sh' style='${at(14)}'><line x1='262' y1='6' x2='292' y2='-6' stroke='#fff' stroke-width='1.8' stroke-linecap='round'/></g>` : '';
const bird = (y, k, o) => `<g class='bd' style='${at(38, o)}'><path d='M0 ${y} q ${4 * k} ${-5 * k} ${8 * k} 0 q ${4 * k} ${-5 * k} ${8 * k} 0' fill='none' stroke='#1e293b' stroke-opacity='.6' stroke-width='1.8' stroke-linecap='round' class='fp' style='${at(.55, o)}'/></g>`;
const birds = isDay && clear ? bird(88, 1, 0) + bird(98, .8, 1.4) + bird(80, .7, 20) : '';
const wind = windy ? [[60, 0], [84, 1.3], [106, 2.4]].map(([y, o]) => `<path d='M0 ${y} q 22 -9 44 0 t 44 0' fill='none' stroke='#fff' stroke-opacity='.5' stroke-width='2' stroke-linecap='round' class='wd' style='${at(4.5, o)}'/>`).join('') : '';
const mist = cond === 'fog' ? [[104, 0], [126, 7], [150, 13]].map(([y, o]) => `<ellipse cx='200' cy='${y}' rx='330' ry='20' fill='url(#mg)' opacity='${isDay ? .8 : .3}' class='fg' style='${at(16, o)}'/>`).join('') : '';
const bolt = thunder ? `<path d='M152 104 l-9 17 h9 l-6 17 l19 -23 h-9 l6 -11z' fill='#fde047' class='fl' style='${at(8)}'/><rect x='-200' width='800' height='200' fill='#e0e7ff' class='fs' style='${at(8)}'/>` : '';
const smoke = [0, 2, 4].map(o => `<circle cx='39' cy='-5' r='3.4' fill='${isDay ? '#fff' : '#cbd5e1'}' class='sm' style='${at(6, o)}'/>`).join('');
const win = lit ? '{{lamp}}' : (isDay ? '#cbd5e1' : '#334155');
const glow = lit && !isDay ? `<circle cx='286' cy='140' r='46' fill='url(#lg)' class='gl' style='${at(4)}'/>` : '';
const hills = isDay ? ['#34d399','#059669','#047857'] : ['#3b3f8f','#272a6b','#1a1c4d'];
const svg = `<svg viewBox='0 0 800 200' preserveAspectRatio='xMidYMax slice' style='position:absolute;inset:0;width:100%;height:100%'>
<defs><linearGradient id='sk' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='${skyc[0]}'/><stop offset='.6' stop-color='${skyc[1]}'/><stop offset='1' stop-color='${skyc[2]}'/></linearGradient>
<radialGradient id='sg'><stop offset='0' stop-color='#fffbeb'/><stop offset='.6' stop-color='#fcd34d'/><stop offset='1' stop-color='#fb923c'/></radialGradient>
<radialGradient id='mg'><stop offset='0' stop-color='#fff' stop-opacity='.9'/><stop offset='1' stop-color='#fff' stop-opacity='0'/></radialGradient><radialGradient id='lg'><stop offset='0' stop-color='#ffc65c' stop-opacity='.55'/><stop offset='1' stop-color='#ffc65c' stop-opacity='0'/></radialGradient></defs>
<rect width='800' height='200' fill='url(#sk)'/><g transform='translate(200 0)'>${stars}${shoot}${orb}${birds}${clouds}${wind}${drops}${bolt}
<path d='M-200 140 Q -100 124 0 150 Q 70 118 150 138 T 300 128 T 400 132 T 600 136 V200 H-200Z' fill='${hills[0]}' opacity='.85'/>
<path d='M-200 166 Q -90 150 0 170 Q 90 140 190 160 T 400 152 T 600 160 V200 H-200Z' fill='${hills[1]}'/>${mist}${glow}
<g transform='translate(262 116)'>${smoke}<rect x='36' y='-3' width='6' height='12' fill='${isDay ? '#94a3b8' : '#334155'}'/><rect x='0' y='14' width='48' height='30' rx='3' fill='${isDay ? '#f8fafc' : '#475569'}'/><path d='M-5 16 L24 -4 L53 16Z' fill='${isDay ? '#f87171' : '#7f1d1d'}'/>
<rect x='7' y='22' width='9' height='9' rx='1.5' fill='${win}'/><rect x='32' y='22' width='9' height='9' rx='1.5' fill='${win}'/><rect x='20' y='30' width='8' height='14' rx='1.5' fill='${isDay ? '#94a3b8' : '#1e293b'}'/></g>
<path d='M-200 182 Q -80 172 0 186 Q 120 168 240 182 T 400 178 T 600 184 V200 H-200Z' fill='${hills[2]}'/></g></svg>`;
"""
ANIM = ("@keyframes tw { 0%,100% { opacity: .9 } 50% { opacity: .25 } } .tw { animation: tw 3s ease-in-out infinite; }"
        " @keyframes dr { from { transform: translateX(-24px) } to { transform: translateX(24px) } } .dr { animation: dr 34s ease-in-out infinite alternate; }"
        " @keyframes rn { from { transform: translateY(-8px); opacity: 0 } 40% { opacity: 1 } to { transform: translateY(22px); opacity: 0 } } .rn { animation: rn .9s linear infinite; }"
        " @keyframes hl { 0%, 100% { opacity: .16; transform: scale(.94) } 50% { opacity: .36; transform: scale(1.12) } } .hl { animation: hl 5s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }"
        " @keyframes ry { to { transform: rotate(360deg) } } .ry { animation: ry 60s linear infinite; transform-box: fill-box; transform-origin: center; }"
        " @keyframes sh { 0%, 86% { opacity: 0; transform: none } 88% { opacity: 1 } 95%, 100% { opacity: 0; transform: translate(-150px, 60px) } } .sh { animation: sh 14s ease-in infinite; opacity: 0; }"
        " @keyframes bd { from { transform: translateX(-220px) } to { transform: translateX(620px) } } .bd { animation: bd 38s linear infinite; }"
        " @keyframes fp { to { transform: scaleY(.35) } } .fp { animation: fp .55s ease-in-out infinite alternate; transform-box: fill-box; transform-origin: bottom; }"
        " @keyframes wd { 0% { opacity: 0; transform: translateX(-120px) } 30%, 60% { opacity: 1 } 100% { opacity: 0; transform: translateX(440px) } } .wd { animation: wd 4.5s ease-in-out infinite; }"
        " @keyframes fg { from { transform: translateX(-50px) } to { transform: translateX(50px) } } .fg { animation: fg 16s ease-in-out infinite alternate; }"
        " @keyframes fl { 0%, 89%, 100% { opacity: 0 } 90%, 95% { opacity: 1 } } .fl { animation: fl 8s linear infinite; opacity: 0; }"
        " @keyframes fs { 0%, 89%, 100% { opacity: 0 } 91% { opacity: .22 } } .fs { animation: fs 8s ease-out infinite; opacity: 0; }"   # one soft flash, never a strobe
        " @keyframes sm { 0% { opacity: 0; transform: none } 15% { opacity: .55 } 100% { opacity: 0; transform: translate(12px, -26px) scale(2) } } .sm { animation: sm 6s ease-out infinite; transform-box: fill-box; transform-origin: center; }"
        " @keyframes gl { 50% { opacity: .65 } } .gl { animation: gl 4s ease-in-out infinite; }"
        " @media(prefers-reduced-motion: reduce) { .tw, .dr, .rn, .hl, .ry, .sh, .bd, .fp, .wd, .fg, .fl, .fs, .sm, .gl { animation: none; } }")

# ---------------------------------------------------------------- templates
CARD = [{"font-family": FONT}, {"background": v("surface")}, {"border": f"1px solid {v('line')}"},
        {"border-radius": "22px"}, {"box-shadow": "0 8px 24px rgba(5,8,30,.25)"}, {"color": v("ink")}]
PRESS = ("ha-card { transition: transform .12s, box-shadow .2s, background .3s; } ha-card:active { transform: scale(.97); }"
         " .ellipsis:not(#name):not(#label):not(#state) { overflow: visible; }"   # custom fields (On pill, power button): let their glow show, not a square
         " ha-card:focus-visible { outline: 2px solid #60a5fa; outline-offset: 2px; }"
         " @media(prefers-reduced-motion: reduce) { ha-card { transition: none; transform: none !important; } }")


def bubble(hue_js, on_js="false", size=44, radius=14):
    """Icon bubble styles for img_cell + icon: tinted by hue, filled when on."""
    return ([{"width": f"{size}px"}, {"height": f"{size}px"}, {"border-radius": f"{radius}px"},
             {"background": J(f"const h = {hue_js}; return ({on_js}) ? `linear-gradient(135deg, ${{h}}, ${{h}}bb)` : `${{h}}2e`;")}],
            [{"width": f"{int(size * .52)}px"},
             {"color": J(f"const h = {hue_js}; return ({on_js}) ? '#16123a' : h;")}])


_bi, _bc = bubble("variables.hue")
_ANYON_EXPR = "JSON.parse(variables.ids || '[]').some(i => states[i] && states[i].state === 'on')"
_ri, _rc = bubble(f"({_ANYON_EXPR} ? '{{{{lamp}}}}' : variables.hue)", _ANYON_EXPR)
REC_JS = "const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; "   # scene button phase from script.lamplight_scene (busy = orbit light, max 20 s; done = 10 s undo window)
# The one Lamplight loading look ("Orbit light"): a gold comet circles the icon while --ll-busy is 1.
LOADING_CSS = (" #img-cell::before { content: ''; position: absolute; inset: -5px; border-radius: inherit; padding: 3px; pointer-events: none;"
               " background: conic-gradient(from var(--ll-orbit), transparent 0 55%, #ffe7a800 55%, #ffe7a8 88%, #fff 100%);"
               " -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude;"
               " filter: drop-shadow(0 0 6px #ffd27a); opacity: var(--ll-busy, 0); transition: opacity .25s;"
               " animation: llorbit .9s linear infinite; }"
               " @property --ll-orbit { syntax: '<angle>'; inherits: false; initial-value: 0deg; }"   # the light moves, the frame stays: follows any shape
               " @keyframes llorbit { to { --ll-orbit: 360deg; } }")
OPT_ACTIVE = "const cur = variables.attr ? (entity && entity.attributes[variables.attr]) : (entity && entity.state); const active = String(cur) === String(variables.val); "

TEMPLATES = {
    "ll_base": {
        "show_state": False, "show_label": False,
        "extra_styles": PRESS,
        "hold_action": {"action": "none"}, "double_tap_action": {"action": "none"},
        "styles": {"card": CARD, "name": [{"font-family": FONT}], "label": [{"font-family": FONT}]},
    },
    # A card drawn from one HTML custom field (headers, weather, status cards). Not tappable unless given an action.
    "ll_html": {
        "template": "ll_base", "show_name": False, "show_icon": False, "tap_action": {"action": "none"},
        "extra_styles": "ha-card:active { transform: none; } " + ANIM,
        "styles": {"card": [{"padding": "18px"}],
                   "grid": [{"grid-template-areas": '"body"'}, {"grid-template-columns": "minmax(0, 1fr)"}],
                   "custom_fields": {"body": [{"justify-self": "stretch"}, {"text-align": "left"}, {"min-width": "0"}]}},
    },
    "ll_sec": {
        "show_icon": False, "show_label": True, "show_state": False,
        "tap_action": {"action": "[[[ return variables.link ? 'navigate' : 'none'; ]]]",
                       "navigation_path": "[[[ return variables.link || ''; ]]]"},
        "variables": {"link": "", "linktext": "", "undo": ""},
        "label": "[[[ const U = variables.undo ? JSON.parse(variables.undo) : []; const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; if (U.some(k => (R[k] || {}).phase === 'done')) return \"<span style='color:var(--ll-muted)'>Tap to undo</span>\"; return variables.linktext ? variables.linktext + ' ›' : ''; ]]]",
        "styles": {
            "card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "2px 8px"}, {"margin": "2px -4px 0"},
                     {"min-height": "36px"}, {"box-sizing": "border-box"}, {"font-family": FONT}],
            "grid": [{"grid-template-areas": '"n l"'}, {"grid-template-columns": "1fr auto"}, {"grid-template-rows": "1fr"}, {"align-items": "center"}],
            "name": [{"justify-self": "start"}, {"font-size": "19px"}, {"font-weight": "800"}, {"color": v("ink")}, {"font-family": FONT}],
            "label": [{"font-size": "14px"}, {"font-weight": "700"}, {"color": T["sky"]}, {"font-family": FONT}],
        },
    },
    # "At a glance" tile: caption, big value, small sub line, tinted icon bubble
    "ll_tile": {
        "template": "ll_base", "show_label": True,
        "variables": {"hue": T["sky"], "cap": ""},
        "custom_fields": {"cap": "[[[ return variables.cap; ]]]"},
        "styles": {
            "card": [{"padding": "clamp(10px, 3vw, 12px)"}, {"min-height": "78px"}],
            "grid": [{"grid-template-areas": '"i cap" "i n" "i l"'}, {"grid-template-columns": "40px minmax(0, 1fr)"},
                     {"grid-template-rows": "auto auto auto"}, {"column-gap": "clamp(6px, 2.4vw, 10px)"}, {"align-content": "center"}],
            "img_cell": _bi, "icon": _bc,
            "custom_fields": {"cap": [{"justify-self": "start"}, {"font-size": "clamp(11.5px, 3.4vw, 12px)"}, {"font-weight": "700"}, {"color": v("muted")}, {"letter-spacing": "clamp(0px, calc(1vw - 3.6px), .2px)"}, {"max-width": "100%"}, {"white-space": "nowrap"}, {"overflow": "hidden"}, {"text-overflow": "ellipsis"}]},
            "name": [{"justify-self": "start"}, {"font-size": "clamp(14px, 4.4vw, 19px)"}, {"font-weight": "800"}, {"line-height": "24px"}, {"white-space": "nowrap"}, {"overflow": "hidden"}, {"text-overflow": "ellipsis"}, {"max-width": "100%"}],
            "label": [{"justify-self": "start"}, {"text-align": "left"}, {"font-size": "12px"}, {"font-weight": "600"}, {"line-height": "15px"}, {"color": v("muted")}, {"white-space": "normal"}, {"max-width": "100%"}],
        },
    },
    "ll_scene": {
        "template": "ll_base", "show_label": True,
        "variables": {"hue": T["teal"]},
        "tap_action": {"action": "perform-action", "perform_action": "script.lamplight_scene",
                       "data": {"key": "[[[ return variables.key; ]]]", "script": "[[[ return variables.script; ]]]",
                                "ids": "[[[ return JSON.stringify(variables.ids || []); ]]]", "on_ids": "[[[ return JSON.stringify(variables.on_ids || []); ]]]",
                                "off_ids": "[[[ return JSON.stringify(variables.off_ids || []); ]]]", "settle": "[[[ return String(variables.settle || 0); ]]]",
                                "day_off": "[[[ return JSON.stringify(variables.day_off || []); ]]]", "not_all_on": "[[[ return JSON.stringify(variables.not_all_on || []); ]]]"}},
        "hold_action": {"action": "more-info"},
        "extra_styles": PRESS + LOADING_CSS,
        "custom_fields": {"st": J("const ok = (ids, want) => ids.every(i => !states[i] || ['unavailable','unknown'].includes(states[i].state) || states[i].state === want); const known = [...(variables.on_ids||[]), ...(variables.off_ids||[])].some(i => states[i] && !['unavailable','unknown'].includes(states[i].state)); const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; const a = !busy && ((entity && !variables.vac && entity.state === 'on') || (known && ok(variables.on_ids||[], 'on') && ok(variables.off_ids||[], 'off') && ((states['sun.sun'] || {}).state !== 'above_horizon' || ok(variables.day_off||[], 'off')) && !((variables.not_all_on||[]).length && variables.not_all_on.every(i => states[i] && states[i].state === 'on')))); return a ? `<span style='display:inline-block;padding:3px 9px;border-radius:999px;background:{{lamp}};color:{{on-lamp}};font-size:11px;font-weight:800;box-shadow:0 0 12px #ffc65c88'>On</span>` : '';")},
        "label": J(REC_JS + "if (!variables.key) return (variables.vac ? variables.busy : entity && entity.state === 'on') ? 'Starting…' : (variables.sub || ''); return undo ? 'Tap to undo' : (variables.sub || '');"),
        "styles": {
            "card": [{"height": "var(--ll-scene-h, 112px)"}, {"border-radius": "24px"}, {"padding": "14px"}, {"filter": J("const ok = (ids, want) => ids.every(i => !states[i] || ['unavailable','unknown'].includes(states[i].state) || states[i].state === want); const known = [...(variables.on_ids||[]), ...(variables.off_ids||[])].some(i => states[i] && !['unavailable','unknown'].includes(states[i].state)); const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; const a = !busy && ((entity && !variables.vac && entity.state === 'on') || (known && ok(variables.on_ids||[], 'on') && ok(variables.off_ids||[], 'off') && ((states['sun.sun'] || {}).state !== 'above_horizon' || ok(variables.day_off||[], 'off')) && !((variables.not_all_on||[]).length && variables.not_all_on.every(i => states[i] && states[i].state === 'on')))); return a || busy ? 'none' : 'saturate(.55)';")}, {"transition": "filter .3s"},
                     {"background": J("const ok = (ids, want) => ids.every(i => !states[i] || ['unavailable','unknown'].includes(states[i].state) || states[i].state === want); const known = [...(variables.on_ids||[]), ...(variables.off_ids||[])].some(i => states[i] && !['unavailable','unknown'].includes(states[i].state)); const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; const a = !busy && ((entity && !variables.vac && entity.state === 'on') || (known && ok(variables.on_ids||[], 'on') && ok(variables.off_ids||[], 'off') && ((states['sun.sun'] || {}).state !== 'above_horizon' || ok(variables.day_off||[], 'off')) && !((variables.not_all_on||[]).length && variables.not_all_on.every(i => states[i] && states[i].state === 'on')))); return a ? 'linear-gradient(150deg, #ffc65c66, #ffc65c22)' : `linear-gradient(150deg, ${variables.hue}4d, ${variables.hue}14)`;")},
                     {"box-shadow": J("const ok = (ids, want) => ids.every(i => !states[i] || ['unavailable','unknown'].includes(states[i].state) || states[i].state === want); const known = [...(variables.on_ids||[]), ...(variables.off_ids||[])].some(i => states[i] && !['unavailable','unknown'].includes(states[i].state)); const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; const a = !busy && ((entity && !variables.vac && entity.state === 'on') || (known && ok(variables.on_ids||[], 'on') && ok(variables.off_ids||[], 'off') && ((states['sun.sun'] || {}).state !== 'above_horizon' || ok(variables.day_off||[], 'off')) && !((variables.not_all_on||[]).length && variables.not_all_on.every(i => states[i] && states[i].state === 'on')))); return a ? 'inset 0 0 0 2px {{lamp}}, 0 0 26px #ffc65c88' : '0 8px 24px rgba(5,8,30,.25)';")},
                     {"border": J("return `1px solid ${variables.hue}66`;")}],
            "grid": [{"grid-template-areas": '"i st" ". ." "n n" "l l"'}, {"grid-template-columns": "auto 1fr"}, {"grid-template-rows": "auto 1fr auto auto"},
                     {"justify-items": "start"}, {"height": "100%"}],
            "img_cell": [{"width": "42px"}, {"height": "42px"}, {"border-radius": "14px"}, {"justify-self": "start"}, {"position": "relative"}, {"overflow": "visible"}, {"--ll-busy": J(REC_JS + "return busy || variables.busy ? '1' : '0';")},
                         {"background": J("return `linear-gradient(135deg, ${variables.hue}, ${variables.hue}aa)`;")},
                         {"box-shadow": J("return `0 6px 16px ${variables.hue}55`;")}],
            "icon": [{"width": "23px"}, {"color": "#16123a"}],
            "custom_fields": {"st": [{"justify-self": "end"}, {"align-self": "start"}]},
            "name": [{"font-size": "15px"}, {"font-weight": "800"}, {"justify-self": "start"}, {"white-space": "nowrap"}, {"letter-spacing": "-.2px"}, {"max-width": "100%"}, {"overflow": "hidden"}, {"text-overflow": "ellipsis"}, {"text-align": "left"}],
            "label": [{"font-size": "clamp(11px, 3.3vw, 12px)"}, {"font-weight": "700"}, {"color": J("const ok = (ids, want) => ids.every(i => !states[i] || ['unavailable','unknown'].includes(states[i].state) || states[i].state === want); const known = [...(variables.on_ids||[]), ...(variables.off_ids||[])].some(i => states[i] && !['unavailable','unknown'].includes(states[i].state)); const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; const a = !busy && ((entity && !variables.vac && entity.state === 'on') || (known && ok(variables.on_ids||[], 'on') && ok(variables.off_ids||[], 'off') && ((states['sun.sun'] || {}).state !== 'above_horizon' || ok(variables.day_off||[], 'off')) && !((variables.not_all_on||[]).length && variables.not_all_on.every(i => states[i] && states[i].state === 'on')))); return a ? '{{lamp}}' : '{{muted}}';")}, {"justify-self": "start"}, {"min-height": "0px"}],
        },
    },
    # Round scene button (phone Home): reads as "tap to do it", unlike the info panels. Gold circle when the scene is on.
    "ll_scene_round": {
        "template": "ll_scene", "show_label": False,
        "styles": {
            "card": [{"height": "86px"}, {"padding": "4px 0"}, {"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"border-radius": "20px"}, {"overflow": "visible"}],
            "grid": [{"grid-template-areas": '"i" "n"'}, {"grid-template-columns": "1fr"}, {"grid-template-rows": "58px auto"}, {"row-gap": "6px"}, {"justify-items": "center"}, {"align-content": "center"}],
            "img_cell": [{"width": "58px"}, {"height": "58px"}, {"border-radius": "50%"}, {"justify-self": "center"}, {"position": "relative"}, {"overflow": "visible"}, {"--ll-busy": J(REC_JS + "return busy ? '1' : '0';")},
                         {"background": J("const ok = (ids, want) => ids.every(i => !states[i] || ['unavailable','unknown'].includes(states[i].state) || states[i].state === want); const known = [...(variables.on_ids||[]), ...(variables.off_ids||[])].some(i => states[i] && !['unavailable','unknown'].includes(states[i].state)); const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; const a = !busy && ((entity && !variables.vac && entity.state === 'on') || (known && ok(variables.on_ids||[], 'on') && ok(variables.off_ids||[], 'off') && ((states['sun.sun'] || {}).state !== 'above_horizon' || ok(variables.day_off||[], 'off')) && !((variables.not_all_on||[]).length && variables.not_all_on.every(i => states[i] && states[i].state === 'on')))); return a ? 'linear-gradient(135deg, {{lamp}}, #ffb02e)' : `linear-gradient(135deg, ${variables.hue}, ${variables.hue}aa)`;")},
                         {"box-shadow": J("const ok = (ids, want) => ids.every(i => !states[i] || ['unavailable','unknown'].includes(states[i].state) || states[i].state === want); const known = [...(variables.on_ids||[]), ...(variables.off_ids||[])].some(i => states[i] && !['unavailable','unknown'].includes(states[i].state)); const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; const a = !busy && ((entity && !variables.vac && entity.state === 'on') || (known && ok(variables.on_ids||[], 'on') && ok(variables.off_ids||[], 'off') && ((states['sun.sun'] || {}).state !== 'above_horizon' || ok(variables.day_off||[], 'off')) && !((variables.not_all_on||[]).length && variables.not_all_on.every(i => states[i] && states[i].state === 'on')))); return a ? '0 0 0 3px #ffc65c55, 0 0 22px #ffc65caa' : `0 6px 16px ${variables.hue}55`;")}],
            "icon": [{"width": "27px"}, {"color": "#16123a"}],
            "custom_fields": {"st": [{"display": "none"}]},
            "name": [{"font-size": "12.5px"}, {"font-weight": "800"}, {"justify-self": "center"}, {"text-align": "center"}, {"white-space": "nowrap"}, {"max-width": "100%"}, {"overflow": "hidden"}, {"text-overflow": "ellipsis"},
                     {"color": J("const ok = (ids, want) => ids.every(i => !states[i] || ['unavailable','unknown'].includes(states[i].state) || states[i].state === want); const known = [...(variables.on_ids||[]), ...(variables.off_ids||[])].some(i => states[i] && !['unavailable','unknown'].includes(states[i].state)); const R = ((states['sensor.lamplight_scenes'] || {}).attributes || {}).scenes || {}; const r = variables.key ? (R[variables.key] || {}) : {}; const busy = r.phase === 'busy' && Date.now() / 1000 - (r.t || 0) < 20, undo = r.phase === 'done'; const a = !busy && ((entity && !variables.vac && entity.state === 'on') || (known && ok(variables.on_ids||[], 'on') && ok(variables.off_ids||[], 'off') && ((states['sun.sun'] || {}).state !== 'above_horizon' || ok(variables.day_off||[], 'off')) && !((variables.not_all_on||[]).length && variables.not_all_on.every(i => states[i] && states[i].state === 'on')))); return a ? '{{lamp}}' : 'var(--ll-ink)';")}],
        },
    },
    # Room tile: tap switches the room, hold opens its lights. Bubble turns gold when any light is on.
    "ll_room": {
        "template": "ll_base", "show_label": True,
        "variables": {"ids": "[]", "hue": T["sky"]},
        "label": J(ANY_ON + "if (!ids.length || ids.every(i => ['unavailable','unknown'].includes(states[i].state))) return 'Offline';"
                   " return n === 0 ? 'All off' : (n === ids.length && n > 1 ? 'All on' : `${n} on`);"),
        "custom_fields": {"pw": J(ANY_ON + "return `<div style='width:34px;height:34px;border-radius:999px;display:flex;align-items:center;justify-content:center;"
                                  "background:${on ? '{{lamp}}' : 'var(--ll-raised)'};box-shadow:${on ? '0 0 18px #ffc65c88' : 'none'}'>"
                                  "<ha-icon icon='mdi:power' style='width:18px;color:${on ? '{{on-lamp}}' : '{{muted}}'}'></ha-icon></div>`;")},
        "styles": {
            "card": [{"height": "var(--ll-room-h, 116px)"}, {"padding": "14px 16px"},
                     {"background": J(ANY_ON + "return on ? 'linear-gradient(150deg, rgba(255,198,92,.20), rgba(255,255,255,.06))' : '{{surface}}';")}],
            "grid": [{"grid-template-areas": '"i . pw" "n n n" "l l l"'}, {"grid-template-columns": "44px 1fr 34px"},
                     {"grid-template-rows": "1fr auto auto"}, {"align-items": "start"}],
            "img_cell": _ri, "icon": _rc,
            "custom_fields": {"pw": [{"align-self": "start"}]},
            "name": [{"justify-self": "start"}, {"font-size": "clamp(14px, 4vw, 16px)"}, {"font-weight": "800"}, {"white-space": "nowrap"}, {"overflow": "hidden"}, {"text-overflow": "ellipsis"}, {"max-width": "100%"}, {"margin-top": "8px"}],
            "label": [{"justify-self": "start"}, {"font-size": "13px"}, {"font-weight": "700"},
                      {"color": J(ANY_ON + "return on ? '{{lamp}}' : '{{muted}}';")}],
        },
    },
    "ll_light": {
        "template": "ll_base", "show_name": True, "show_label": True,
        "tap_action": {"action": "toggle"},
        "hold_action": {"action": "more-info"},
        "variables": {"strip": ""},
        "name": "[[[ const s = entity; let n = s ? (s.attributes.friendly_name || s.entity_id) : '';"
                " n = n.replace(/^[12]F - .*?Switch( \\d+)? (?!Relay_|Left$|Center$|Right$)/, '').replace(/^Alex Bedroom Big Lights (?=Alex )/, '');"   # HA puts the wall switch's name before the light's own name
                " if (variables.strip) n = n.replace(new RegExp('^' + variables.strip + '\\\\s*', 'i'), '');"
                " n = n.replace(/^(1F|2F)\\s*-\\s*/, '').replace(/\\s*-\\s*Switch (\\d+)\\s*(Relay_)?/, ' $1 ')"
                ".replace(/Relay_/, '').replace(/\\s+(Old )?Generic$/i, '').replace(/\\s+/g, ' ').trim();"
                " n = n.replace(/^[A-Za-z]+ \\d+ (\\S+ \\S+.*)$/, '$1'); return n.charAt(0).toUpperCase() + n.slice(1); ]]]",
        "label": "[[[ return !entity ? '' : entity.state === 'on' ? 'On' : entity.state === 'off' ? 'Off' : 'Offline'; ]]]",
        "icon": "[[[ return entity && entity.state === 'on' ? 'mdi:lightbulb-on' : 'mdi:lightbulb-outline'; ]]]",
        "state": [{"value": "on", "styles": {"card": [{"background": "linear-gradient(150deg, #ffd27a, #ffb347)"}, {"border-color": "#ffc65c"},
                                                       {"box-shadow": "0 0 30px rgba(255,198,92,0.35)"}],
                                              "name": [{"color": T["on-lamp"]}], "label": [{"color": T["on-lamp"]}],
                                              "icon": [{"color": T["on-lamp"]}], "img_cell": [{"background": "rgba(255,255,255,.35)"}]}},
                  {"value": "unavailable", "styles": {"card": [{"opacity": "0.45"}]}}],
        "styles": {
            "card": [{"height": "106px"}, {"padding": "12px 14px"}],
            "grid": [{"grid-template-areas": '"i" "n" "l"'}, {"grid-template-rows": "1fr auto auto"}, {"justify-items": "start"}],
            "img_cell": [{"justify-self": "start"}, {"align-self": "start"}, {"width": "38px"}, {"height": "38px"}, {"border-radius": "12px"}, {"background": "rgba(255,198,92,.14)"}],
            "icon": [{"width": "22px"}, {"color": T["lamp"]}],
            "name": [{"font-size": "14px"}, {"font-weight": "800"}, {"justify-self": "start"}, {"text-align": "left"},
                     {"white-space": "nowrap"}, {"overflow": "hidden"}, {"text-overflow": "ellipsis"}, {"max-width": "100%"}],
            "label": [{"font-size": "12px"}, {"font-weight": "700"}, {"color": v("muted")}, {"justify-self": "start"}],
        },
    },
    # One choice in a segmented picker (vacuum mode, suction, passes, rooms)
    "ll_opt": {
        "template": "ll_base",
        "variables": {"val": "", "attr": "", "hue": T["teal"]},
        "styles": {
            "card": [{"height": "var(--ll-opt-h, 68px)"}, {"padding": "8px 6px"}, {"border-radius": "18px"},
                     {"background": J(OPT_ACTIVE + "return active ? `linear-gradient(150deg, ${variables.hue}55, ${variables.hue}22)` : '{{surface}}';")},
                     {"border": J(OPT_ACTIVE + "return active ? `1.5px solid ${variables.hue}` : '1px solid {{line}}';")}],
            "grid": [{"grid-template-areas": '"i" "n"'}, {"grid-template-rows": "auto auto"}, {"row-gap": "6px"}, {"align-content": "center"}, {"height": "100%"}],
            "img_cell": [{"height": "24px"}, {"width": "100%"}],
            "icon": [{"width": "22px"}, {"color": J(OPT_ACTIVE + "return active ? variables.hue : '{{muted}}';")}],
            "name": [{"font-size": "clamp(12px, 3.6vw, 13px)"}, {"font-weight": "800"}, {"white-space": "nowrap"},
                     {"color": J(OPT_ACTIVE + "return active ? '{{ink}}' : '{{muted}}';")}],
        },
    },
    # Pill action button (Start cleaning / Dock / Stop); primary = filled
    "ll_btn": {
        "template": "ll_base",
        "variables": {"hue": T["green"], "primary": False, "busy": False},
        "extra_styles": PRESS + LOADING_CSS,
        "styles": {
            "img_cell": [{"width": "24px"}, {"height": "24px"}, {"border-radius": "50%"}, {"position": "relative"}, {"overflow": "visible"},
                         {"--ll-busy": J("return variables.busy ? '1' : '0';")}],
            "card": [{"height": "60px"}, {"border-radius": "20px"}, {"padding": "0 4px"},
                     {"background": J("return variables.primary ? `linear-gradient(135deg, ${variables.hue}, ${variables.hue}cc)` : '{{surface}}';")},
                     {"box-shadow": J("return variables.primary ? `0 10px 24px ${variables.hue}55` : 'none';")}],
            "grid": [{"grid-template-areas": '"i n"'}, {"grid-template-columns": "auto auto"}, {"justify-content": "center"}, {"column-gap": "5px"}],
            "icon": [{"width": "22px"}, {"color": J("return variables.primary ? '#0d2a1a' : '{{ink}}';")}],
            "name": [{"font-size": "15px"}, {"font-weight": "800"}, {"color": J("return variables.primary ? '#0d2a1a' : '{{ink}}';")}],
        },
    },
    "ll_person": {
        "template": "ll_base", "show_icon": False, "show_label": True,
        "variables": {"color": "#60a5fa", "short": ""},
        "name": "[[[ return variables.short; ]]]",
        "label": "[[[ const s = entity ? entity.state : 'unknown'; if (['unknown','unavailable'].includes(s)) return '—';"
                 " const sv = states[variables.since], d = new Date(sv && !isNaN(sv.attributes.timestamp) ? sv.attributes.timestamp * 1000 : entity.last_changed), today = d.toDateString() === new Date().toDateString();"
                 " const t = today ? d.toLocaleTimeString('en-US', {hour: 'numeric', minute: '2-digit'}) : d.toLocaleDateString('en-US', {weekday: 'short'});"
                 " return s === 'home' ? t : (s === 'not_home' ? 'Left ' + t : s); ]]]",
        "custom_fields": {"av": "[[[ const home = entity && entity.state === 'home';"
                                " return `<div style='position:relative;width:52px;height:52px;border-radius:999px;background:linear-gradient(135deg, ${variables.color}, ${variables.color}99);"
                                "display:flex;align-items:center;justify-content:center;font-weight:800;font-size:22px;color:#16123a;"
                                "box-shadow:${home ? '0 0 0 3px var(--ll-solid), 0 0 0 5px ' + variables.color + ', 0 6px 18px ' + variables.color + '55' : 'none'};opacity:${home ? 1 : .45}'>${variables.short.charAt(0)}"
                                "${home ? `<span style='position:absolute;right:0;bottom:0;width:14px;height:14px;border-radius:999px;background:#34d399;border:2px solid var(--ll-solid)'></span>` : ''}</div>`; ]]]"},
        "tap_action": {"action": "more-info"},
        "styles": {
            "card": [{"padding": "14px 6px"}, {"min-width": "64px"}, {"height": "128px"}],
            "grid": [{"grid-template-areas": '"av" "n" "l"'}, {"grid-template-rows": "58px 20px 18px"},
                     {"justify-items": "center"}, {"row-gap": "2px"}],
            "custom_fields": {"av": [{"height": "58px"}, {"align-self": "center"}, {"display": "flex"}, {"align-items": "center"}, {"overflow": "visible"}]},
            "name": [{"font-size": "14px"}, {"font-weight": "800"}],
            "label": [{"font-size": "12px"}, {"font-weight": "700"}, {"color": J("return entity && entity.state === 'home' ? '{{ok}}' : '{{muted}}';")}],
        },
    },
    # Tablet top tab / phone bottom tab. hue colours the active tab.
    "ll_tab": {
        "template": "ll_base", "show_name": True,
        "variables": {"cur": False, "hue": T["indigo"], "path": ""},
        "tap_action": {"action": "navigate", "navigation_path": "[[[ return variables.path; ]]]"},
        "styles": {
            "card": [{"height": "56px"}, {"border-radius": "16px"}, {"padding": "0 14px"},
                     {"background": J("return variables.cur ? `linear-gradient(135deg, ${variables.hue}66, ${variables.hue}26)` : 'none';")},
                     {"border": J("return variables.cur ? `1px solid ${variables.hue}88` : '1px solid transparent';")}, {"box-shadow": "none"}],
            "grid": [{"grid-template-areas": '"i n"'}, {"grid-template-columns": "22px auto"}, {"column-gap": "8px"}, {"justify-content": "center"}],
            "icon": [{"width": "20px"}, {"color": J("return variables.cur ? variables.hue : '{{muted}}';")}],
            "name": [{"font-size": "14px"}, {"font-weight": "800"}, {"color": J("return variables.cur ? '{{ink}}' : '{{muted}}';")}],
        },
    },
    "ll_navb": {
        "template": "ll_tab",
        "styles": {
            "card": [{"height": "58px"}, {"padding": "4px 0"}, {"background": "none"}, {"border": "none"}],
            "grid": [{"grid-template-areas": '"i" "n"'}, {"grid-template-columns": "1fr"}, {"row-gap": "2px"}],
            "img_cell": [{"width": "48px"}, {"height": "30px"}, {"border-radius": "999px"}, {"justify-self": "center"},
                         {"background": J("return variables.cur ? `${variables.hue}40` : 'none';")}],
            "icon": [{"width": "22px"}],
            "name": [{"font-size": "12px"}],
        },
    },
}


# ---------------------------------------------------------------- card builders
def bc(template, **kw):
    c = {"type": "custom:button-card", "template": template}
    c.update(kw)
    return c


def html(body_js, triggers, tap=None, pad=None, extra=None):
    c = bc("ll_html", custom_fields={"body": J(body_js)}, triggers_update=triggers)
    if tap:
        c["tap_action"] = tap
    if pad is not None:
        c["styles"] = {"card": [{"padding": pad}]}
    if extra:
        c.setdefault("styles", {}).setdefault("card", []).extend(extra)
    return c


def hint(text):
    return {"type": "markdown", "content": text,
            "card_mod": {"style": "ha-card { background: none; border: none; box-shadow: none; color: " + T['muted'] + "; font-family: " + FONT + "; font-size: 13px; font-weight: 600; padding: 0 4px 6px; } ha-markdown { padding: 0 !important; }"}}





ROOM_HINT = hint("Tap to switch · hold to see each light")


def sec(title, link=None, linktext=None, undo=()):
    """Section heading; undo = scene keys whose 10 s undo window shows 'Tap to undo' on the right."""
    c = bc("ll_sec", name=title)
    if link:
        c["variables"] = {"link": link, "linktext": linktext or "See all"}
    if undo:
        c.setdefault("variables", {})["undo"] = json.dumps(list(undo))
        c["triggers_update"] = ["sensor.lamplight_scenes"]
    return c


MOTION_LIGHTS = ["switch.2f_hallway_switch_2_left", "switch.2f_hallway_switch_2_right", "switch.1f_door_switch_4_center"]   # motion automations own these


def scene_touched(key):
    """Every light a scene's script switches (group members + others, switch/light targets, nested if/then,
    the Alex room preset script); motion lights left out so an undo never fights the motion automations."""
    out = []
    def walk(x):
        if isinstance(x, list):
            for i in x: walk(i)
        elif isinstance(x, dict):
            act = x.get("action", "")
            v = (x.get("data") or {}).get("variables") or {}
            out.extend(v.get("members", []) + v.get("others", []))
            if act.split(".")[0] in ("switch", "light") and act.split(".")[-1] in ("turn_on", "turn_off"):
                ids = (x.get("target") or {}).get("entity_id", [])
                out.extend([ids] if isinstance(ids, str) else ids)
            tgt = (x.get("target") or {}).get("entity_id", "")
            if act == "script.alex_room_set_lights" or tgt == "script.alex_room_set_lights":
                out.extend(Alex_LIGHTS)
            for k in ("sequence", "then", "else", "parallel", "default"):
                if k in x: walk(x[k])
    walk(SCRIPTS.get(SCENES[key][3].split(".", 1)[1], {}).get("sequence", []))
    return [e for e in dict.fromkeys(out) if e not in MOTION_LIGHTS]


Alex_SMALL = ["switch.alex_bedroom_small_lights_l1", "switch.alex_bedroom_small_lights_l2", "switch.alex_bedroom_small_lights_l3", "light.alex_bedroom_big_lamp",
             "light.alex_bedroom_small_lamp"]
Alex_BIG = ["switch.alex_bedroom_big_light", "switch.alex_bedroom_cabinet_light"]
Alex_PRESETS = {"bright": (Alex_SMALL + Alex_BIG, []), "relax": (Alex_SMALL, Alex_BIG), "main": (Alex_SMALL + Alex_BIG[:1], Alex_BIG[1:]), "dim": (Alex_SMALL[3:], Alex_SMALL[:3] + Alex_BIG), "off": ([], Alex_SMALL + Alex_BIG)}


def _scene_steps(steps, on, off, day_off):
    """Collect what a scene sets: group members + others, switch/light steps, Alex presets; daytime-only steps go to day_off."""
    for st in steps or []:
        v = (st.get("data") or {}).get("variables") or {}
        if v.get("state") in ("on", "off"):
            (on if v["state"] == "on" else off).extend(v.get("members", []) + v.get("others", []))
        act = st.get("action", "")
        if act in ("switch.turn_on", "switch.turn_off", "light.turn_on", "light.turn_off"):
            ids = (st.get("target") or {}).get("entity_id", [])
            (on if act.endswith("_on") else off).extend([ids] if isinstance(ids, str) else ids)
        if act == "script.alex_room_set_lights" or (st.get("target") or {}).get("entity_id") == "script.alex_room_set_lights":
            pr = (st.get("data") or {}).get("preset") or v.get("preset")
            if pr in Alex_PRESETS:
                on.extend(Alex_PRESETS[pr][0]); off.extend(Alex_PRESETS[pr][1])
        if "parallel" in st:   # Emma Corners: on + off at the same time
            _scene_steps(st["parallel"], on, off, day_off)
        if "then" in st:   # only All off has one: outdoor lights off between sunrise and sunset
            d_on = []
            _scene_steps(st["then"], d_on, day_off, [])


def scene_status(key, day=False):
    """Which lights must be on / off for a scene to count as active (read from its script).
    day=True returns the lights that must also be off while the sun is up."""
    on, off, day_off = [], [], []
    _scene_steps(SCRIPTS.get(SCENES[key][3].split(".", 1)[1], {}).get("sequence", []), on, off, day_off)
    on, off = [e for e in dict.fromkeys(on) if e not in MOTION_LIGHTS], [e for e in dict.fromkeys(off) if e not in MOTION_LIGHTS]   # motion automations own those
    return day_off if day else (on, off)


SCENE_HOURS = {"dinner": [18, 21], "night": [21, 3]}  # suggested scene glows in these hours


def scene(key, h=None, sub=""):
    name, icon, hue, script = SCENES[key]
    c = bc("ll_scene", name=name, icon=icon, entity=script, triggers_update=[script, E["CLOCK"]] + scene_status(key)[0] + scene_status(key)[1],
           variables={"hue": T[hue], "script": script, "sub": sub, "suggest": SCENE_HOURS.get(key), "on_ids": scene_status(key)[0], "off_ids": scene_status(key)[1],
                      "key": key, "ids": scene_touched(key), "not_all_on": [m for m in scene_status("welcome")[0] if m not in scene_status("dinner")[0]] if key == "dinner" else [], "day_off": scene_status(key, day=True), "settle": 3.5 if "zigbee_group_switch" in json.dumps(SCRIPTS.get(script.split(".", 1)[1], {})) else 0})
    c["triggers_update"].append("sensor.lamplight_scenes")
    c["hold_action"] = {"action": "navigate", "navigation_path": f"/__DASH__/scene-{key}"}   # shortcut to its lights, same as holding a room
    if sub and not h:
        c["styles"] = {"card": [{"--ll-scene-h": "124px"}]}
    if h:   # compact tile
        c["styles"] = {"card": [{"--ll-scene-h": h}, {"padding": "14px 16px"}],
                       "img_cell": [{"width": "32px"}, {"height": "32px"}, {"border-radius": "11px"}, {"position": "relative"}, {"overflow": "visible"}, {"--ll-busy": J(REC_JS + "return busy ? '1' : '0';")}], "icon": [{"width": "18px"}]}
    return c


def scene_round(key):
    c = scene(key)
    c["template"] = "ll_scene_round"
    c.pop("styles", None)
    return c


def room_tile(key, dash, h=None):
    name, icon, ids, hue = ROOMS[key]
    c = bc("ll_room", name=name, icon=icon, variables={"ids": json.dumps(ids), "hue": T[hue]}, triggers_update=ids,
           tap_action=room_tap(key), hold_action={"action": "navigate", "navigation_path": f"/{dash}/room-{key}"})
    if h:
        c["styles"] = {"card": [{"--ll-room-h": h}]}
    return c


STRIP = {"alex": "Alex Bedroom", "master": "Master's Balcony", "kitchen": "Kitchen", "dining": "Dining", "living": "TV Room", "christmas": "Christmas", "fireplace": "Christmas Tree", "emma": "Emma"}


# Smart bulbs: hold the tile (or a Dim button) = brightness, warm to cool, color (www/lamplight/ll-bulb.js).
# Key = the tile's entity. power = the wall switch that feeds the bulb: on / off goes to that switch only.
BULBS = {
    "light.alex_bedroom_big_lamp": {"light": "light.alex_bedroom_big_lamp", "name": "Big Lamp"},
    "light.alex_bedroom_small_lamp": {"light": "light.alex_bedroom_small_lamp", "name": "Small Lamp"},
    EMMA_LAMP: {"light": EMMA_LAMP, "name": "Big Lamp"},
    "switch.1f_dining_switch_2_left": {"light": "light.dining_big_light", "name": "Dining Big Light", "power": "switch.1f_dining_switch_2_left", "modes": ["color_temp", "hs"]},
}


def bulb_hold(ids, title):
    return {"action": "javascript", "javascript": f"[[[ window.llBulb && window.llBulb.open(this, {json.dumps([dict(BULBS[i], stops=[SCENES[k][3] for k in SCENES if i in scene_touched(k)]) for i in ids])}, {json.dumps(title)}); ]]]"}


def light(eid, strip=""):
    c = bc("ll_light", entity=eid)
    if strip:
        c["variables"] = {"strip": strip}
    if eid in BULBS:
        c["hold_action"] = bulb_hold([eid], "Emma's room" if eid == EMMA_LAMP else "Dining" if "power" in BULBS[eid] else "Alex's room")
    return c


def tile(cap, icon, hue, value_js, sub_js, triggers, tap=None, entity=None):
    c = bc("ll_tile", icon=icon, name=J(value_js), label=J(sub_js), variables={"hue": T[hue], "cap": cap},
           triggers_update=triggers, tap_action=tap or {"action": "none"})
    if entity:
        c["entity"] = entity
    return c


def opt(name, icon, entity, val, tap, hue="teal", attr=""):
    return bc("ll_opt", name=name, icon=icon, entity=entity, variables={"val": val, "attr": attr, "hue": T[hue]}, tap_action=tap)


def btn(name, icon, tap, hue="green", primary=False, **kw):
    return bc("ll_btn", name=name, icon=icon, tap_action=tap, variables={"hue": T[hue], "primary": primary}, **kw)


def grid(cards, cols):
    return {"type": "grid", "columns": cols, "square": False, "cards": cards}


def stack(cards):
    return {"type": "vertical-stack", "cards": cards}


def person(key):
    eid, short, col, _ = PEOPLE[key]
    since = f"input_datetime.{key}_home_since"   # restart-proof arrival / leave time (automation lamplight_home_since)
    return bc("ll_person", entity=eid, variables={"color": col, "short": short, "since": since}, triggers_update=[eid, since])


def act(svc, entity=None, data=None):
    a = {"action": "perform-action", "perform_action": svc}
    if entity:
        a["target"] = {"entity_id": entity}
    if data:
        a["data"] = data
    return a


def back_to(path):
    """X on a page: back to the page you came from (ll-back.js); path = where to go when there is none."""
    return {"action": "javascript", "javascript": f"[[[ window.llBack ? window.llBack('{path}') : history.back(); ]]]"}


def nav_to(path):
    return {"action": "navigate", "navigation_path": path}


# ---------------------------------------------------------------- header
PILL = ("const pill = (icon, hue, text, sub) => `<span style='display:inline-flex;align-items:center;gap:8px;height:44px;padding:0 14px 0 6px;"
        "border-radius:999px;background:var(--ll-raised);border:1px solid var(--ll-line);white-space:nowrap;flex:none'>"
        "<span style='width:32px;height:32px;border-radius:999px;background:${hue}33;display:flex;align-items:center;justify-content:center'>"
        "<ha-icon icon='${icon}' style='width:18px;color:${hue}'></ha-icon></span><span style='display:flex;flex-direction:column;line-height:15px'>"
        "<b style='font-size:13px;font-weight:800;color:{{ink}}'>${text}</b>${sub ? `<span style='font-size:12px;font-weight:600;color:{{muted}}'>${sub}</span>` : ''}</span></span>`;"
        " const st = (i) => states[i] ? states[i].state : 'unknown';"
        " const kw = (w) => { w = Number(w); return Math.abs(w) >= 1000 ? (w / 1000).toFixed(1) + ' kW' : Math.round(w) + ' W'; };")
PILLS = (PILL + WX +
         " const out = [];"
         " if (wx) out.push(pill('mdi:' + (WI[cond] || 'weather-partly-cloudy'), WC(cond) === '{{muted}}' ? '{{sky}}' : WC(cond), `${temp}°`, wname(cond)));"
         " const lk = st('{{LOCK}}'); out.push(lk === 'locked' ? pill('mdi:lock', '{{ok}}', 'Gate locked', '') : pill('mdi:lock-open-alert', '{{alert}}', 'Gate ' + lk.replace(/_/g, ' '), 'Tap to check'));"
         " const n = Number(st('{{LIGHTS_ON}}')) || 0; out.push(pill(n ? 'mdi:lightbulb-on' : 'mdi:lightbulb-outline', n ? '{{lamp}}' : '{{muted}}', n ? `${n} light${n > 1 ? 's' : ''} on` : 'Lights off', 'Inside'));"
         " out.push(pill('mdi:flash', '{{orange}}', kw(st('{{LOAD}}')) + ' now', `Battery ${Math.round(Number(st('{{SOC}}')))}%`));"
         " const vs = st('{{VAC}}'); if (vs !== 'docked') out.push(pill('mdi:robot-vacuum', vs === 'error' ? '{{alert}}' : '{{violet}}', vs === 'cleaning' ? 'Cleaning' : vs === 'returning' ? 'Heading home' : vs === 'error' ? 'Vacuum stuck' : vs, ''));")
AVATARS = ("const av = " + json.dumps([[p[0], p[1], p[2]] for p in PEOPLE.values()]) +
           ".filter(p => states[p[0]] && states[p[0]].state === 'home').map((p, i) => `<span title='${p[1]}' style='width:40px;height:40px;border-radius:999px;"
           "background:linear-gradient(135deg, ${p[2]}, ${p[2]}99);color:#16123a;font-weight:800;font-size:16px;display:inline-flex;align-items:center;justify-content:center;"
           "border:2px solid #fff;margin-left:${i ? -10 : 0}px;position:relative'>${p[1].charAt(0)}<span style='position:absolute;right:-2px;bottom:-2px;width:12px;height:12px;"
           "border-radius:999px;background:#34d399;border:2px solid var(--ll-solid)'></span></span>`).join('');")
CLOCK = ("const d = new Date(); const hh = d.getHours(); const greet = hh < 5 ? 'Good night' : hh < 12 ? 'Good morning' : hh < 18 ? 'Good afternoon' : 'Good evening';"
         " const parts = d.toLocaleTimeString('en-US', {hour: '2-digit', minute: '2-digit'}).split(' ');"
         " const date = d.toLocaleDateString('en-US', {weekday: 'long', month: 'long', day: 'numeric'});")
def alert_defs():
    """[entity, test, text] for every alert; used by the avatar alert popup (ALERT_TAP)."""
    return ([[E["LOCK"], "unlocked", "Front gate is unlocked"], [E["VAC"], "error", "Vacuum needs help"], [E["SOC"], "<20", "House battery is low"],
             ["sensor.front_door_lock", "Open", "Front door is open"], ["sensor.front_door_lock", "Unlocked", "Front door is unlocked"],
             ["sensor.front_door_lock", "Closed", "Front door is unlocked"]]
            + [[eid, "unavailable", f"{name} camera is offline"] for eid, name, _ in CAMERAS])


ALERT_TAP = ('const AL = __DEFS__.filter(a => { const s = states[a[0]]; return !!s && (a[1] === \'<20\' ? Number(s.state) < 20 : s.state === a[1]); }).map(a => a[2]); const row = (ic, c, t) => `<div style=\'display:flex;align-items:center;gap:10px;padding:6px 0;font-size:14px;font-weight:800;color:{{ink}};white-space:nowrap\'><ha-icon icon=\'${ic}\' style=\'width:20px;color:${c}\'></ha-icon>${t}</div>`; const items = AL.length ? AL.map(t => row(\'mdi:alert-circle\', \'{{alert}}\', t)).join(\'\') : row(\'mdi:check-circle\', \'{{ok}}\', \'All good. Nothing needs you.\'); const bell = `<span style=\'position:relative;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;pointer-events:auto;min-width:40px;min-height:40px;margin:8px 8px 0 0\' onpointerup="event.stopPropagation(); const r = this.getBoundingClientRect(); let d = document.getElementById(\'llat\'); if (!d) { d = document.createElement(\'div\'); d.id = \'llat\'; document.body.append(d); } d.innerHTML = this.querySelector(\'.llt\').innerHTML; const cs = getComputedStyle(this); d.style.cssText = [\'ink\', \'solid\', \'line\'].map(k => \'--ll-\' + k + \':\' + cs.getPropertyValue(\'--ll-\' + k) + \';\').join(\'\') + \'position:fixed;z-index:9999;top:\' + (r.bottom + 10) + \'px;right:\' + Math.max(8, innerWidth - r.right - 4) + \'px;padding:10px 16px;border-radius:16px;background:var(--ll-solid);border:1px solid var(--ll-line);box-shadow:0 12px 32px rgba(5,8,30,.35);font-family:Manrope,system-ui,sans-serif;opacity:0;transform:translateY(-6px);transition:opacity .3s,transform .3s;pointer-events:none\'; requestAnimationFrame(() => requestAnimationFrame(() => { d.style.opacity = 1; d.style.transform = \'none\'; })); clearTimeout(window.__llAT); window.__llAT = 0; const hide = () => { d.style.opacity = 0; d.style.transform = \'translateY(-6px)\'; document.removeEventListener(\'pointerdown\', window.__llATo, true); }; document.removeEventListener(\'pointerdown\', window.__llATo, true); window.__llATo = hide; setTimeout(() => document.addEventListener(\'pointerdown\', hide, true), 0); window.__llAT = setTimeout(hide, 5000);">${av || `<ha-icon icon=\'mdi:bell-outline\' style=\'width:24px;color:{{muted}}\'></ha-icon>`}`   + (AL.length ? `<span style=\'position:absolute;top:-6px;right:-6px;min-width:20px;height:20px;padding:0 4px;box-sizing:border-box;border-radius:999px;background:{{alert}};color:#fff;font-size:12px;font-weight:800;display:flex;align-items:center;justify-content:center;border:2px solid var(--ll-solid)\'>${AL.length}</span>` : \'\')   + `<div class=\'llt\' style=\'display:none\'>${items}</div></span>`;').replace("__DEFS__", json.dumps(alert_defs()))
HDR_TRIGGERS = [p[0] for p in PEOPLE.values()] + [E[k] for k in ("CLOCK", "LIGHTS_ON", "LOCK", "WEATHER", "SOC", "LOAD", "VAC")] + ["sun.sun", "sensor.front_door_lock"] + [c[0] for c in CAMERAS]


def header(who=None, title=None, phone=False, pills=True):
    hello = (f"greet + ', {who}'" if who else (f"'{title}'" if title else "greet"))
    big = ("`<span style='display:inline-block;font-size:${P ? (T ? '18px' : 'clamp(30px, calc(20.4vw - 40.5px), 44px)') : '54px'};font-weight:800;letter-spacing:-2px;line-height:1;background:linear-gradient(90deg,var(--ll-clock-a, #ffffff) 30%,var(--ll-clock-b, #7dd3fc));"
           "-webkit-background-clip:text;background-clip:text;color:transparent'>${parts[0]}</span><span style='font-size:${P ? (T ? '13px' : 'clamp(13px, calc(9.3vw - 20.4px), 18px)') : '22px'};font-weight:800;color:var(--ll-clock-b, #7dd3fc);margin-left:${T ? 3 : 6}px'>${parts[1]}</span>`")
    body = (CLOCK + PILLS + AVATARS + " " + ALERT_TAP + f" const P = {'true' if phone else 'false'};"
            f" const hello = {hello}; const T = {'true' if (phone and title) else 'false'};"
            " const left = `<div style='min-width:0;${P ? \"flex:1 1 auto\" : \"flex-shrink:0\"}'><div style='font-size:${T ? " + ("22" if title and len(title) > 10 else "28") + " : P ? 15 : 18}px;font-weight:${T ? 800 : 700};color:${T ? '{{ink}}' : '{{muted}}'};white-space:normal;line-height:1.1'>${hello}</div>"
            "<div style='display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 14px;margin-top:2px'><span>" + "${" + big + "}" + "</span>"
            "<span style='font-size:${P ? 14 : 18}px;font-weight:700;color:{{muted}}'>${date}</span></div></div>`;"
            " const pills = `<div style='display:flex;gap:8px;align-items:center;${P ? \"flex-wrap:wrap;margin-top:14px\" : \"flex-wrap:wrap;justify-content:flex-end;align-content:flex-start;row-gap:60px;height:58px;padding-top:3px;box-sizing:border-box;overflow:hidden;min-width:0;flex:1\"}'>${out.join('')}</div>`;"
            " return P ? `<div style='display:flex;justify-content:space-between;align-items:flex-start;gap:10px'>${left}<div style='display:flex;flex:none;padding-top:4px'>${bell}</div></div>`"
            " : `<div style='display:flex;justify-content:space-between;align-items:center;gap:20px'>${left}<div style='display:flex;align-items:center;gap:12px;flex-wrap:nowrap;justify-content:flex-end;min-width:0;flex:1'>" + ("${pills}" if pills else "") + "<div style='display:flex'>${bell}</div></div></div>`;")
    c = html(body, HDR_TRIGGERS, pad="18px 4px 16px" if phone else "8px 4px 2px",
                extra=[{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"overflow": "visible"}])
    if phone:   # header bar is hidden on phones: long-press the greeting/clock for HA Settings (admins) or Profile
        c["hold_action"] = {"action": "fire-dom-event", "ll_settings": 1}   # handled in ll-scroll-guard.js: opens the app's own settings
    return c


# ---------------------------------------------------------------- weather
def wx_hero(dash, h=190):
    body = (WX + SCENE_SVG +
            " const next = isDay ? `Sunset ${tf(sset)}` : `Sunrise ${tf(rise)}`;"
            f" return `<div style='position:relative;height:{h}px;overflow:hidden'>${{svg}}"
            "<div style='position:absolute;left:18px;top:16px;color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.35)'><div style='font-size:17px;font-weight:800'>Home</div>"
            "<div style='font-size:13px;font-weight:700;opacity:.9;display:flex;align-items:center;gap:5px'><ha-icon icon='mdi:weather-sunset-${isDay ? \"down\" : \"up\"}' style='width:16px'></ha-icon>${next}</div></div>"
            "<div style='position:absolute;right:18px;top:12px;text-align:right;color:#fff;text-shadow:0 2px 12px rgba(0,0,0,.35)'>"
            "<div style='font-size:52px;font-weight:800;letter-spacing:-2px;line-height:1'>${temp ?? '--'}°</div><div style='font-size:15px;font-weight:800'>${wname(cond)}</div></div></div>`;")
    return html(body, ["sun.sun", E["WEATHER"], E["LIGHTS_ON"], E["CLOCK"]], tap=nav_to(f"/{dash}/weather"),
                pad="0", extra=[{"overflow": "hidden"}, {"border": "none"}])


def wx_now():
    body = (WX +
            " const a = wx ? wx.attributes : {}; const rainSoon = hourly.slice(0, 12).reduce((s, h) => s + (h.precipitation || 0), 0);"
            " const uv = daily[0] ? daily[0].uv_index : a.uv_index; const t = temp ?? 28;"
            " const tip = rainSoon >= 0.5 ? ['mdi:umbrella', 'Rain on the way. Bring an umbrella.'] : t >= 32 ? ['mdi:cup-water', 'Hot one. Light clothes and lots of water.']"
            " : uv >= 8 && isDay ? ['mdi:sunglasses', 'Strong sun today. Sunscreen and a cap.'] : t <= 22 ? ['mdi:coat-rack', 'A bit cool. Bring a light jacket.'] : ['mdi:tshirt-crew', 'Comfortable. T-shirt weather.'];"
            " const row = (i, k, val) => `<div style='display:flex;align-items:center;justify-content:flex-start;gap:10px;font-size:14px;font-weight:700;color:{{muted}}'><ha-icon icon='${i}' style='flex:none;width:18px;color:{{sky}}'></ha-icon><span style='flex:1;text-align:left'>${k}</span><b style='color:{{ink}}'>${val}</b></div>`;"
            " return `"
            "<div style='font-size:19px;font-weight:800;margin-bottom:10px'>Right now</div><div style='display:grid;gap:8px;margin-bottom:16px;padding-bottom:14px;border-bottom:1px solid {{line}}'>${row('mdi:thermometer', 'Today', daily[0] ? Math.round(daily[0].templow) + '° – ' + Math.round(daily[0].temperature) + '°' : '--')}"
            "${row('mdi:water-percent', 'Humidity', (a.humidity ?? '--') + '%')}${row('mdi:weather-windy', 'Wind', Math.round(a.wind_speed || 0) + ' km/h')}"
            "${row('mdi:white-balance-sunny', 'UV today', uv != null ? Math.round(uv) + (uv >= 8 ? ' · very high' : uv >= 6 ? ' · high' : '') : '--')}"
            "${row('mdi:weather-pouring', 'Rain next 12 h', rainSoon.toFixed(1) + ' mm')}</div>"
            "<div style='display:flex;gap:10px;align-items:flex-start'><ha-icon icon='${tip[0]}' style='width:22px;color:{{orange}}'></ha-icon>"
            "<div><div style='font-size:14px;font-weight:800;color:{{orange}}'>What to wear</div><div style='font-size:14px;font-weight:600'>${tip[1]}</div></div></div>`;")
    return html(body, [E["WEATHER"], E["FC"], "sun.sun"])


def wx_hourly():
    body = (WX +
            " const hs = hourly.slice(0, 12); if (!hs.length) return `<div style='color:{{muted}}'>Forecast loading…</div>`;"
            " const W = 64;"
                    " const cols = hs.map((h, i) => `<div style='width:${W}px;flex:none;text-align:center'><div style='font-size:12px;font-weight:700;color:{{muted}}'>${i ? hf(new Date(h.datetime)) : 'Now'}</div>"
            "<div style='margin:6px 0 2px'>${wico(h.condition, 26)}</div><div style='font-size:15px;font-weight:800'>${Math.round(h.temperature)}°</div>"
            "<div style='font-size:12px;font-weight:700;color:{{sky}};height:16px'>${h.precipitation > 0 ? h.precipitation.toFixed(1) + ' mm' : ''}</div></div>`).join('');"
            " return `<div style='font-size:12px;font-weight:700;color:{{muted}}'>Next 12 hours</div><div style='font-size:19px;font-weight:800;margin-bottom:10px'>Hourly forecast</div>"
            "<div style='overflow-x:auto;scrollbar-width:thin;padding-bottom:6px'><div style='width:${hs.length * W}px'><div style='display:flex'>${cols}</div>"
            "</div></div>`;")
    return html(body, [E["FC"]])


def wx_daily():
    body = (WX +
            " const ds = daily.slice(0, 6); if (!ds.length) return `<div style='color:{{muted}}'>Forecast loading…</div>`;"
            " const lo = Math.min(...ds.map(d => d.templow ?? d.temperature)), hi = Math.max(...ds.map(d => d.temperature)); const span = Math.max(1, hi - lo);"
            " const rows = ds.map((d, i) => { const l = d.templow ?? d.temperature, h = d.temperature; const name = i ? new Date(d.datetime).toLocaleDateString('en-US', {weekday: 'long'}) : 'Today';"
            "  return `<div style='display:grid;grid-template-columns:96px 30px 38px 1fr 38px;align-items:center;gap:8px;height:40px'><b style='font-size:15px'>${name}</b>${wico(d.condition, 22)}"
            "<span style='font-size:14px;font-weight:700;color:{{muted}};text-align:right'>${Math.round(l)}°</span><div style='height:8px;border-radius:99px;background:var(--ll-raised);position:relative'>"
            "<div style='position:absolute;left:${(l - lo) / span * 100}%;width:${Math.max(6, (h - l) / span * 100)}%;top:0;bottom:0;border-radius:99px;background:linear-gradient(90deg,{{sky}},{{amber}})'></div></div>"
            "<b style='font-size:15px'>${Math.round(h)}°</b></div>`; }).join('');"
            " return `<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:4px'><span style='font-size:19px;font-weight:800'>Next days</span>"
            "<span style='font-size:12px;font-weight:700;color:{{muted}}'>low / high</span></div>${rows}`;")
    return html(body, [E["FC"]])


def wx_sun():
    body = (WX +
            " const r0 = isDay ? new Date(rise - 86400000) : rise; const s0 = sset; const f = isDay ? Math.max(0, Math.min(1, (Date.now() - r0) / (s0 - r0))) : null;"
            " const left = isDay ? s0 - Date.now() : rise - Date.now(); const lh = Math.floor(left / 3600000), lm = Math.floor(left / 60000) % 60;"
            " const dl = `${Math.floor(dayLen / 3600000)} h ${String(Math.floor(dayLen / 60000) % 60).padStart(2, '0')} min`;"
            " const px = f == null ? 0 : 20 + f * 280, py = f == null ? 0 : 120 - Math.sin(f * Math.PI) * 100;"
            " return `<div style='display:flex;justify-content:space-between'><div><div style='font-size:13px;font-weight:700;color:{{muted}}'>${isDay ? 'Until sunset' : 'Until sunrise'}</div>"
            "<div style='font-size:34px;font-weight:800;color:{{orange}};letter-spacing:-1px'>${lh} h ${String(lm).padStart(2, '0')} min</div></div>"
            "<ha-icon icon='mdi:white-balance-sunny' style='width:34px;color:{{orange}}'></ha-icon></div>"
            "<svg viewBox='0 0 320 136' style='width:100%;display:block;margin-top:6px'><defs><linearGradient id='sa' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='{{orange}}' stop-opacity='.35'/><stop offset='1' stop-color='{{orange}}' stop-opacity='0'/></linearGradient></defs>"
            "<path d='M20 120 Q 160 -80 300 120' fill='url(#sa)' stroke='{{orange}}' stroke-width='2' stroke-dasharray='5 6'/>"
            "<line x1='8' y1='120' x2='312' y2='120' style='stroke:{{line}}' stroke-width='2'/>"
            "${f == null ? '' : `<circle cx='${px}' cy='${py}' r='14' fill='{{orange}}' opacity='.3'/><circle cx='${px}' cy='${py}' r='8' fill='#fde68a'/>`}</svg>"
            "<div style='display:flex;justify-content:space-between;font-size:14px;font-weight:800'><span style='display:flex;align-items:center;gap:4px'><ha-icon icon='mdi:weather-sunset-up' style='width:16px;color:{{orange}}'></ha-icon>${tf(isDay ? r0 : rise)}</span><span style='color:{{muted}}'>Day ${dl}</span><span style='display:flex;align-items:center;gap:4px'>${tf(s0)}<ha-icon icon='mdi:weather-sunset-down' style='width:16px;color:{{orange}}'></ha-icon></span></div>`;")
    return html(body, ["sun.sun", E["CLOCK"]])


def wx_moon():
    body = ("const P = 29.530588853; const age = (((Date.now() - Date.UTC(2000, 0, 6, 18, 14)) / 86400000) % P + P) % P;"
            " const names = ['New moon','Waxing crescent','First quarter','Waxing gibbous','Full moon','Waning gibbous','Last quarter','Waning crescent'];"
            " const idx = Math.round(age / P * 8) % 8; const ill = (1 - Math.cos(2 * Math.PI * age / P)) / 2;"
            " const disc = (r, a) => { const il = (1 - Math.cos(2 * Math.PI * a / P)) / 2; const wax = a < P / 2; const gib = il > .5; const rx = r * Math.abs(Math.cos(2 * Math.PI * a / P));"
            "  const o = wax ? 1 : 0; const t = wax ? (gib ? 1 : 0) : (gib ? 0 : 1);"
            "  return `<svg width='${r * 2}' height='${r * 2}' viewBox='0 0 ${r * 2} ${r * 2}'><circle cx='${r}' cy='${r}' r='${r - .5}' fill='#2a2f5a' stroke='var(--ll-line)'/>"
            "<path d='M${r} 0 A ${r} ${r} 0 0 ${o} ${r} ${r * 2} A ${rx} ${r} 0 0 ${t} ${r} 0Z' fill='#f1f3ff'/></svg>`; };"
            " const main = [[0, 'New moon'], [P / 4, 'First quarter'], [P / 2, 'Full moon'], [3 * P / 4, 'Last quarter'], [P, 'New moon']].find(m => m[0] > age + .5);"
            " const days = Math.round(main[0] - age);"
            " const cyc = names.map((n, i) => `<div style='display:flex;flex-direction:column;align-items:center;gap:6px'>${disc(15, i * P / 8 + .01)}"
            "<span style='width:16px;height:4px;border-radius:9px;background:${i === idx ? '{{sky}}' : 'transparent'}'></span></div>`).join('');"
            " return `<div style='display:flex;justify-content:space-between;align-items:center'><div><div style='font-size:13px;font-weight:700;color:{{muted}}'>Moon tonight</div>"
            "<div style='font-size:24px;font-weight:800'>${names[idx]}</div><div style='font-size:14px;font-weight:600;color:{{muted}}'>${Math.round(ill * 100)}% of the disc is lit</div></div>"
            "<div style='width:92px;height:92px;margin:10px 10px 10px 0;border-radius:999px;box-shadow:0 0 18px rgba(199,210,254,.3);flex:none'>${disc(46, age)}</div></div>"
            "<div style='display:flex;justify-content:space-between;margin:16px 0 10px'>${cyc}</div>"
            "<div style='display:flex;justify-content:space-between;font-size:14px;font-weight:700;padding-top:10px;border-top:1px solid {{line}}'>"
            "<span style='color:{{muted}}'>Next: <b style='color:{{ink}}'>${main[1]}</b></span><span style='color:{{muted}}'>in <b style='color:{{ink}}'>${days} day${days === 1 ? '' : 's'}</b></span></div>`;")
    return html(body, [E["CLOCK"]])


def weather_cards(dash, cols):
    hero = wx_hero(dash, 230)
    hero["tap_action"] = {"action": "none"}
    if cols == 1:
        return [hero, wx_now(), wx_hourly(), wx_daily(), wx_sun(), wx_moon()]
    return [grid([stack([hero, wx_now()]), stack([wx_hourly(), wx_daily()]), stack([wx_sun(), wx_moon()])], 3)]


# ---------------------------------------------------------------- vacuum panel
VAC_STATUS_JS = (
    "const st = (i) => states[i] ? states[i].state : 'unknown'; const vs = st('{{VAC}}'); const b = Math.round(Number(st('{{VBAT}}')) || 0);"
    " const S = {docked: ['Docked', '{{green}}', 'Ready to clean'], cleaning: ['Cleaning', '{{sky}}', ''], returning: ['Heading home', '{{violet}}', 'Going back to the dock'],"
    "  paused: ['Paused', '{{amber}}', 'Tap Start to carry on'], idle: ['Idle', '{{muted}}', 'Waiting'], error: ['Needs help', '{{alert}}', '']};"
    " let s = S[vs] || [vs, '{{muted}}', '']; const RN = " + json.dumps(VAC_ROBOT_ROOMS) + "; const room = (RN[st('{{VMAP}}')] || {})[st('{{VROOM}}')] || ''; const prog = Number(st('{{VPROG}}')) || 0;"
    " let sub = s[2]; if (vs === 'cleaning') sub = (room && !['unknown','unavailable'].includes(room) ? room + ' · ' : '') + prog + '% done';"
    " const BRK = {washing_the_mop: 'Washing the mop', attaching_the_mop: 'Putting the mop pads on', detaching_the_mop: 'Taking the mop pads off', going_to_wash_the_mop: 'Going to wash the mop', emptying_the_bin: 'Emptying the bin', charging: 'Charging'}; if (['docked', 'returning'].includes(vs) && st('{{VCLEAN}}') === 'on' && BRK[st('{{VSTAT}}')]) { s = ['Cleaning', '{{sky}}', '']; sub = BRK[st('{{VSTAT}}')] + ', then back to cleaning'; } if (vs === 'error') sub = st('{{VERR}}').replace(/_/g, ' '); const job = st('{{VJOB}}'); const jobOn = job && !['unknown', 'unavailable'].includes(job);"
    " const end = new Date(st('{{VEND}}')); const ago = isNaN(end) ? '' : (() => { const h = Math.round((Date.now() - end) / 3600000); return h < 1 ? 'just now' : h < 48 ? h + ' h ago' : Math.round(h / 24) + ' days ago'; })();"
    " const MODES = {vacuum: 'Vacuum', vac_and_mop: 'Vac + mop', mop: 'Mop'};"
    " const parts = [['{{VFILTER}}', 'Filter'], ['{{VMAIN}}', 'Main brush'], ['{{VSIDE}}', 'Side brush'], ['{{VSENS}}', 'Sensors']].map(p => [Number(st(p[0])), p[1]]).filter(p => !isNaN(p[0])).sort((a, c) => a[0] - c[0]);"
    " const care = parts[0]; const careTxt = care ? (care[0] < 1 ? `Clean the ${care[1].toLowerCase()} now` : `${care[1]} in ${care[0] < 48 ? Math.round(care[0]) + ' h' : Math.round(care[0] / 24) + ' days'}`) : '';"
    " return `<div style='display:flex;justify-content:space-between;gap:12px'><div><div style='font-size:13px;font-weight:700;color:{{muted}}'>Robot vacuum · ${st('{{VMAP}}')}</div>"
    "<div style='font-size:32px;font-weight:800;color:${s[1]};letter-spacing:-.5px'>${s[0]}</div><div style='font-size:14px;font-weight:700;color:{{muted}}'>${sub}</div></div>"
    "<div style='width:76px;height:76px;border-radius:26px;background:linear-gradient(135deg, ${s[1]}, ${s[1]}88);display:flex;align-items:center;justify-content:center;box-shadow:0 10px 26px ${s[1]}55;flex:none'>"
    "<ha-icon icon='mdi:robot-vacuum' style='--mdc-icon-size:42px;width:42px;color:#16123a'></ha-icon></div></div>${jobOn ? `<div style='display:flex;align-items:center;gap:8px;margin-top:12px;padding:8px 14px;border-radius:16px;background:{{amber}}26;color:{{amber}};font-size:14px;font-weight:800;text-align:left'><ha-icon icon='mdi:progress-clock' style='width:18px;flex:none'></ha-icon><span>${job}</span></div>` : ''}"
    "<div style='display:flex;align-items:center;gap:8px;margin-top:16px;font-size:14px;font-weight:700'><ha-icon icon='mdi:battery${b >= 95 ? '' : '-' + Math.max(10, Math.round(b / 10) * 10)}' style='width:20px;color:{{green}}'></ha-icon><span style='flex:1;text-align:left'>Battery</span><b style='color:{{green}}'>${b}%</b></div>"
    "<div style='height:8px;border-radius:99px;background:var(--ll-raised);margin-top:8px'><div style='height:100%;width:${b}%;border-radius:99px;background:linear-gradient(90deg,{{teal}},{{green}})'></div></div>"
    "<div style='display:flex;gap:4px 10px;flex-wrap:wrap;justify-content:space-between;margin-top:12px;font-size:clamp(11px, 3.3vw, 12.5px);font-weight:700;color:{{muted}};white-space:nowrap'>"
    "<span><ha-icon icon='mdi:tune-variant' style='width:16px;color:{{violet}}'></ha-icon> ${MODES[st('{{VMODE}}')] || st('{{VMODE}}')}</span>"
    "${ago ? `<span><ha-icon icon='mdi:history' style='width:16px;color:{{sky}}'></ha-icon> ${ago}</span>` : ''}"
    "${careTxt ? `<span><ha-icon icon='mdi:wrench-outline' style='width:16px;color:{{amber}}'></ha-icon> ${careTxt}</span>` : ''}</div>`;"
)


WX_RAIN, WX_STORM, WX_CLOUDY = ["rainy", "snowy-rainy", "snowy"], ["pouring", "lightning", "lightning-rainy", "hail"], ["cloudy", "fog"]
BIRTHDAYS = {}  # "MM-DD": "Name" -> balloons + banner on the house picture that day
HOUSE_IMG, HOUSE_V = "/local/lamplight/house/", "47"
TV_ROOM = ["switch.2f_living_switch_1_left",
           "switch.2f_living_switch_2_left", "switch.2f_living_switch_2_center", "switch.2f_living_switch_2_right"]


SPECIAL_JS = r"""
const q = new URLSearchParams(location.search).get('llday');
const n = new Date(), y = n.getFullYear(), m = n.getMonth() + 1, d = n.getDate();
const ez = (Y => { const a = Y % 19, b = Math.floor(Y / 100), c = Y % 100, dd = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25),
  g = Math.floor((b - f + 1) / 3), h = (19 * a + b - dd - g + 15) % 30, i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7,
  mm = Math.floor((a + 11 * h + 22 * l) / 451), M = Math.floor((h + l - 7 * mm + 114) / 31), D = ((h + l - 7 * mm + 114) % 31) + 1;
  return new Date(Y, M - 1, D); })(y);
const ed = Math.round((new Date(y, m - 1, d) - ez) / 864e5);
const CNY = { 2027: '02-06', 2028: '01-26', 2029: '02-13', 2030: '02-03', 2031: '01-23', 2032: '02-11', 2033: '01-31', 2034: '02-19', 2035: '02-08' };
const BD = Object.assign({}, __BD__); Object.values(states).filter(e => /^input_datetime\.[a-z_]+_birthday$/.test(e.entity_id) && e.state && !e.state.startsWith('1970')).forEach(e => { BD[e.state.slice(5, 10)] = (e.attributes.friendly_name || '').replace(/ birthday$/i, ''); }); const key = String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
const k = q || (CNY[y] && key == CNY[y] ? 'cny' : m == 5 && d == 1 + (7 - new Date(y, 4, 1).getDay()) % 7 + 7 ? 'mom' : m == 6 && d == 1 + (7 - new Date(y, 5, 1).getDay()) % 7 + 14 ? 'dad' : m == 12 && d >= 24 && d <= 25 ? 'xmas' : (m == 12 && d == 31 && n.getHours() >= 18) || (m == 1 && d == 1 && n.getHours() < 6) ? 'newyear' : m == 1 && d == 26 ? 'aus'
  : ed >= -2 && ed <= 1 ? 'easter' : m == 10 && d == 31 ? 'halloween' : BD[key] ? 'bday' : '');
const xon = __XMAS__.some(id => (states[id] || {}).state === 'on');
const show = (() => { const rl = (a, b) => { const r = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return r - Math.floor(r); }, tt = Date.now() / 1000, ix = Math.floor(tt / 1200), at = tt - ix * 1200 - 30 - rl(ix, 4) * 1000;
  return rl(ix, 3) < .5 && at >= 0 && at < 120; })();   // the seasonal shows, same dice as ll-fx.js: 2 minutes, now and then
const snowy = q == 'snow' || ((m == 12 || (m == 1 && d <= 7)) && xon && show);
let sn = '';
if (snowy) {
  for (let i = 0; i < 46; i++) { const x = (i * 37 + 11) % 100, sz = .35 + (i * 7 % 9) / 11, du = 9 + (i * 13 % 9), dl = -((i * 2.3) % du);
    sn += `<i style="position:absolute;left:${x}%;top:-4%;width:${sz.toFixed(2)}cqw;height:${sz.toFixed(2)}cqw;border-radius:50%;background:#fff;box-shadow:0 0 .4cqw rgba(70,100,150,.45);opacity:${(.55 + (i % 5) / 10).toFixed(2)};animation:llsnow ${du}s linear ${dl.toFixed(1)}s infinite${i % 2 ? '' : ',llsway ' + (3 + i % 3) + 's ease-in-out infinite alternate'}"></i>`; }
}
// ---- life: Blender-rendered actors at true scale, walking the real ground on the house's own axes. Rare easter eggs:
// each one shows up once per long cycle, timed from the wall clock so a re-render never makes it jump. ?llday=life = every few seconds.
const LF = __LIFE__, TM = 3.815, prev = q == 'life', now = Date.now() / 1000;
const scr = (u, v, h = 0) => [(825.6 + u * 61.3 + v * 85.3) / 27.52, (1152 - u * 34.3 + v * 24.7 - h * 96) / 15.36];
const dirOf = (du, dv) => Math.abs(du) >= Math.abs(dv) ? (du > 0 ? 'px' : 'nx') : (dv > 0 ? 'ny' : 'py');
const rng = s => () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; };
const night = (states['sun.sun'] || {}).state === 'below_horizon';
const SUNT = (() => { const a = (states['sun.sun'] || {}).attributes || {}, p = new URLSearchParams(location.search).get('llsun'), set = +new Date(a.next_setting); let up = +new Date(a.next_rising); if (up > set) up -= 864e5;
  const t = p ? +p : (Date.now() - up) / (set - up); return t < .4 ? 'am' : t < .55 ? 'noon' : t < .78 ? 'pm' : 'eve'; })();   // which way the dogs' light and shadow fall
let kf = '', kn = 0;
const pc = (t, T) => (t / T * 100).toFixed(3) + '%';
// steps: ['at', u, v, h] / ['sat', x%, y%] start; ['w', u, v, h] walk; ['s', x%, y%] move in picture space (birds, roofs);
// ['p', secs, anim] stay; ['d', dir] turn.  o: sp (m/s, or picture-% per s for 's'), anim (moving row), cyc (secs per anim loop),
// T (cycle secs), seed, lag (secs behind a leader on the same path), sc (size), right/left (facing for 's' moves)
const actor = (nm, steps, o) => {
  const S = LF[nm]; if (!S) return '';
  const row = (an, dr) => { for (const t of night ? ['night', 'day'] : [SUNT, 'day', 'night']) { const r = S.rows[`${t}_${an}_${dr}`]; if (r !== undefined) return r; }
    const any = Object.keys(S.rows).find(k => k.split('_')[1] == an); return any ? S.rows[any] : 0; };
  let x = 0, y = 0, u = 0, v = 0, h = 0, dir = o.dir || 'ny', t = 0;
  const P = [], R = [];
  const put = () => P.push([t, x, y]), rw = an => R.push([t, row(an, dir)]);
  for (const s of steps) {
    if (s[0] == 'at') { [u, v, h] = [s[1], s[2], s[3] || 0]; [x, y] = scr(u, v, h); put(); }
    else if (s[0] == 'sat') { [x, y] = [s[1], s[2]]; put(); }
    else if (s[0] == 'd') dir = s[1];
    else if (s[0] == 'p') { rw(s[2] || 'idle'); t += s[1]; put(); }
    else if (s[0] == 'w') { const du = s[1] - u, dv = s[2] - v, dh = (s[3] || 0) - h, dist = Math.hypot(du, dv, dh * 2);
      if (Math.hypot(du, dv) > .05) dir = dirOf(du, dv);
      rw(o.anim); [u, v, h] = [s[1], s[2], s[3] || 0]; [x, y] = scr(u, v, h); t += dist / o.sp; put(); }
    else if (s[0] == 's') { const dx = s[1] - x, dy = s[2] - y, dist = Math.hypot(dx, dy * .558);
      dir = s[3] || (dx >= 0 ? o.right : o.left) || dir; rw(s[4] || o.anim); [x, y] = [s[1], s[2]]; t += dist / o.sp; put(); }
  }
  const L = t, T = prev ? L + 2 : o.T, id = 'lf' + (kn++);
  const f = S.mpp * TM * (o.sc || 1), w = S.w * f, hh = S.h * f;
  kf += `@keyframes ${id}p{${P.map(([tt, a, b]) => `${pc(tt, T)}{left:${a.toFixed(2)}%;top:${b.toFixed(2)}%}`).join('')}100%{left:${x.toFixed(2)}%;top:${y.toFixed(2)}%}}`
    + `@keyframes ${id}o{0%{opacity:0}${pc(.5, T)}{opacity:1}${pc(L - .5, T)}{opacity:1}${pc(L, T)}{opacity:0}100%{opacity:0}}`
    + `@keyframes ${id}r{${R.map(([tt, r]) => `${pc(tt, T)}{top:-${r * 100}%}`).join('')}}`;
  const D = -(((now + (o.seed || 0)) % T) - (o.lag || 0));
  return `<div style="position:absolute;width:${w.toFixed(3)}cqw;height:${hh.toFixed(3)}cqw;margin:-${(S.gy * f).toFixed(3)}cqw 0 0 -${(S.gx * f).toFixed(3)}cqw;opacity:0;`
    + `animation:${id}p ${T}s linear ${D.toFixed(2)}s infinite,${id}o ${T}s linear ${D.toFixed(2)}s infinite"><div style="position:absolute;inset:0;overflow:hidden">`
    + `<div style="position:absolute;left:0;top:0;width:${S.F * 100}%;height:${Object.keys(S.rows).length * 100}%;background:url(__LIMG__${nm}.webp?v=__LV__) 0 0/100% 100%;`
    + `animation:${id}r ${T}s step-end ${D.toFixed(2)}s infinite${S.F > 1 ? `,llf${S.F} ${o.cyc || .5}s steps(${S.F}) infinite` : ''}"></div></div></div>`;
};
// a still or looping sprite fixed at a picture point (flag, bulbs, bunting); r = row name
const still = (nm, r, x, yy, o = {}) => { const S = LF[nm]; if (!S) return ''; const f = S.mpp * TM * (o.sc || 1), n = Object.keys(S.rows).length;
  return `<div style="position:absolute;left:${x.toFixed(2)}%;top:${yy.toFixed(2)}%;width:${(S.w * f).toFixed(3)}cqw;height:${(S.h * f).toFixed(3)}cqw;margin:-${(S.gy * f).toFixed(3)}cqw 0 0 -${(S.gx * f).toFixed(3)}cqw;overflow:hidden;${o.css || ''}">`
    + `<div style="position:absolute;left:0;top:-${(S.rows[r] || 0) * 100}%;width:${S.F * 100}%;height:${n * 100}%;background:url(__LIMG__${nm}.webp?v=__LV__) 0 0/100% 100%;`
    + `${S.F > 1 ? `animation:llf${S.F} ${o.cyc || 1}s steps(${S.F}) infinite` : ''}"></div></div>`; };
const PORCH = .2;   // porch slab height, m
const DOOR = [['at', 5, .3, PORCH], ['d', 'nx'], ['p', 1.2]];
const HOME = [['w', 4.5, .3, PORCH], ['w', 5, .3, PORCH]];
const DOGWALKS = [
  // out the front door, down the porch step, along the pavers, a sniff on the lawn and back up
  [...DOOR, ['w', 2.6, .3, PORCH], ['w', 2.15, .3, 0], ['w', .3, .3], ['w', .3, 2.8], ['p', 2.4], ['w', -1.6, 2.8], ['w', -1.6, -.6],
   ['w', -3.6, -.6], ['p', 3], ['w', -3.6, 1.5], ['w', .3, 1.5], ['w', 2.15, 1.5, 0], ['w', 2.6, 1.5, PORCH], ['w', 4.5, 1.5, PORCH], ...HOME],
  // up the stepping stones to the garden, weaving stone to stone, and back down
  [...DOOR, ['w', 2.6, -.4, PORCH], ['w', 2.15, -.4, 0], ['w', 1.2, -.4], ['w', 1.2, -1.4], ['w', 2, -1.6], ['w', 2.1, -2.4], ['w', 2.9, -2.6],
   ['w', 3, -3.2], ['p', 3.2], ['w', 2.9, -2.6], ['w', 2.1, -2.4], ['w', 2, -1.6], ['w', 1.2, -1.4],
   ['w', -.8, -1.4], ['w', -.8, .8], ['w', 2.15, .8, 0], ['w', 2.6, .8, PORCH], ['w', 4.5, .8, PORCH], ...HOME],
];
let lf = '';
const sp = q == 'life' ? .3 : 1, wxs = (states['__WX__'] || {}).state || '';
const dry = q == 'life' || !/rain|pour|lightning|hail|snow/.test(wxs), day = q == 'life' || !night;
// Visits: chance decides, never there all day; most likely from 2 to 5 PM. The day is cut into slots and the slot's own
// number rolls the dice, so every screen shows the same visit. ?llday=life = everybody now.
const roll = (n, k) => { const r = Math.sin(n * 127.1 + k * 311.7) * 43758.5453; return r - Math.floor(r); };
const visit = (T, k, hi, lo) => { const ix = Math.floor(now / T), hr = n.getHours();   // -> [slot number, seconds into the slot it starts] or null
  return prev ? [Math.floor(now / 600), 0] : day && dry && roll(ix, k) < (hr >= 14 && hr < 17 ? hi : hr >= 6 && hr < 19 ? lo : 0) ? [ix, 40 + roll(ix, k + 1) * 100] : null; };
const vD = visit(600, 1, .7, .1), vH = visit(600, 5, .7, .12), vL = visit(1800, 9, .85, .2);
if (vD) {   // three small dogs, the smallest first: one walk of a minute or two
  const path = DOGWALKS[vD[0] % DOGWALKS.length];
  lf += [['dog_s', 0], ['dog_m', 1.3], ['dog_f', 2.7]].map(([nm, lag]) => actor(nm, path, { sp: .75, anim: 'walk', cyc: .42, T: 600, seed: -vD[1], lag })).join('');
}
if (vL) {   // the big dog: out of the door, lies down on the porch, moves to the tiles on the other side and back, then in again (~20 min)
  const z = s => prev ? 5 : Math.round(s * (.8 + .4 * roll(vL[0], 20 + s)));
  lf += actor('dog_l', [...DOOR, ['w', 2.95, .3, PORCH], ['w', 2.95, 3.55, PORCH], ['p', z(420), 'lie'], ['w', 2.95, 4.9, PORCH], ['w', 2.95, 5.2, 0], ['w', 2.95, 5.53, 0], ['d', 'nx'], ['p', z(360), 'lie'],
    ['w', 2.95, 5.2, 0], ['w', 2.95, 4.9, PORCH], ['w', 2.95, 3.55, PORCH], ['p', z(300), 'lie'], ['w', 2.95, .3, PORCH], ...HOME], { sp: .7, anim: 'walk', cyc: .8, T: 1800, seed: -vL[1] });
}
if (vH) {   // the brown hens wander in and peck at the lawn for two or three minutes
  const ix = vH[0];
  lf += [0, 1, 2, 3].map(i => { const r = rng(ix * 7 + i * 131 + 1); let u = -7.5 + r() * 2, v = -1.8 + r() * 3.6;
    const st = [['at', u, v]];
    for (let k = 0; k < 18; k++) { if (r() < .5) u = Math.min(-2.2, Math.max(-7.8, u + (r() - .5) * 2.4)); else v = Math.min(2.6, Math.max(-2.4, v + (r() - .5) * 2.4));
      st.push(['w', +u.toFixed(2), +v.toFixed(2)], ['p', 1.5 + r() * 3, 'peck']); }
    return actor('hen', st, { sp: .3, anim: 'walk', cyc: .55, T: 600, seed: -vH[1], lag: i * .7 }); }).join('');
}
if (dry && day) {
  // a pair of birds lands on the roof edge, pecks about, flies off, every ~12 min
  const T2 = 720;
  lf += [0, 1].map(i => actor('bird', [['sat', -6 + i * 2, 4 + i], ['s', 58 + i * 2.6, 10.6 + i * .66, 'ny', 'fly'], ['s', 59.6 + i * 2.6, 13.5 + i * .66, 'ny', 'fly'],
    ['p', 3 + i, 'perch'], ['s', 60.8 + i * 2.6, 13.8 + i * .66, 'ny', 'perch'], ['p', 4, 'perch'], ['s', 106, 3 - i, 'ny', 'fly']],
    { sp: 9, anim: 'fly', cyc: .3, T: T2, seed: 40, lag: i * .9, right: 'ny', left: 'nx' })).join('');
}
const banner = t => `<div style="position:absolute;left:3%;bottom:5%;padding:.7cqw 1.8cqw;border-radius:99px;background:rgba(10,14,35,.62);color:#fff;font:800 2.3cqw/1.25 Manrope,sans-serif;white-space:nowrap">${t}</div>`;
const PR = __PROPS__, KM = TM / PR.px_per_m, COSE = 0.915;
// a rendered prop standing on the point (x%, y%) of the picture; hang = metres up to the hook for hanging props
const prop = (nm, x, yy, sc = 1, extra = '', hang = 0) => { const p = PR.props[nm]; if (!p) return ''; const f = KM * sc;
  const oy = p.gy - hang * COSE * PR.px_per_m;
  return `<img src="__PIMG__${nm}_${night ? 'night' : 'day'}.png?v=__PV__" style="position:absolute;left:calc(${x}% - ${(p.gx * f).toFixed(2)}cqw);top:calc(${yy}% - ${(oy * f).toFixed(2)}cqw);width:${(p.w * f).toFixed(2)}cqw;transform-origin:${(p.gx * f).toFixed(2)}cqw ${(oy * f).toFixed(2)}cqw;${extra}">`; };
const ssn = q && q.startsWith('m-') ? q.slice(2) : m == 2 ? 'feb' : ed >= -21 && ed <= 7 ? 'easter' : m == 10 ? 'oct' : '';
let am = '';
if (ssn == 'easter' && k != 'easter') am = prop('egg1', 21, 85) + prop('egg2', 31, 89) + prop('egg3', 11, 78)
  + actor('bunny', [['at', -6.5, -2], ['w', -5.2, -2], ['p', 2], ['w', -5.2, .2], ['p', 2.5], ['w', -5.2, 2.6], ['p', 1.5], ['w', -2.8, 2.6], ['p', 2], ['w', -2.8, 4.5]], { sp: .55, anim: 'hop', cyc: .5, T: 900, seed: 77 });
if (ssn == 'oct' && k != 'halloween') am = prop('pumpkin', 14.6, 80.5, 1.1) + prop('pumpkin', 18.5, 83, 1.05) + prop('pumpkin', 30.6, 87.2, 1.15)
  + (night ? actor('ghost', [['sat', 9, 62], ['s', 12, 60.5, 'ny', 'float'], ['p', 3, 'float'], ['s', 9.5, 59, 'nx', 'float']], { sp: .5, anim: 'float', T: 1200, seed: 5 }) : '');
const cnyD = CNY[y] ? Math.round((new Date(y, m - 1, d) - new Date(y, +CNY[y].slice(0, 2) - 1, +CNY[y].slice(3))) / 864e5) : 99;
const nthSun = (mo, nn) => 1 + (7 - new Date(y, mo - 1, 1).getDay()) % 7 + 7 * (nn - 1);
const deco = (on, html) => on ? html : '';
am += deco(m == 12 || (m == 1 && d <= 7) || q == 'm-star', prop('star_lantern', 46.2, 39.6, 1.2, 'animation:llsway2 4s ease-in-out infinite', 1.9));
am += deco((cnyD >= -2 && cnyD <= 7) || q == 'm-cny', prop('lantern', 41.5, 46.6, 1.2, 'animation:llsway2 3s ease-in-out infinite', 1.5) + prop('lantern', 52.8, 49.2, 1.2, 'animation:llsway2 3.7s ease-in-out -1s infinite', 1.5));
am += deco((m == 11 && d <= 2 && night) || q == 'm-candles', prop('candle', 18.4, 83.2, 1) + prop('candle', 20.9, 85.7, 1) + prop('candle', 23.4, 83.7, 1) + prop('candle', 15.9, 86.2, 1));
// ---- rooftop decorations: 2F roof slab, roof deck, carport roof
const along = (x1, y1, x2, y2, n, sag, f) => Array.from({ length: n }, (_, i) => { const t = n > 1 ? i / (n - 1) : .5; return f(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + Math.sin(Math.PI * t) * sag, i); }).join('');
const BULB = ['#ff4d5e', '#ffd84d', '#4dd8ff', '#6dff8a', '#ff8af0'];
const bulbs = (x1, y1, x2, y2, n, sag) => along(x1, y1, x2, y2, n, sag, (x, yy, i) => still('bulb' + (i % 5), night ? 'day_night_px' : 'day_day_px', x, yy,
  { sc: 1.4, css: `animation:lltw ${(1.6 + (i % 4) * .45).toFixed(2)}s ease-in-out ${(-i * .37).toFixed(2)}s infinite;${night ? `filter:drop-shadow(0 0 .45cqw ${BULB[i % 5]})` : ''}` }));
const bunting = (x1, y1, x2, y2, n, sag, cols) => along(x1, y1, x2, y2, n, sag, (x, yy, i) => still('pen_' + cols[i % cols.length], (night ? 'night' : 'day') + '_hang_' + (y2 < y1 ? 'px' : 'py'), x, yy,
  { css: `transform-origin:50% 0;animation:llsway2 ${(2.2 + (i % 3) * .4).toFixed(1)}s ease-in-out ${(-i * .3).toFixed(1)}s infinite` }));
const at = (x, yy, w, svg, anim = '') => `<div style="position:absolute;left:${x}%;top:${yy}%;width:${w}cqw;${anim}">${svg}</div>`;
const xmasSeason = m == 12 || (m == 1 && d <= 7) || q == 'm-xmas';
if (xmasSeason) am += bulbs(53.2, 14, 55.1, 18.3, 4, .2) + bulbs(56.1, 18.6, 68, 21.6, 11, .6) + bulbs(62.4, 51, 66.1, 53.9, 4, .2) + bulbs(67.2, 53.5, 78.2, 47.2, 10, .5) + prop('tree', 62.9, 12.2) + prop('snowman', 47.1, 27.4);
if (ssn == 'oct' || k == 'halloween') am += prop('pumpkin', 64.8, 12.8, 1.1) + prop('cat', 51.2, 26.4, 1.1);
if (k == 'bday') am += bunting(53.2, 13.6, 55.1, 17.9, 3, .3, ['pink', 'yel', 'sky', 'vio', 'mint']) + bunting(56.3, 18.3, 68, 21.3, 10, 1, ['pink', 'yel', 'sky', 'vio', 'mint']);
if (ssn == 'jun') am += bunting(53.2, 13.6, 55.1, 17.9, 3, .3, ['phb', 'phw', 'phr', 'phy']) + bunting(56.3, 18.3, 68, 21.3, 10, 1, ['phb', 'phw', 'phr', 'phy']);
if (m == 2 || q == 'm-feb') am += prop('balloon', 67.6, 12.6, 1, 'animation:llsway2 4s ease-in-out infinite');
if (!k && !sn && !lf && !am) return '';
let h = '';
if (k == 'xmas') h = banner('Merry Christmas!');
if (k == 'cny') h = banner('Kung Hei Fat Choi!');
if (k == 'mom') h = banner('Happy Mother\'s Day!');
if (k == 'dad') h = banner('Happy Father\'s Day!');
if (k == 'newyear') h = banner(`Happy New Year ${m == 12 ? y + 1 : y}!`);
if (k == 'easter') h = prop('egg1', 22, 71, 1) + prop('egg2', 27, 76, 1) + prop('egg3', 32, 70, 1) + prop('egg2', 18, 77, 1) + prop('egg1', 36, 77, 1)
  + actor('bunny', [['at', -1.6, -1.2], ['w', -1.6, .6], ['p', 2], ['w', -.4, .6], ['p', 1.5], ['w', -.4, 2.2], ['p', 2], ['w', -2.4, 2.2], ['p', 1.5], ['w', -2.4, -1.2]], { sp: .55, anim: 'hop', cyc: .5, T: 900, seed: 9 }) + banner('Happy Easter!');
if (k == 'halloween') h = prop('pumpkin', 37.7, 69.7, 1.4) + prop('pumpkin', 40.7, 70.5, 1.15) + prop('pumpkin', 43.5, 66.6, 1)
  + (night ? actor('ghost', [['sat', 12, 55], ['s', 16, 53, 'ny', 'float'], ['p', 2.5, 'float'], ['s', 12.5, 51.5, 'nx', 'float']], { sp: .6, anim: 'float', T: 900, seed: 3 }) : '') + banner('Happy Halloween!');
if (k == 'bday') h = prop('balloons', 27.5, 52, .9, 'animation:llsway2 3.6s ease-in-out infinite') + banner(`Happy birthday, ${q ? 'Alex' : BD[key]}!`);
return `<div style="position:absolute;inset:0;container-type:size;overflow:hidden;pointer-events:none"><style>${kf}</style>${lf}${am}${sn && `<div style="position:absolute;inset:0;animation:llsnin 3s ease">${sn}</div>`}${h}</div>`;
"""
SPECIAL_CSS = ("@keyframes llsnin { from { opacity: 0 } } @keyframes llf4 { to { left: -400% } } @keyframes llf6 { to { left: -600% } } @keyframes llf8 { to { left: -800% } }"
               "@keyframes llsleigh { from { transform: translateX(100cqw) } to { transform: translateX(-45cqw) } }"
               "@keyframes lltw { 50% { opacity: .2; transform: scale(.7) } }"
               "@keyframes llboom { 0% { opacity: 0; transform: scale(.2) } 20% { opacity: 1 } 70% { opacity: 1; transform: scale(1.3) } 100% { opacity: 0; transform: scale(1.5) } }"
               "@keyframes llwave { 50% { transform: skewY(6deg) scaleX(.94) } }"
               "@keyframes llhop { 50% { transform: translateY(-1.5cqw) } }"
               "@keyframes llbat { 25% { transform: translate(6cqw, -2cqw) } 50% { transform: translate(12cqw, 1cqw) } 75% { transform: translate(5cqw, 3cqw) } }"
               "@keyframes llfloat { 50% { transform: translateY(-1.2cqw) } }"
               "@keyframes llsnow { to { transform: translateY(108cqh) } }"
               "@keyframes llblink { 0%, 93%, 100% { transform: scaleY(1) } 96% { transform: scaleY(.1) } }"
               "@keyframes llsway2 { 0%, 100% { transform: rotate(-4deg) } 50% { transform: rotate(4deg) } }"
               "@keyframes llflick { 0% { transform: scale(1, 1) rotate(-3deg); opacity: .9 } 100% { transform: scale(.85, 1.12) rotate(3deg); opacity: 1 } }"
               "@keyframes llfw { 0% { opacity: 0; transform: scale(.2) } 3% { opacity: 1 } 9% { opacity: 1; transform: scale(1.3) } 13%, 100% { opacity: 0; transform: scale(1.5) } }"
               "@keyframes llheart { 0% { opacity: 0; transform: translateY(0) scale(.6) } 6% { opacity: .95 } 30% { opacity: 0; transform: translate(2cqw, -24cqh) scale(1) } 30.01%, 100% { opacity: 0 } }"
               "@keyframes llbunny { 0% { left: -8%; top: 84% } 14% { left: 38%; top: 72% } 14.01%, 100% { left: -20%; top: 72% } }"
               "@keyframes llbatx { 0% { left: 105%; top: 6% } 14% { left: 50%; top: 15% } 28% { left: -10%; top: 3% } 28.01%, 100% { left: -20%; top: 3% } }"
               "@keyframes llghost { 0%, 100% { opacity: 0; transform: translateY(0) } 10%, 30% { opacity: .85; transform: translateY(-1.5cqw) } 40% { opacity: 0 } }"
               "@keyframes llbob { to { transform: translateY(-.5cqw) } }"
               "@keyframes llleg { to { transform: rotate(28deg) } }"
               "@keyframes lldogs { 0% { left: -12%; top: 88%; transform: scaleX(1) } 9% { left: 38%; top: 72% } 9.01%, 45% { left: -30%; top: 72% }"
               " 45.01% { left: 40%; top: 73%; transform: scaleX(-1) } 54% { left: -14%; top: 90%; transform: scaleX(-1) } 54.01%, 100% { left: -30%; top: 90%; transform: scaleX(-1) } }"
               "@keyframes llpeck { 0%, 55%, 100% { transform: rotate(0) } 65%, 78% { transform: rotate(32deg) } 72% { transform: rotate(24deg) } }"
               "@keyframes llhens { 0%, 100% { opacity: 0 } 4%, 40% { opacity: 1 } 44% { opacity: 0 } }"
               "@keyframes llflap { to { transform: scaleY(.35) } }"
               "@keyframes llbirdhop { 0%, 70%, 100% { transform: none } 78% { transform: translateY(-.5cqw) } 86% { transform: rotate(-12deg) } }"
               "@keyframes llbirdf { 0% { left: 98%; top: 0%; opacity: 1 } 8% { left: 54%; top: 14.5%; opacity: 1 } 8.01%, 49.99% { left: 54%; top: 14.5%; opacity: 0 }"
               " 50% { left: 54%; top: 14.5%; opacity: 1 } 58% { left: 6%; top: -6%; opacity: 1 } 58.01%, 100% { left: 6%; top: -6%; opacity: 0 } }"
               "@keyframes llbirds { 0%, 7.99% { opacity: 0 } 8%, 49.99% { opacity: 1 } 50%, 100% { opacity: 0 } }"
               "@keyframes llsway { to { margin-left: 2.2cqw } }"
               "@keyframes llsanta { 0% { transform: translate(110cqw, 16cqh) } 6% { transform: translate(70cqw, 6cqh) } 12% { transform: translate(30cqw, 11cqh) }"
               " 18% { transform: translate(-10cqw, 3cqh) } 22%, 100% { transform: translate(-50cqw, 8cqh) } }")


SUN_JS = r"""
const s = states['sun.sun']; if (!s) return '';
const pt = new URLSearchParams(location.search).get('llsun');   // preview: ?llsun=0..1 = sunrise..sunset
const el = pt ? Math.sin(Math.PI*pt)*50 : Number(s.attributes.elevation); if (isNaN(el)) return '';
const set = new Date(s.attributes.next_setting).getTime(); let rise = new Date(s.attributes.next_rising).getTime();
if (rise > set) rise -= 864e5;
const t = pt ? Number(pt) : Math.max(0, Math.min(1, (Date.now() - rise) / (set - rise)));
const HZ = 200;                                    // horizon line (viewBox y); the sun's path is an arc over the house
const sx = 20 + t*960, sy = HZ - Math.sin(Math.PI*t)*125;
const w = states['__WX__'] ? states['__WX__'].state : '';
const clear = ['sunny','partlycloudy','windy'].includes(w);
const dusk = el > 14 ? 0 : el > 0 ? (14 - el)/14 : Math.max(0, (el + 6)/6);
const k = el > 0 ? (clear ? .55 : .28) : 0;   // glow was hiding the house
const ks = !k || ['rainy','pouring','lightning','lightning-rainy','hail','fog','snowy','snowy-rainy'].includes(w) ? 0 : clear ? .8 : .35;   // the sun itself: hidden in rain and fog
const mix = (a, b, f) => '#' + [0,2,4].map(i => Math.round(parseInt(a.substr(i,2),16)*(1-f) + parseInt(b.substr(i,2),16)*f).toString(16).padStart(2,'0')).join('');
const c1 = mix('ffe9a6','ff9a52',dusk), c2 = mix('fff1c2','ffb06a',dusk);
const ang = Math.atan2(330 - sy, 500 - sx), L = 1500;
const P = a => `${(sx + Math.cos(a)*L).toFixed(0)},${(sy + Math.sin(a)*L).toFixed(0)}`;
const rays = [[-.40,.04,.42,6],[-.19,.03,.32,7.3],[0,.05,.42,8.6],[.21,.032,.32,9.9],[.40,.042,.38,11.2]].map(([o,wd,op,d]) =>
  `<polygon points="${sx},${sy} ${P(ang+o-wd)} ${P(ang+o+wd)}" fill="url(#llray)" opacity="${op}"><animate attributeName="opacity" values="${op};${op/2};${op}" dur="${d}s" repeatCount="indefinite"/></polygon>`).join('');
const sun = ks ? `<svg viewBox="0 0 1000 560" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;opacity:${ks};transition:opacity 2s;-webkit-mask:url(__SKM__) 0 0/100% 100%;mask:url(__SKM__) 0 0/100% 100%">
<defs><radialGradient id="llglow" cx="${sx}" cy="${sy}" r="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="${c1}" stop-opacity=".9"/><stop offset=".3" stop-color="${c1}" stop-opacity=".22"/><stop offset="1" stop-color="${c1}" stop-opacity="0"/></radialGradient>
<radialGradient id="llray" cx="${sx}" cy="${sy}" r="1100" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="${c2}"/><stop offset=".7" stop-color="${c2}" stop-opacity=".3"/><stop offset="1" stop-color="${c2}" stop-opacity="0"/></radialGradient></defs>
<rect width="1000" height="560" fill="url(#llglow)"/>${rays}<linearGradient id="lldisc" x1="0" y1="${HZ - 14}" x2="0" y2="${HZ + 26}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="${c2}" stop-opacity=".95"/><stop offset="1" stop-color="${c2}" stop-opacity="0"/></linearGradient><circle cx="${sx}" cy="${sy}" r="38" fill="url(#lldisc)"/></svg>` : '';
const a = (dusk*.6).toFixed(3);
const MSK = '-webkit-mask:url(__SKM__) 0 0/100% 100%;mask:url(__SKM__) 0 0/100% 100%';
// night picture, sun just below the horizon: violet sky with an orange horizon, fading to dark
const twi = el <= 0 && dusk ? `<div style="position:absolute;inset:0;opacity:${dusk.toFixed(3)};background:linear-gradient(180deg,#2b2f6b 0%,#6a4a8c 28%,#d9785f 52%,#f0a56a 66%,rgba(60,50,80,.6) 100%);${MSK}"></div>` : '';
const tint = el > 0 && dusk ? `<div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(255,120,60,${a}) 0%, rgba(255,150,85,${(dusk*.36).toFixed(3)}) 40%, rgba(255,185,120,${(dusk*.14).toFixed(3)}) 70%, rgba(255,185,120,0) 88%)"></div>` : '';
const sh = el > 0 ? (clear ? 1 : .4) * Math.min(1, el / 4) : 0;
const f = t * 6, i0 = Math.min(5, Math.floor(f)), fr = f - i0;   // 7 ray-traced sun positions (house/shade3d.py), crossfaded
const shade = [0,1,2,3,4,5,6].map(i => `<img src="__SHB__${i}.png?v=__SHV__" style="position:absolute;inset:0;width:100%;height:100%;opacity:${(sh * (i == i0 ? 1 - fr : i == i0 + 1 ? fr : 0)).toFixed(2)};transition:opacity 3s">`).join('');
const wet = ['rainy','pouring','lightning-rainy','lightning','hail'].includes(w);   // grey rain clouds, slightly duller sky by day
// how hard it rains: 1 drizzle, 2 light, 3 moderate, 4 heavy, from the forecast's mm for this hour (drawings: house/rain.py)
const falls = ['rainy','pouring','lightning-rainy','hail'].includes(w), hrs = ((states['__FC__'] || {}).attributes || {}).hourly || [];
const hr = hrs.find(h => { const d = Date.now() - new Date(h.datetime); return d >= 0 && d < 36e5; }) || hrs[0], mm = hr ? Number(hr.precipitation) || 0 : 1;
const lv = !falls ? 0 : Math.max(mm < .5 ? 1 : mm < 2.5 ? 2 : mm < 7.5 ? 3 : 4, w === 'pouring' ? 3 : 1);
const storm = w.startsWith('lightning'), dl = Math.max(lv, storm ? 3 : 0) || 2;   // dl = how dull the sky gets
const pic = (name, css) => `<img src="__IMG__${name}.svg?v=__SHV__" style="position:absolute;inset:0;width:100%;height:100%;${css}">`;
const drops = (part, css) => (storm ? pic(part ? 'bolt_back' : 'bolt_front', css) : '') + (lv ? pic(`rain${lv}_${el > 0 ? 'day' : 'night'}${part}`, css) : '');
const cloudy = wet || ['partlycloudy','cloudy'].includes(w);   // soft clouds drifting over the sky
const CL = [[14,9,1,95,0],[48,5,.8,120,-40],[76,13,1.15,105,-75],[30,17,.7,140,-20]];
const clouds = cloudy ? `<svg viewBox="0 0 1000 560" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;opacity:${(wet ? .95 : w == 'cloudy' ? .85 : .7) * (el > 0 ? 1 : .16 + .3*dusk)};-webkit-mask:url(__SKM__) 0 0/100% 100%;mask:url(__SKM__) 0 0/100% 100%">
<defs><filter id="llcf" x="-50%" y="-80%" width="200%" height="260%"><feGaussianBlur stdDeviation="7"/></filter>
<linearGradient id="llcg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${wet ? '#c3ccd9' : '#fff'}"/><stop offset="1" stop-color="${wet ? '#8b98ad' : dusk ? mix('e6ecf5','ffc9a0',dusk) : '#dfe7f2'}"/></linearGradient></defs>
${CL.map(([x,y,sc,d,dl]) => `<g filter="url(#llcf)" opacity=".9"><g transform="translate(${x*10} ${y*5.6}) scale(${sc})"><g fill="url(#llcg)"><ellipse cx="0" cy="14" rx="78" ry="17"/><ellipse cx="-30" cy="4" rx="34" ry="21"/><ellipse cx="12" cy="-4" rx="40" ry="28"/><ellipse cx="44" cy="6" rx="28" ry="18"/></g>
<animateTransform attributeName="transform" type="translate" additive="sum" values="-160 0;160 0;-160 0" dur="${d*2}s" begin="${dl}s" repeatCount="indefinite"/></g></g>`).join('')}</svg>` : '';
// the sun and clouds are cut out along the house and sit behind the decorations; shade and warm light fall on everything
const warm = k ? `<div style="position:absolute;inset:0;opacity:${k};background:radial-gradient(circle at ${sx/10}% ${sy/5.6}%, ${c1}38, ${c1}00 70%)"></div>` : '';
const dull = wet && el > 0 ? `<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(96,116,146,${.16*dl}),rgba(130,148,172,${.08*dl}));${MSK}"></div>` : '';
return '__PART__' == 'back' ? dull + twi + sun + drops('_back', MSK) + clouds : shade + tint + warm + drops('', '');
"""


def sky_sun(part):
    """part back = sun + clouds behind the house, front = shade + light on it. Sun that moves left (sunrise) to right (sunset), rays aimed at the house; orange sky near sunset."""
    return {"type": "custom:button-card", "entity": "sun.sun", "show_name": False, "show_icon": False, "show_state": False, "show_label": False,
            "tap_action": {"action": "none"}, "triggers_update": [E["WEATHER"], E["CLOCK"], E["FC"]],
            "style": {"left": "0", "top": "0", "width": "100%", "height": "100%", "transform": "none", "pointer-events": "none"},
            "styles": {"card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "0"}, {"height": "100%"},
                                {"border-radius": "0"}, {"overflow": "hidden"}],
                       "grid": [{"height": "100%"}], "custom_fields": {"sky": [{"position": "absolute"}, {"inset": "0"}]}},
            "custom_fields": {"sky": "[[[" + SUN_JS.replace("__PART__", part).replace("__WX__", E["WEATHER"]).replace("__SKM__", f"{HOUSE_IMG}L_skymask.png?v={HOUSE_V}").replace("__FC__", E["FC"]).replace("__IMG__", HOUSE_IMG).replace("__SHB__", HOUSE_IMG + "L_sun_").replace("__SHV__", HOUSE_V) + "]]]"}}


def special_days():
    """Christmas, New Year, Australia Day, Easter, Halloween and birthdays on the house picture (add ?llday=xmas etc. to preview)."""
    return {"type": "custom:button-card", "entity": E["CLOCK"], "show_name": False, "show_icon": False, "show_state": False, "show_label": False,
            "tap_action": {"action": "none"}, "extra_styles": SPECIAL_CSS,
            "triggers_update": ["input_datetime." + p + "_birthday" for p in ("alex", "chris", "emma", "mom", "dad")] + XMAS + ["sun.sun", E["WEATHER"]],
            "style": {"left": "0", "top": "0", "width": "100%", "height": "100%", "transform": "none", "pointer-events": "none"},
            "styles": {"card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "0"}, {"height": "100%"},
                                {"border-radius": "0"}, {"overflow": "visible"}],
                       "grid": [{"height": "100%"}], "custom_fields": {"fx": [{"position": "absolute"}, {"inset": "0"}]}},
            "custom_fields": {"fx": "[[[" + SPECIAL_JS.replace("__BD__", json.dumps(BIRTHDAYS)).replace("__XMAS__", json.dumps(XMAS)).replace("__WX__", E["WEATHER"]).replace("__PROPS__", open(os.path.join(HERE, "data", "props.json"), encoding="utf-8").read()).replace("__PIMG__", HOUSE_IMG + "props/").replace("__PV__", HOUSE_V).replace("__LIFE__", open(os.path.join(HERE, "data", "life.json"), encoding="utf-8").read()).replace("__LIMG__", HOUSE_IMG + "life/").replace("__LV__", HOUSE_V) + "]]]"}}


def house_layers():
    """Solar house picture: each room's windows glow when its lights are on (layers cut by house/build.py)."""
    L = json.load(open(os.path.join(HERE, "data", "house_layers.json"), encoding="utf-8"))
    anyon = lambda ents: [{"condition": "or", "conditions": [{"condition": "state", "entity": e, "state": "on"} for e in ents]}]
    night = [{"condition": "state", "entity": "sun.sun", "state": "below_horizon"}]
    def layer(key, conds, opacity=1, blend="normal"):
        d = L[key]
        img = {"type": "image", "image": f"{HOUSE_IMG}L_{key}.png?v={HOUSE_V}", "tap_action": {"action": "none"},
               "style": {"left": f"{d['x']:.3f}%", "top": f"{d['y']:.3f}%", "width": f"{d['w']:.3f}%", "transform": "none",
                         "opacity": str(opacity), "pointer-events": "none", "animation": "llfade .6s ease", "mix-blend-mode": blend}}
        return {"type": "conditional", "conditions": [] if os.environ.get("LL_HOUSE_TEST") else conds, "elements": [img]}  # test: show every layer
    chand, kitchen, dining = ROOMS["chandelier"][2], ROOMS["kitchen"][2], ROOMS["dining"][2]
    grid_flow = [{"condition": "or", "conditions": [  # buying or selling more than 20 W
        {"condition": "numeric_state", "entity": "sensor.solar_inverter_grid_power_net", "above": 20},
        {"condition": "numeric_state", "entity": "sensor.solar_inverter_grid_power_net", "below": -20}]}]
    elev = lambda **kw: {"condition": "numeric_state", "entity": "sensor.sun_solar_elevation", **kw}
    wx = lambda st, neg=False: {"condition": "state", "entity": E["WEATHER"], ("state_not" if neg else "state"): st}
    pv = lambda **kw: {"condition": "numeric_state", "entity": "sensor.solar_inverter_total_pv_power", **kw}
    day, twilight = elev(above=8), elev(above=-6, below=8)
    def full(name, conds):  # whole-picture look (day / grey sky / sunset); night = the base picture
        return {"type": "conditional", "conditions": conds, "elements": [{"type": "image", "image": f"{HOUSE_IMG}{name}?v={HOUSE_V}",
                "tap_action": {"action": "none"}, "style": {"left": "0", "top": "0", "width": "100%", "height": "100%", "transform": "none",
                "pointer-events": "none", "animation": "llfade 1.2s ease"}}]}
    looks = []
    clear = ["sunny", "partlycloudy", "windy"]
    looks += [sky_sun("back"), special_days(), sky_sun("front")]   # sun + rain behind the decorations + animals, light and shade on top
    rain = [full("stars.svg", [wx(["clear-night"]), elev(below=0)])]
    flow = lambda ent: [{"condition": "or", "conditions": [{"condition": "numeric_state", "entity": ent, "above": 20},
                                                           {"condition": "numeric_state", "entity": ent, "below": -20}]}]
    def car(key):   # always shown for now (later: from a camera); dimmed at night
        d = L[key]
        base = {"left": f"{d['x']:.3f}%", "top": f"{d['y']:.3f}%", "width": f"{d['w']:.3f}%", "transform": "none", "pointer-events": "none"}
        img = lambda f: {"type": "image", "image": f"{HOUSE_IMG}L_{key}.png?v={HOUSE_V}", "tap_action": {"action": "none"}, "style": {**base, "filter": f}}
        return [{"type": "conditional", "conditions": [elev(above=0)], "elements": [img("none")]},
                {"type": "conditional", "conditions": [elev(below=0)], "elements": [img("brightness(.5) saturate(.8)")]}]
    return looks + [layer("grid", grid_flow, blend="screen"), layer("solar", flow("sensor.solar_inverter_total_pv_power"), blend="screen"),
                    layer("battery", flow("sensor.solar_inverter_battery_power_net"), blend="screen"),   # glow adds light on any sky
                    layer("back", night), layer("dkl", night), layer("flood", anyon(ROOMS["yard"][2][:1])),                      # not smart: lit every night
            layer("tv_a_spill", anyon(chand)), layer("dining_chand", anyon(chand)), layer("dining_spill", anyon(kitchen)),
            layer("kitchen", anyon(dining), .35),                              # dining light reaches the kitchen a bit
            layer("tv_a", anyon(TV_ROOM)), layer("tv_b", anyon(TV_ROOM)),
            layer("dining", anyon(dining)), layer("kitchen", anyon(kitchen)),
            layer("chand", anyon(chand)), layer("string", anyon(["switch.outdoor_string_lights"])),
            layer("porch", anyon(["switch.1f_front_door_entry_lights"]), blend="screen")] + rain


def vac_map(h=300, slot="", floors=None):
    """3D house map (t90-map-card via our ll-house-map wrapper): map only, Night, robot live; tap a room = tick it.
    Without data/house_maps.json the map card draws the robot's own map."""
    plan = os.path.join(HERE, "data", "house_maps.json")   # optional: your own floor plan, exported from t90-map-card (git-ignored)
    maps = json.load(open(plan, encoding="utf-8")) if os.path.exists(plan) else {}
    cards = []
    for f in VAC_ROOMS:
        img = f"image.{VACP}_{f.lower().replace(' ', '_')}"
        card = {"type": "custom:ll-house-map", "floor": f, "entity": E["VAC"], "map_entity": img, "height": h, "maps": maps.get(img, {}),
                "work_style": "drone"}  # camera follows the robot while it works
        if slot:
            card["slot"] = slot
        if floors:  # both floors side by side, labelled
            card["label"] = f
            cards.append(card)
            continue
        card["show_entity"] = E["VFLOOR"]  # the card hides itself on the other floor (a conditional card reloaded the 3D map on every floor switch)
        cards.append(card)
    return grid(cards, len(cards)) if floors else stack(cards)


# Vacuum buttons show the Orbit light until the robot reacts.
# Start / routines: while the clean is being prepared (scripts running); sensor.vacuum_runner says which one was tapped.
VAC_RUN_IDS = ["script.vacuum_clean_smart", "script.vacuum_routine", "sensor.vacuum_runner"]
def vac_start_busy(routine=""):
    return J("const run = ['script.vacuum_clean_smart', 'script.vacuum_routine'].some(i => states[i] && states[i].state === 'on');"
             " const r = ((states['sensor.vacuum_runner'] || {}).attributes || {}).routine || ''; return run && r === " + json.dumps(routine) + ";")
# Stop / Pause / Dock: up to 20 s after the tap, until the robot's state changes to one of the wanted ones.
def vac_cmd_busy(script, want):
    return J("const s = states['" + script + "'], v = states['{{VAC}}']; if (!s || !v) return false; if (s.state === 'on') return true;"
             " const t = Date.parse(s.attributes.last_triggered || 0); return Date.now() - t < 20000 && Date.parse(v.last_changed) < t && !" + json.dumps(want) + ".includes(v.state);")


VAC_ROUTINES = {  # key: (name, icon, hue, sub, floors) -> script.vacuum_routine
    "full": ("Full clean", "mdi:home-outline", "teal", "Vacuum + mop", ("1st Floor", "2nd Floor")),
    "meals": ("After meals", "mdi:silverware-fork-knife", "orange", "Kitchen + living", ("1st Floor",)),
    "deep": ("Deep clean", "mdi:star-four-points-outline", "violet", "Max · 2 passes", ("1st Floor", "2nd Floor")),
    "sweep": ("Intensive sweep", "mdi:broom", "pink", "Vacuum · max · 2×", ("1st Floor", "2nd Floor")),
}


def vac_routines():
    """One tap = fill in the settings for the routine, then our Clean (all robot checks stay in vacuum_clean_smart)."""
    out = []
    for f in VAC_ROOMS:
        tiles = []
        for k, (name, icon, hue, sub, floors) in VAC_ROUTINES.items():
            if f not in floors:
                continue
            fl = floors[0] if len(floors) == 1 else f
            ask = f"Start {name} on the {fl.lower()}?" + (" Check the robot is upstairs and the drop by the railing is blocked." if fl == "2nd Floor" else "")
            c = bc("ll_scene", name=name, icon=icon, entity="script.vacuum_routine", triggers_update=VAC_RUN_IDS,
                   variables={"hue": T[hue], "script": "script.vacuum_routine", "sub": sub, "vac": True, "busy": vac_start_busy(k)},
                   tap_action={"action": "perform-action", "perform_action": "script.turn_on", "target": {"entity_id": "script.vacuum_routine"},
                               "data": {"variables": {"routine": k}}, "confirmation": {"text": ask}},
                   styles={"card": [{"--ll-scene-h": "116px"}, {"padding": "14px 16px"}],
                           "img_cell": [{"width": "32px"}, {"height": "32px"}, {"border-radius": "11px"}], "icon": [{"width": "18px"}]})
            tiles.append(c)
        out.append({"type": "conditional", "conditions": [{"condition": "state", "entity": E["VFLOOR"], "state": f}],
                    "card": grid(tiles, 2)})
    return [sec("Routines")] + out


def vbtn(name, icon, script, want, hue="green", primary=False):
    b = btn(name, icon, act("script.turn_on", script), hue, primary, triggers_update=[script, E["VAC"]])
    b["variables"]["busy"] = vac_cmd_busy(script, want)
    return b


def vacuum_cards(cols, live_map=False, parts=False):
    sel = lambda ent, val: act("input_select.select_option", ent, {"option": val})
    status = html(VAC_STATUS_JS, [E[k] for k in ("VAC", "VBAT", "VPROG", "VROOM", "VEND", "VERR", "VMODE", "VMAP", "VFILTER", "VMAIN", "VSIDE", "VSENS", "VJOB", "VSTAT", "VCLEAN")])
    picked = ("const byFloor = " + json.dumps({f: [r[0] for r in rs] for f, rs in VAC_ROOMS.items()}) + ";"
              " const n = (byFloor[(states['{{VFLOOR}}'] || {}).state] || []).filter(i => states[i] && states[i].state === 'on').length; ")
    start = btn("Start", "mdi:play", act("script.turn_on", "script.vacuum_clean_smart"), primary=True)
    start.update(name=J(picked + "return states['{{VAC}}'] && states['{{VAC}}'].state === 'paused' ? 'Carry on' : n ? `Clean ${n} room${n > 1 ? 's' : ''}` : 'Clean floor';"),
                triggers_update=VAC_ROOM_IDS + [E["VAC"], E["VFLOOR"]] + VAC_RUN_IDS)
    start["variables"]["busy"] = vac_start_busy()
    start2 = json.loads(json.dumps(start))
    start2["tap_action"] = dict(start["tap_action"], confirmation={"text": "Clean the 2nd floor? Check the robot is upstairs and the drop by the railing is blocked."})
    on = lambda f, c: {"type": "conditional", "conditions": [{"condition": "state", "entity": E["VFLOOR"], "state": f}], "card": c}
    busy = [{"condition": "state", "entity": E["VAC"], "state": "cleaning"}, {"condition": "state", "entity": "script.vacuum_clean_smart", "state": "on"}]
    idle = [{"condition": "state", "entity": E["VAC"], "state_not": "cleaning"}, {"condition": "state", "entity": "script.vacuum_clean_smart", "state_not": "on"}]
    on = lambda f, c: {"type": "conditional", "conditions": [{"condition": "state", "entity": E["VFLOOR"], "state": f}] + idle, "card": c}
    start1, start2 = on("1st Floor", start), on("2nd Floor", start2)
    stop = {"type": "conditional", "conditions": [{"condition": "or", "conditions": busy}],
            "card": vbtn("Stop", "mdi:stop", "script.vacuum_stop_lamplight", ["idle", "docked", "paused", "returning"], "coral", primary=True)}
    actions = {"type": "custom:layout-card", "layout_type": "custom:grid-layout",
               "layout": {"grid-template-columns": "minmax(0, 1.6fr) minmax(0, 1fr) minmax(0, 1fr)", "grid-gap": "10px", "margin": "0", "padding": "0"},
               "cards": [stop, start1, start2, vbtn("Pause", "mdi:pause", "script.vacuum_pause_lamplight", ["paused", "idle", "docked"]), vbtn("Dock", "mdi:home-import-outline", "script.vacuum_dock_lamplight", ["returning", "docked"])]}
    mode = grid([opt(n, i, E["WMODE"], v_, sel(E["WMODE"], v_), "violet") for n, i, v_ in
                 (("Vacuum", "mdi:robot-vacuum", "vacuum"), ("Vac + mop", "mdi:layers-outline", "vac_and_mop"), ("Mop", "mdi:water", "mop"))], 3)
    suction = grid([opt(n, i, E["WFAN"], v_, sel(E["WFAN"], v_), "teal") for n, i, v_ in
                    (("Quiet", "mdi:signal-cellular-1", "quiet"), ("Balanced", "mdi:signal-cellular-2", "balanced"),
                     ("Turbo", "mdi:signal-cellular-3", "turbo"), ("Max", "mdi:fan-plus", "max"))], 4)
    mop = grid([opt(n, i, E["WMOP"], v_, sel(E["WMOP"], v_), "sky") for n, i, v_ in
                (("Low", "mdi:water-outline", "low"), ("Medium", "mdi:water", "medium"), ("High", "mdi:water-plus", "high"))], 3)
    passes = grid([opt(f"{p}×", "mdi:repeat" if p != "1" else "mdi:numeric-1-circle-outline", E["PASSES"], p, act("input_select.select_option", E["PASSES"], {"option": p}), "pink") for p in ("1", "2", "3")], 3)
    floors = grid([opt(f, "mdi:home-floor-1" if f.startswith("1") else "mdi:home-floor-2", E["VFLOOR"], f, act("input_select.select_option", E["VFLOOR"], {"option": f}), "teal") for f in VAC_ROOMS], 2)
    rooms = []
    for f, rs in VAC_ROOMS.items():
        cards = [opt(lbl, ic, ent, "on", {"action": "toggle"}, "teal") for ent, lbl, ic in rs]
        rooms.append({"type": "conditional", "conditions": [{"condition": "state", "entity": E["VFLOOR"], "state": f}],
                      "card": grid(cards, max(2, min(3, len(cards))) if cols > 1 else 3)})
    clear = sec("Rooms", None)
    clear.update({"label": J("return " + json.dumps(VAC_ROOM_IDS) + ".some(i => states[i] && states[i].state === 'on') ? 'Clear ✕' : 'None = whole floor';"),
                  "triggers_update": VAC_ROOM_IDS, "tap_action": act("input_boolean.turn_off", VAC_ROOM_IDS)})
    setup = [sec("Cleaning mode"), mode, sec("Suction"), suction, sec("Mop wetness"), mop, sec("Passes"), passes]
    pick = [floors, clear] + rooms  # floor buttons speak for themselves: no heading
    if parts:  # tablet arranges the pieces itself
        return {"top": [status, actions], "pick": pick, "setup": setup, "routines": vac_routines()}
    if cols == 1:
        return [status, actions] + pick[:1] + ([vac_map()] if live_map else []) + pick[1:] + setup + vac_routines()  # floor, map, rooms (same as tablet)
    return [grid([stack([status, actions] + pick), stack(setup)], 2)]


# ---------------------------------------------------------------- security / cameras
GATE_JS = ("const _ps = states['sensor.front_gate_person_count'], _cs = states['sensor.front_gate_car_count']; const gateOff = ![_ps, _cs].some(x => x && !isNaN(Number(x.state)));"
           " const _n = Number((_ps || {}).state) || 0; const _c = Number((_cs || {}).state) || 0;"
           " const gate = gateOff ? 'Not available' : [_n ? `${_n} ${_n === 1 ? 'person' : 'people'}` : '', _c ? `${_c} ${_c === 1 ? 'car' : 'cars'}` : ''].filter(Boolean).join(' · ');")
GATE_IDS = ["sensor.front_gate_person_count", "sensor.front_gate_car_count"]


# Person/Car tags on a camera tile
TAG_PREFIX = {"doorbell": "front_gate"}


def cam_tile(eid, name, pre, ratio="16:9", tap=None):
    occ = TAG_PREFIX.get(pre, pre)
    badge = J("const cam = states['" + eid + "']; if (!cam || cam.state === 'unavailable') return ''; const m = states['binary_sensor." + pre + "_motion']; const mo = m && m.state === 'on';"
              " const tags = [['person', 'mdi:walk', 'Person', '{{amber}}'], ['car', 'mdi:car', 'Car', '{{sky}}']].filter(t => { const s = states['binary_sensor." + occ + "_' + t[0] + '_occupancy']; return s && s.state === 'on'; });"
              " const pill = (bg, fg, html) => `<span style='display:inline-flex;align-items:center;gap:5px;height:26px;padding:0 10px;border-radius:99px;background:${bg};color:${fg};font-size:12px;font-weight:800'>${html}</span>`;"
              " return `<div style='display:flex;justify-content:space-between;gap:6px'>${mo ? pill('{{live}}', '#fff', '● Motion') : '<span></span>'}"
              "<span style='display:flex;gap:6px'>${tags.map(t => pill(t[3], '#16123a', `<ha-icon icon=\"${t[1]}\" style=\"width:14px\"></ha-icon>${t[2]}`)).join('')}</span></div>`;")
    pic = {"type": "picture-entity", "entity": eid, "name": name, "camera_view": "auto", "show_state": False, "show_name": True,
           "aspect_ratio": ratio, "tap_action": tap or {"action": "more-info"},
           "card_mod": {"style": "ha-card { border-radius: 22px; overflow: hidden; border: none; box-shadow: none; }"
                                 " .footer { background: linear-gradient(0deg, rgba(10,15,40,.85), transparent) !important; font-family: " + FONT + "; font-weight: 800; font-size: 15px; }"}}
    return {"type": "custom:button-card", "template": "ll_base", "show_name": False, "show_icon": False,
            "triggers_update": [eid, f"binary_sensor.{pre}_motion", f"binary_sensor.{occ}_person_occupancy", f"binary_sensor.{occ}_car_occupancy"],
            "tap_action": {"action": "none"}, "extra_styles": "ha-card:active { transform: none; }",
            "custom_fields": {"cam": {"card": pic}, "badge": badge, "off": J("const c = states['" + eid + "']; return !c || c.state === 'unavailable' ? `<div style='box-sizing:border-box;width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;background:linear-gradient(160deg,#1e2655,#141b40);color:{{muted}};font-size:14px;font-weight:800'><div style=\'display:flex;flex-direction:column;align-items:center;gap:8px\'><ha-icon icon=\'mdi:video-off-outline\' style=\'display:block;width:30px;height:30px\'></ha-icon><span style=\'text-align:center;line-height:1.3\'>${'" + name + "'}<br><span style=\'font-size:12px;opacity:.8\'>Offline</span></span></div></div>` : '';")},
            "styles": {"card": [{"padding": "0"}, {"overflow": "hidden"}, {"position": "relative"}],
                       "grid": [{"grid-template-areas": '"cam"'}, {"grid-template-columns": "minmax(0, 1fr)"}],
                       "custom_fields": {"cam": [{"width": "100%"}, {"pointer-events": "auto"}], "badge": [{"position": "absolute"}, {"top": "12px"}, {"left": "12px"}, {"right": "12px"}, {"z-index": "2"}, {"pointer-events": "none"}],
                                         "off": [{"position": "absolute"}, {"top": "0"}, {"left": "0"}, {"right": "0"}, {"bottom": "0"}, {"display": "flex"}, {"z-index": "1"}, {"pointer-events": "none"}]}}}


def gate_card():
    return bc("ll_tile", entity=E["LOCK"], icon=J("return entity && entity.state === 'locked' ? 'mdi:lock' : 'mdi:lock-open-variant';"),
              name=J("const s = entity ? entity.state : 'unknown'; return s === 'locked' ? 'Locked' : s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, ' ');"),
              label="Tap for lock controls", tap_action={"action": "more-info"},
              variables={"hue": J("return entity && entity.state === 'locked' ? '{{ok}}' : '{{alert}}';"), "cap": "Front gate"},
              styles={"card": [{"min-height": "92px"}], "name": [{"font-size": "24px"}]})




def _fw_shadow(n=18, r=130):
    """Box-shadow dots in a ring: one firework burst (scaled up from the centre by @keyframes llboom)."""
    cols = ["#ffd166", "#ff6b9a", "#7dd3fc", "#a7f3d0", "#c4b5fd", "#fca5a5"]
    return ", ".join(f"{round(math.cos(2 * math.pi * i / n) * r)}px {round(math.sin(2 * math.pi * i / n) * r)}px 0 3px {cols[i % len(cols)]}" for i in range(n))


ANN_CSS = (" @keyframes llboom { 0% { transform: scale(.05); opacity: 1 } 75% { opacity: 1 } 100% { transform: scale(1.2); opacity: 0 } }"
           " @keyframes llring { 0% { transform: scale(.25); opacity: .9 } 100% { transform: scale(3.4); opacity: 0 } }"
           " @keyframes llbar { from { transform: scaleX(1) } to { transform: scaleX(0) } }"
           " @keyframes llpop { 0% { transform: scale(.6); opacity: 0 } 60% { transform: scale(1.06); opacity: 1 } 100% { transform: scale(1) } }"
           " .fw { position: absolute; width: 8px; height: 8px; border-radius: 50%; opacity: 0; box-shadow: " + _fw_shadow() + "; animation: llboom 1.8s ease-out infinite; }"
           " .ring { position: absolute; left: 50%; top: 46%; width: 320px; height: 320px; margin: -160px 0 0 -160px; border-radius: 50%; border: 8px solid var(--c); animation: llring 2.6s ease-out infinite; }")

# where the 7 bursts go off (left %, top %, delay s, colour turn)
_FW = [(18, 24, 0, 0), (78, 20, .5, 120), (50, 12, 1.0, 200), (30, 62, 1.3, 60), (72, 66, .8, 280), (8, 50, 1.6, 160), (92, 46, .3, 320)]


def announce_view(dash):
    """Door tablet full-screen announcement: big text + animation, filled from sensor.tablet_announce
    by script.tablet_announce; tap anywhere closes it and goes Home."""
    fw = "".join(f"<i class=\"fw\" style=\"left:{x}%;top:{y}%;animation-delay:{d}s;filter:hue-rotate({h}deg)\"></i>" for x, y, d, h in _FW)
    a = "const A = entity ? entity.attributes : {}; const on = entity && !['idle', 'unknown', 'unavailable'].includes(entity.state); const k = on ? (A.kind || 'happy') : 'none'; "
    card = {
        "type": "custom:button-card", "entity": "sensor.tablet_announce", "show_icon": False, "show_name": False, "show_state": False,
        "tap_action": {"action": "javascript", "javascript": "[[[ hass.callService('script', 'turn_on', {entity_id: 'script.tablet_announce_close'}); history.pushState(null, '', '/" + dash + "/home'); window.dispatchEvent(new CustomEvent('location-changed')); ]]]"},
        "custom_fields": {
            "fx": "[[[ " + a + "if (k === 'happy') return '" + fw + "'; if (k === 'none') return ''; const c = k === 'alert' ? '#ef4444' : '#f59e0b'; return [0, .85, 1.7].map(d => `<i class=\"ring\" style=\"--c:${c};animation-delay:${d}s\"></i>`).join(''); ]]]",
            "body": "[[[ " + a + "const e = (on && A.emoji) || {happy: '🎉', warn: '⚠️', alert: '⚡', none: '🏠'}[k]; const t = on ? (A.title || '') : 'Nothing new'; const m = on ? (A.message || '') : 'Tap to go back'; "
                    "return `<div style=\"font-size:96px;line-height:1;animation:llpop .6s ease-out both\">${e}</div>"
                    "<div style=\"font-size:84px;font-weight:900;letter-spacing:-.02em;line-height:1.05;margin-top:18px;animation:llpop .6s .1s ease-out both\">${t}</div>"
                    "<div style=\"font-size:32px;font-weight:600;opacity:.85;margin-top:16px;animation:llpop .6s .2s ease-out both\">${m}</div>"
                    "<div style=\"font-size:18px;font-weight:700;opacity:.55;margin-top:40px\">Tap to close</div>`; ]]]",
            "bar": "[[[ " + a + "if (!on) return ''; const c = k === 'alert' ? '#ef4444' : (k === 'warn' ? '#f59e0b' : '#ffd166'); return `<div style=\"height:6px;background:${c};transform-origin:left;animation:llbar ${A.seconds || 20}s linear both\"></div>`; ]]]"},
        "styles": {
            "grid": [{"grid-template-areas": '"body"'}, {"grid-template-columns": "1fr"}, {"grid-template-rows": "1fr"}],
            "card": [{"height": "100vh"}, {"border-radius": "0"}, {"border": "none"}, {"box-shadow": "none"}, {"background": PAGE_BG},
                     {"color": "#fff"}, {"overflow": "hidden"}, {"font-family": FONT}, {"padding": "0"}],
            "custom_fields": {"fx": [{"position": "absolute"}, {"inset": "0"}, {"pointer-events": "none"}],
                              "body": [{"position": "relative"}, {"z-index": "1"}, {"align-self": "center"}, {"justify-self": "center"},
                                       {"text-align": "center"}, {"padding": "0 48px"}, {"white-space": "normal"}],
                              "bar": [{"position": "absolute"}, {"left": "0"}, {"right": "0"}, {"bottom": "0"}]}},
        "extra_styles": ANN_CSS}
    return {"title": "Announcement", "path": "announce", "type": "panel", "subview": True, "theme": "Lamplight",
            "background": "#0f1a40", "cards": [card]}


def doorbell_tablet_view(dash):
    """Door tablet ring page: 'Someone at the door' on the left, the tall gate camera on the right.
    Tap anywhere goes Home. Talk stays on the phones (the tablet page is http, browsers only allow the mic on https)."""
    def go(path):   # a tap stops the repeating chime (script.tablet_doorbell_close), then opens the page
        return {"action": "javascript", "javascript": "[[[ hass.callService('script', 'turn_on', {entity_id: 'script.tablet_doorbell_close'}); history.pushState(null, '', '" + path + "'); window.dispatchEvent(new CustomEvent('location-changed')); ]]]"}
    home = go(f"/{dash}/home")
    text = {"type": "custom:button-card", "entity": "automation.turn_on_wall_tablet_on_doorbell", "show_icon": False, "show_name": False, "show_state": False,
            "tap_action": home,
            "custom_fields": {
                "fx": "".join(f"<i class=\"ring\" style=\"--c:#ffd166;animation-delay:{d}s\"></i>" for d in (0, .85, 1.7)),
                "body": "[[[ const lt = entity && entity.attributes.last_triggered; const t = lt ? new Date(lt) : new Date(); return `<div style=\"font-size:96px;line-height:1;animation:llpop .6s ease-out both\">🔔</div>"
                        "<div style=\"font-size:68px;font-weight:900;letter-spacing:-.02em;line-height:1.05;margin-top:22px\">Someone at<br>the door</div>"
                        "<div style=\"font-size:28px;font-weight:600;opacity:.8;margin-top:16px\">Doorbell pressed ${t.toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'})}</div>"
                        "<div style=\"font-size:18px;font-weight:700;opacity:.55;margin-top:36px\">Talk from your phone · Tap to close</div>`; ]]]"},
            "styles": {
                "grid": [{"grid-template-areas": '"body"'}, {"grid-template-columns": "1fr"}, {"grid-template-rows": "1fr"}],
                "card": [{"height": "100vh"}, {"border-radius": "0"}, {"border": "none"}, {"box-shadow": "none"}, {"background": PAGE_BG},
                         {"color": "#fff"}, {"overflow": "hidden"}, {"font-family": FONT}, {"padding": "0"}],
                "custom_fields": {"fx": [{"position": "absolute"}, {"inset": "0"}, {"pointer-events": "none"}],
                                  "body": [{"position": "relative"}, {"z-index": "1"}, {"align-self": "center"}, {"justify-self": "center"},
                                           {"text-align": "center"}, {"padding": "0 32px"}, {"white-space": "normal"}]}},
            "extra_styles": ANN_CSS}
    live = {"type": "picture-entity", "entity": "camera.doorbell", "camera_view": "live", "show_name": False, "show_state": False,
            "tap_action": go(f"/{dash}/recordings?cam=doorbell"),   # the camera opens its own live page
            "card_mod": {"style": {".": "ha-card { height: 100vh !important; aspect-ratio: 3 / 4; width: auto !important; border-radius: 0 !important; border: 0 !important;"
                                  " box-shadow: none !important; background: #000 !important; overflow: hidden !important; --video-max-height: 100vh; }"
                                  " hui-image, #image, img, video { height: 100vh !important; width: 100% !important; object-fit: cover !important; }",
                                  "hui-image $": "div#wrapper, div { height: 100vh !important; padding: 0 !important; } img, video, ha-camera-stream { height: 100vh !important; width: 100% !important; object-fit: cover !important; }",
                                  "hui-image $ ha-camera-stream $ ha-web-rtc-player $": "video { max-height: 100vh !important; height: 100vh !important; object-fit: cover !important; }"}}}
    off = {"type": "custom:button-card", "name": "Camera offline", "icon": "mdi:video-off", "tap_action": home,
           "styles": {"card": [{"height": "100vh"}, {"aspect-ratio": "3 / 4"}, {"border-radius": "0"}, {"border": "none"}, {"background": "#000"}, {"color": "#fff"}],
                      "icon": [{"width": "64px"}, {"color": "#f59e0b"}], "name": [{"font-size": "24px"}, {"font-weight": "800"}]}}
    bad = [{"condition": "state", "entity": "camera.doorbell", "state": s} for s in ("unavailable", "unknown")]
    cam = stack([{"type": "conditional", "conditions": [{"condition": "state", "entity": "camera.doorbell", "state_not": s} for s in ("unavailable", "unknown")], "card": live},
                 {"type": "conditional", "conditions": [{"condition": "or", "conditions": bad}], "card": off}])
    row = {"type": "custom:layout-card", "layout_type": "custom:grid-layout",
           "layout": {"grid-template-columns": "1fr auto", "grid-template-rows": "100vh", "margin": "0", "padding": "0", "grid-gap": "0"},
           "cards": [text, cam]}
    return {"title": "Doorbell", "path": "doorbell", "type": "panel", "subview": True, "theme": "Lamplight",
            "background": "#0f1a40", "cards": [row]}


def back_head(title, path, label=None):
    """Slim page header: back chevron + title (doorbell page, All recordings)."""
    h = {"type": "custom:button-card", "name": title, "icon": "mdi:chevron-left", "show_label": label is not None,
         "tap_action": {"action": "navigate", "navigation_path": path},
         "styles": {"grid": [{"grid-template-areas": '"i n l"'}, {"grid-template-columns": "40px 1fr auto"}],
                    "card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "6px 4px"}, {"height": "52px"}],
                    "icon": [{"width": "30px"}, {"color": "#fff"}],
                    "name": [{"justify-self": "start"}, {"font-size": "22px"}, {"font-weight": "800"}, {"color": "#fff"}]}}
    if label is not None:
        h["label"] = label
    return h


def doorbell_phone_view(dash):
    """Phone doorbell page (opens from the ring notification): slim header, live video sized to the screen,
    big Talk / Sound / End buttons from the camera card's own call mode (go2rtc WebRTC two-way audio)."""
    head = back_head("Front gate", f"/{dash}/security", J("return 'Live';"))   # back goes to Security, not Home
    head["styles"] = {"grid": [{"grid-template-areas": '"i n l"'}, {"grid-template-columns": "40px 1fr auto"}],
                       "card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "6px 4px"},
                                {"height": "52px"}],
                       "icon": [{"width": "30px"}, {"color": "#fff"}],
                       "name": [{"justify-self": "start"}, {"font-size": "22px"}, {"font-weight": "800"}, {"color": "#fff"}],
                       "label": [{"font-size": "13px"}, {"font-weight": "800"}, {"color": "#fff"}, {"background": "#ef4444"},
                                 {"padding": "4px 10px"}, {"border-radius": "999px"}, {"letter-spacing": ".04em"}]}
    cam = {"type": "custom:advanced-camera-card",
           "cameras": [{"camera_entity": "camera.doorbell", "live_provider": "go2rtc", "go2rtc": {"modes": ["webrtc"]}}],
           "dimensions": {"aspect_ratio_mode": "unconstrained", "height": "calc(100dvh - 96px)"},
           "status_bar": {"style": "none"},
           "live": {"preload": True, "auto_unmute": ["selected", "visible", "microphone", "call"],
                    "microphone": {"auto_unmute": ["call"]},
                    "controls": {"builtin": False, "thumbnails": {"mode": "none"}, "next_previous": {"style": "none"},
                                 "ptz": {"mode": "off"},
                                 "call": {"button_size": 64, "lock": False, "ringtone": {"type": "none"}}}},
           "menu": {"style": "outside", "position": "bottom", "button_size": 72, "auto_hide": [],
                    "buttons": {b: {"enabled": False} for b in ("camera_ui", "cameras", "clips", "display_mode", "download",
                                "expand", "folders", "fullscreen", "gallery", "image", "info", "iris", "live", "media_player",
                                "microphone", "pip", "play", "ptz_controls", "ptz_home", "recordings", "reviews", "screenshot",
                                "set_review", "snapshots", "substreams", "timeline")}
                    | {"call": {"enabled": True, "icon": "mdi:phone", "priority": 90},
                       "mute": {"enabled": True, "priority": 80, "unavailable": "inert"}}},
           "card_mod": {"style": {
               ".": ("ha-card { border: 0 !important; border-radius: 22px !important; overflow: hidden; background: #000 !important;"
                     " --card-background-color: #000; --ha-card-background: #000; --primary-background-color: #000; --secondary-background-color: #000;"
                     " --advanced-camera-card-menu-button-background: rgba(255,255,255,.12);"
                     " --advanced-camera-card-menu-button-inactive-color: #fff; --advanced-camera-card-menu-button-active-color: #34d399;"
                     " --advanced-camera-card-call-controls-button-size: 72px; }"),
               "advanced-camera-card-menu $": ":host { background: #000 !important; } div.matching, div.opposing { justify-content: center !important; gap: 36px; padding: 14px 0 10px; }"}}}
    body = stack([head, cam])
    body["card_mod"] = {"style": ":host { display: block; max-width: 720px; margin: 0 auto; padding: 0 10px; box-sizing: border-box; height: 100dvh; overflow: hidden;"
                                 " --card-background-color: #000; --ha-card-background: #000; }"}
    return {"title": "Doorbell", "path": "doorbell", "type": "panel", "subview": True, "theme": "Lamplight",
            "background": "#0b1020", "cards": [body]}


def recordings_view(dash, talk=True):
    """Full-screen Frigate replay (custom:camera-replay, same as the old tablet panel); its Home button returns to Security."""
    return {"title": "Recordings", "path": "recordings", "type": "panel", "subview": True, 
            "cards": [{"type": "custom:camera-replay", "home": f"/{dash}/security", "cameras": [{"id": p, "name": n} for _, n, p in CAMERAS if p in REPLAY_CAMS],
                       **({"talk": f"/{dash}/doorbell", "talk_cam": "doorbell"} if talk else {})}]}




RECENT_OBJS = ["person", "car", "dog", "cat"]


def recent_card(dash, n=8):
    """Latest Frigate detections (snapshot + time), newest first; tap opens Recordings at that moment."""
    items = json.dumps([[p, name, o] for _, name, p in CAMERAS for o in RECENT_OBJS])
    body = ("const ev = " + items + ".map(([p, cam, o]) => { const s = states['sensor.' + p + '_' + o + '_last_seen'], im = states['image.' + p + '_' + o];"
            " const t = s ? Date.parse(s.state) : NaN; const id = s && s.attributes.event_id; return {p, cam, o, t, pic: id ? '/api/frigate/notifications/' + id + '/snapshot.jpg?bbox=1' : im && im.attributes.entity_picture}; })"
            ".filter(e => e.t > 0 && e.pic).sort((a, b) => b.t - a.t).slice(0, " + str(n) + ");"
            " const ago = t => { const m = (Date.now() - t) / 60000; return m < 1 ? 'just now' : m < 60 ? Math.round(m) + ' min ago' : m < 1440 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' d ago'; };"
            " const hm = t => new Date(t).toLocaleTimeString('en-US', {hour: 'numeric', minute: '2-digit'});"
            " if (!ev.length) return `<div style='color:{{muted}};font-weight:700;padding:8px 4px'>Nothing seen yet.</div>`;"
            " return `<div style='display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px'>` + ev.map(e => `<div onpointerup=\"history.pushState(null,'','/" + dash + "/recordings?cam=${e.p}&t=${Math.round(e.t / 1000)}');window.dispatchEvent(new CustomEvent('location-changed'))\""
            " style='pointer-events:auto;cursor:pointer;position:relative;height:120px;border-radius:16px;overflow:hidden;border:1px solid var(--ll-line);"
            "background:#0b1220 url(${e.pic}) center/cover'><div style='position:absolute;inset:0;background:linear-gradient(0deg,rgba(5,10,25,.9),transparent 60%)'></div>"
            "<div style='position:absolute;left:10px;right:8px;bottom:8px;font-size:12px;line-height:16px;text-align:left'><b style='color:#fff;text-transform:capitalize;font-size:13px'>${e.o}</b>"
            " <span style='color:#c7d2fe'>· ${e.cam}</span><br><span style='color:{{amber}};font-weight:800'>${ago(e.t)}</span> <span style='color:#c7d2fe'>${hm(e.t)}</span></div></div>`).join('') + `</div>`;")
    trig = [f"sensor.{p}_{o}_last_seen" for _, _, p in CAMERAS for o in RECENT_OBJS] + [E["CLOCK"]]
    return html(body, trig, pad="0", extra=[{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}])


def recordings_tile(dash):
    return tile("Recordings", "mdi:play-box-multiple", "pink", "return 'Watch recordings';",
                "return 'Scrub back, jump to motion';", [], nav_to(f"/{dash}/recordings"))


REPLAY_CAMS = ("doorbell", "front_door")   # cameras Frigate records: they get a button on the replay page and open it from Security


def security_cards(cols, dash):
    seen = tile("At the gate now", "mdi:account-eye-outline", "sky",
                GATE_JS + " return gate || 'Nobody';",
                "return 'Seen right now by the gate camera';", GATE_IDS)
    if cols == 1:
        # Phone: Entrance as one row of two small panels, front gate full width,
        # every other camera in a 2-column grid (scales to 6+ cameras). Order: Recent, Entrance, Cameras.
        gate = gate_card()
        gate["label"] = "Tap for controls"
        gate["styles"] = {}
        seen["label"] = J("return 'Gate camera';")
        hero, rest = CAMERAS[0], CAMERAS[1:]
        open_cam = lambda p: nav_to(f"/{dash}/recordings?cam={p}") if p in REPLAY_CAMS else None   # same live/replay page for every camera
        big = cam_tile(*hero, tap=open_cam(hero[2]))
        small = [cam_tile(e, n, p, tap=open_cam(p)) for e, n, p in rest]
        return ([sec("Recent", f"/{dash}/recordings", "Recordings"), recent_card(dash, 6)]   # Recent first = the day at a glance
                + [sec("Entrance"), grid([gate, seen], 2), sec("Cameras"), big, grid(small, 2)])
    cams = [cam_tile(e, n, p) for e, n, p in CAMERAS]
    return [{"type": "custom:layout-card", "layout_type": "custom:grid-layout",
             "layout": {"grid-template-columns": "minmax(0, 1fr) minmax(0, 2fr)", "grid-gap": "18px", "margin": "0", "padding": "0"},
             "cards": [stack([sec("Entrance"), gate_card(), seen, recordings_tile(dash)]), stack([sec("Recent", f"/{dash}/recordings", "Recordings"), recent_card(dash), sec("Cameras"), grid(cams, 2)])]}]


# ---------------------------------------------------------------- energy
KW = "const kw = (w) => { w = Number(w); if (isNaN(w)) return '—'; return Math.abs(w) >= 1000 ? (w / 1000).toFixed(1) + ' kW' : Math.round(w) + ' W'; }; const st = (i) => states[i] ? states[i].state : ''; "


TODAY_E = {"PVD": "sensor.solar_inverter_pv_today_energy_generation", "BUY": "sensor.solar_inverter_today_energy_imported_from_grid",
           "SELL": "sensor.solar_inverter_today_energy_fed_into_grid", "BOUT": "sensor.solar_inverter_today_battery_discharge_energy"}
KWH = "const kwh = id => { const n = Number((states[id] || {}).state); return isNaN(n) ? '–' : (n < 0.05 ? '0' : n < 10 ? n.toFixed(1) : Math.round(n)) + ' kWh'; }; "


def energy_tiles():
    """Live value on top, today's total below."""
    t = TODAY_E
    fit = "const fit = x => `<span style='font-size:clamp(10.5px, 3.1vw, 12px);white-space:nowrap'>${x}</span>`; "   # one line on a narrow phone
    today = lambda id_: KWH + fit + f"return fit('Today ' + kwh('{id_}'));"
    small = "const small = (x, c) => `<span style='font-size:clamp(9px, 2.6vw, 11px);letter-spacing:0;line-height:1;font-weight:700;margin-left:clamp(3px, .9vw, 6px);${c ? `color:color-mix(in srgb, ${c}, {{ink}})` : ''}'>${x}</span>`; "
    tiles = [
        tile("Solar", "mdi:solar-power-variant", "amber", KW + "return kw(st('{{PV}}'));", today(t["PVD"]), [E["PV"], t["PVD"]]),
        tile("Battery", "mdi:home-battery", "green",   # green ▲ charging (yellow-green, so it differs from the %), red ▼ in use
             KW + small + "const c = Number(st('{{BCHG}}')), d = Number(st('{{BDIS}}')); return Math.round(Number(st('{{SOC}}'))) + '%' + (c > 30 ? small(`<span style='font-size:.75em'>▲</span>` + kw(c).replace(' ', ''), '#84cc16 70%') : d > 30 ? small(`<span style='font-size:.75em'>▼</span>` + kw(d).replace(' ', ''), '{{live}} 88%') : '');",
             today(t["BOUT"]), [E["SOC"], E["BCHG"], E["BDIS"], t["BOUT"]]),
        tile("House", "mdi:home-lightning-bolt", "orange", KW + "return kw(st('{{LOAD}}'));", today(E["TODAY"]), [E["LOAD"], E["TODAY"]]),
        tile("Grid", "mdi:transmission-tower", "violet",
             KW + small + "const g = Number(st('{{GRID}}')); return Math.abs(g) < 30 ? '0 W' : kw(Math.abs(g)) + small(g > 0 ? 'Buying' : 'Selling');",
             KWH + fit + f"const n = id => Number((states[id] || {{}}).state) || 0; return n('{t['SELL']}') > n('{t['BUY']}') ? fit('Sold ' + kwh('{t['SELL']}')) : fit('Today ' + kwh('{t['BUY']}'));",
             [E["GRID"], t["BUY"], t["SELL"]]),
    ]
    for c, hue in zip(tiles, ("amber", "green", "orange", "violet")):   # live value in its icon's colour; mixed with ink so it reads on day and night
        c["styles"] = {"name": [{"color": f"color-mix(in srgb, {v(hue)} 65%, {v('ink')})"}]}
    return tiles


# What the house says about its own power: one line, worst news first. Used by the tablet bubble and the phone strip.
VOLT = "sensor.solar_inverter_a_phase_voltage"   # grid side of the inverter
HOURS = "sensor.battery_hours_left"
RUNS_OUT = "sensor.battery_runs_out"   # time the battery reaches 25% tonight
SAY_IDS = [E["SOC"], E["PV"], E["BCHG"], E["GRID"], VOLT, HOURS, RUNS_OUT, "sun.sun", E["WEATHER"], E["CLOCK"]]
SAY_JS = """
const num = i => { const n = Number((states[i] || {}).state); return isNaN(n) ? null : n; };
const soc = num('{{SOC}}'), pv = num('{{PV}}') || 0, grid = num('{{GRID}}') || 0, volt = num('__VOLT__'), hrs = num('__HOURS__');
const up = states['sun.sun'] ? Number(states['sun.sun'].attributes.elevation) : -10, hour = new Date().getHours();
const wet = ['rainy','pouring','lightning','lightning-rainy'].includes((states['{{WEATHER}}'] || {}).state);
const pct = Math.round(soc) + '%';
const out = states['__OUT__'] ? new Date(states['__OUT__'].state) : null;   // unknown = lasts until the sun takes over
const say = soc === null ? ''   // plain lines + one emoji, no jokes
  : volt !== null && volt < 100 ? `⚠️ Brownout. Battery ${pct}` + (hrs !== null ? `, about ${Math.round(hrs)} h left` : '')
  : up > 12 && soc >= 98 && !wet ? '☀️ Battery full. Free solar power now'
  : up > 0 && soc >= 98 ? '🔋 Battery full'
  : up > 0 && pv > 1500 ? (num('{{BCHG}}') > 100 ? '⚡ Solar is charging the battery' : '☀️ Running on solar')
  : up > 12 ? '☁️ Low solar right now'
  : up > 0 ? (hour < 12 ? '🌅 Solar starts soon' : '🌇 Solar is done for today')
  : grid > 100 ? '🔌 Using grid power'
  : out && !isNaN(out) ? `🪫 Battery may run out around ${out.toLocaleTimeString('en-US', {hour: 'numeric'})}. Save power`
  : '🌙 Running on battery';
""".replace("__VOLT__", VOLT).replace("__HOURS__", HOURS).replace("__OUT__", RUNS_OUT)


def house_bubble(dash):
    """Speech bubble in the sky of the tablet's house picture. Tap = Energy page."""
    return {"type": "custom:button-card", "entity": E["SOC"], "show_name": False, "show_icon": False, "show_state": False, "show_label": False,
            "tap_action": nav_to(f"/{dash}/energy"), "triggers_update": SAY_IDS,
            "style": {"right": "2.5%", "top": "6%", "transform": "none"},
            "styles": {"card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "0"}, {"overflow": "visible"}, {"width": "max-content"}]},
            "custom_fields": {"say": J(SAY_JS + """return say ? `<div style="position:relative;box-sizing:border-box;width:128px;white-space:normal;text-align:left;padding:9px 12px;border-radius:13px;background:rgba(12,17,30,.92);border:1px solid #ffc94d66;color:#fff;font-family:Manrope,sans-serif;font-size:13px;line-height:1.35;font-weight:700;box-shadow:0 4px 18px #ffc94d22">${say}</div>` : '';""")}}


def energy_strip(dash):
    """One thin line: solar now · battery · house use · grid (same order as the Energy page). Tap = Energy page."""
    c = _energy_strip(dash)
    c["styles"]["custom_fields"] = {"body": [{"width": "100%"}, {"justify-self": "stretch"}]}
    return c


def _energy_strip(dash):
    return html(KW + "const line = (() => { " + SAY_JS + " return say; })();"
                " const pv = Number(st('{{PV}}')), g = Number(st('{{GRID}}')), soc = Math.round(Number(st('{{SOC}}')));"
                " const k = w => kw(w).replace(' ', ''), word = x => `<span style='font-size:.75em;font-weight:700'>${x}</span>`;"
                " const item = (icon, c, txt) => `<span style='display:inline-flex;align-items:center;gap:clamp(2px, 1vw, 5px);white-space:nowrap'><ha-icon icon='${icon}' style='flex:none;width:clamp(14px, 4.3vw, 18px);--mdc-icon-size:clamp(14px, 4.3vw, 18px);color:${c}'></ha-icon>${txt}</span>`;"
                " return `<div style='display:flex;align-items:center;gap:8px;width:100%'><div style='flex:1;min-width:0'><div style='display:flex;align-items:center;justify-content:space-between;gap:4px;font-size:clamp(11px, 3.2vw, 14px);font-weight:800'>`"
                " + item('mdi:solar-power-variant', '{{amber}}', k(pv)) + item('mdi:home-battery', '{{green}}', soc + '%')"
                " + item('mdi:home-lightning-bolt', '{{orange}}', k(st('{{LOAD}}')))"
                " + item('mdi:transmission-tower', '{{violet}}', Math.abs(g) < 30 ? '0W' : word(g > 0 ? 'Buying' : 'Selling') + k(Math.abs(g)))"
                " + `</div>`"
                " + (line ? `<div style='font-size:14px;font-weight:700;margin-top:8px;text-align:left;white-space:normal'>${line}</div>` : '')"
                " + `</div><ha-icon icon='mdi:chevron-right' style='flex:none;width:28px;height:28px;--mdc-icon-size:28px;margin:0 -8px 0 0;color:{{muted}}'></ha-icon></div>`;",
                SAY_IDS + [E["LOAD"]], tap=nav_to(f"/{dash}/energy"),
                extra=[{"min-height": "52px"}, {"padding": "12px 16px"}, {"border-radius": "18px"}])


def graph(name, ents, hours=24):
    return {"type": "custom:mini-graph-card", "hours_to_show": hours, "points_per_hour": 4,
            "line_width": 3, "animate": False, "show": {"fill": "fade", "legend": True, "icon": False, "state": False, "name": False},
            "entities": ents,
            "card_mod": {"style": "ha-card { background: " + T['surface'] + "; border: 1px solid " + T['line'] + ";"
                                  " border-radius: 22px; font-family: " + FONT + "; }"
                                  " .header .name, .header .name > span { letter-spacing: normal !important; font-size: 16px !important; font-weight: 800 !important; opacity: 1 !important; text-transform: none !important; }"}}


SOLIS = "sensor.solar_inverter_"


def hist(hours, ents):
    """Native HA history chart: time axis + hover details."""
    return {"type": "history-graph", "hours_to_show": hours, "entities": ents,
            "card_mod": {"style": "ha-card { border-radius: 22px; }"}}


def energy_cards(cols, dash="ll-tablet"):
    # one bar per hour, layers = where the house's power came from (www/lamplight/ll-power-card.js)
    power = {"type": "custom:ll-power-card", "hours": 24,
             "entities": {"solar": E["PV"], "house": E["LOAD"], "grid": E["GRID"], "battery": SOLIS + "battery_power_net"}}
    soc = hist(24, [{"entity": E["SOC"], "name": "Battery", "color": T["green"]}])
    kwh = [{"entity": SOLIS + "pv_total_energy_generation", "name": "Solar made", "color": T["amber"], "icon": "mdi:solar-power-variant"},
           {"entity": SOLIS + "total_energy_consumption", "name": "House used", "color": T["orange"], "icon": "mdi:home-lightning-bolt"},
           {"entity": SOLIS + "total_energy_imported_from_grid", "name": "Bought from grid", "color": T["violet"], "icon": "mdi:transmission-tower", "total": True}]
    days = stack([{"type": "custom:ll-energy-days", "days": 14, "entities": kwh},   # www/lamplight/ll-energy-days.js: average, total, peak, lowest
                  {"type": "statistics-graph", "chart_type": "bar", "period": "day", "days_to_show": 14, "stat_types": ["change"],
                   "entities": [{k: e[k] for k in ("entity", "name", "color")} for e in kwh],
                   "card_mod": {"style": "ha-card { border-radius: 22px; }"}}])
    num = lambda id_, unit, dec=0: f"const n = Number((states['{id_}'] || {{}}).state); return isNaN(n) ? '–' : n.toFixed({dec}) + '{unit}';"
    health = [
        tile("Battery health", "mdi:battery-heart-variant", "green", num(SOLIS + "battery_soh", "%"), "return 'Capacity left';", [SOLIS + "battery_soh"], {"action": "more-info", "entity": SOLIS + "battery_soh"}),
        tile("Inverter", "mdi:thermometer", "orange", num(SOLIS + "temperature", "°C"), "return (states['" + SOLIS + "status_string'] || {}).state || '';",
             [SOLIS + "temperature", SOLIS + "status_string"], {"action": "more-info", "entity": SOLIS + "temperature"}),
        tile("Solar so far", "mdi:solar-power-variant", "amber", num(SOLIS + "pv_total_energy_generation", " kWh"), "return 'Since install';",
             [SOLIS + "pv_total_energy_generation"], {"action": "more-info", "entity": SOLIS + "pv_total_energy_generation"}),
        tile("Grid so far", "mdi:transmission-tower", "violet", num(SOLIS + "total_energy_imported_from_grid", " kWh"), "return 'Bought since install';",
             [SOLIS + "total_energy_imported_from_grid"], {"action": "more-info", "entity": SOLIS + "total_energy_imported_from_grid"}),
    ]
    SM, BK = "sensor.system_monitor_", "sensor.backup_last_successful_automatic_backup"
    n_ = lambda id_: f"Number((states['{id_}'] || {{}}).state)"
    UG = "sensor.home_server_"
    UG_OK = [UG + "server_status", UG + "pool_1_status", UG + "pool_1_volume_1_health", UG + "pool_1_disk_1_status", UG + "pool_1_disk_2_status"]
    UG_IDS = UG_OK + [UG + "pool_1_volume_1_used_size_raw", UG + "pool_1_volume_1_total_size_raw", UG + "pool_1_volume_1_available_size_raw", UG + "cpu_temperature"]
    NAS = ("const g = id => (states['" + UG + "' + id] || {}).state; const used = Number(g('pool_1_volume_1_used_size_raw')), tot = Number(g('pool_1_volume_1_total_size_raw')),"
           " free = Number(g('pool_1_volume_1_available_size_raw')), tmp = Number(g('cpu_temperature')); const vol = tot ? used / tot * 100 : NaN;"
           " const bad = " + str(UG_OK) + ".some(id => { const v = (states[id] || {}).state; return v && v !== 'Normal'; });")
    WHEN = ("const v = (states['" + BK + "'] || {}).state; const d = new Date(v); if (!v || isNaN(d)) return '–';"
            " const day = new Date(); day.setHours(0, 0, 0, 0); const t = d.toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'});"
            " return d >= day ? 'Today' : d >= day - 864e5 ? 'Yesterday' : d.toLocaleDateString([], {month: 'short', day: 'numeric'});")
    system = [
        tile("Home Assistant", "mdi:home-assistant", "sky", f"const n = {n_(SM + 'processor_use')}; return isNaN(n) ? '–' : 'CPU ' + n.toFixed(0) + '%';",
             f"const t = {n_(SM + 'processor_temperature')}, m = {n_(SM + 'memory_usage')}; return (isNaN(t) ? '' : t.toFixed(0) + '°C · ') + (isNaN(m) ? '' : 'Memory ' + m.toFixed(0) + '%');",
             [SM + "processor_use", SM + "processor_temperature", SM + "memory_usage"], {"action": "more-info", "entity": SM + "processor_use"}),
        tile("HA storage", "mdi:harddisk", "indigo", f"const n = {n_(SM + 'disk_usage')}; return isNaN(n) ? '–' : n.toFixed(0) + '% used';",
             f"const f = {n_(SM + 'disk_free')}; return isNaN(f) ? '' : f.toFixed(1) + ' GB free' + (f < 5 ? ' · almost full' : '');",
             [SM + "disk_usage", SM + "disk_free"], {"action": "more-info", "entity": SM + "disk_usage"}),
        tile("Backup", "mdi:cloud-check-outline", "green", WHEN,
             "const v = (states['" + BK + "'] || {}).state, d = new Date(v), t = v && !isNaN(d) ? d.toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'}) : ''; const s = (states['sensor.backup_last_successful_automatic_backup_size'] || {}).state; return [t, s && !isNaN(s) ? Math.round(s) + ' MB' : ''].filter(Boolean).join(' · ');",
             [BK, "sensor.backup_last_successful_automatic_backup_size", "sensor.lamplight_clock"], {"action": "more-info", "entity": BK}),
        tile("NAS", "mdi:nas", "violet", NAS + " return isNaN(vol) ? '–' : vol.toFixed(0) + '% used';",
             NAS + " if (isNaN(vol)) return 'Not connected'; if (bad) return 'Check drives'; return [(free / 1099511627776).toFixed(1) + ' TB free', isNaN(tmp) ? '' : tmp.toFixed(0) + '°C'].filter(Boolean).join(' · ');",
             UG_IDS, {"action": "more-info", "entity": UG + "server_status"}),
    ]
    head = [sec("Right now"), grid(energy_tiles(), 2 if cols == 1 else 4)]
    if cols == 1:
        return head + [sec("Power · last 24 hours"), power, sec("Battery · last 24 hours"), soc,
                       sec("Last 14 days"), days, sec("System"), grid(health, 2), sec("Home Assistant & NAS"), grid(system, 2)]
    return head + [grid([stack([sec("Power · last 24 hours"), power]), stack([sec("Battery · last 24 hours"), soc])], 2),
                   sec("Last 14 days"), days, sec("System"), grid(health, 4), sec("Home Assistant & NAS"), grid(system, 4)]


# ---------------------------------------------------------------- glance, controls, alerts, climate
def leave_tile(dash):
    """Door tablet: what is still on before you head out."""
    return tile("Before you go", "mdi:exit-run", "orange",
                "const n = Number((states['{{LIGHTS_ON}}'] || {}).state) || 0, ac = ['{{AC}}', 'climate.master_bedroom_ac'].map(e => (states[e] || {}).state), g = (states['{{LOCK}}'] || {}).state, d = (states['sensor.front_door_lock'] || {}).state;"
                " const left = [n ? `${n} light${n > 1 ? 's' : ''}` : '', ac.some(x => ['cool','dry','fan_only','heat','heat_cool','auto'].includes(x)) ? 'AC' : '', g === 'unlocked' ? 'Gate open' : '', d === 'Open' ? 'Door open' : ['Unlocked', 'Closed'].includes(d) ? 'Door unlocked' : ''].filter(Boolean);"
                " const on = n + (left.includes('AC') ? 1 : 0); return on ? on + ' on' : left[0] || 'All set';",
                "const n = Number((states['{{LIGHTS_ON}}'] || {}).state) || 0, ac = ['{{AC}}', 'climate.master_bedroom_ac'].map(e => (states[e] || {}).state), g = (states['{{LOCK}}'] || {}).state, d = (states['sensor.front_door_lock'] || {}).state;"
                " const left = [n ? `${n} light${n > 1 ? 's' : ''}` : '', ac.some(x => ['cool','dry','fan_only','heat','heat_cool','auto'].includes(x)) ? 'AC' : '', g === 'unlocked' ? 'Gate open' : '', d === 'Open' ? 'Door open' : ['Unlocked', 'Closed'].includes(d) ? 'Door unlocked' : ''].filter(Boolean);"
                " return left.length ? left.join(' · ') : 'Safe to head out';",
                [E["LIGHTS_ON"], E["AC"], MASTER_AC, E["LOCK"], "sensor.front_door_lock"], nav_to(f"/{dash}/leave"))


RAIN_JS = WX + " const wet = h => (h.precipitation || 0) >= 0.2 || ['rainy', 'pouring', 'lightning-rainy'].includes(h.condition); const H = hourly.filter(h => new Date(h.datetime) > Date.now() - 3600000).slice(0, 12); const now = H.length && wet(H[0]); const dry = H.find(h => !wet(h)), next = H.find(wet);"


def rain_tile(dash):
    """Door tablet: do I need an umbrella?"""
    return tile("Next rain", "mdi:umbrella", "sky",
                RAIN_JS + " return now ? 'Rain now' : next ? 'Rain ' + hf(new Date(next.datetime)) : 'Dry today';",
                RAIN_JS + " return now ? (dry ? 'Dry around ' + hf(new Date(dry.datetime)) : 'Bring an umbrella') : next ? 'Bring an umbrella' : 'No umbrella needed';",
                [E["WEATHER"], E["FC"], E["CLOCK"]], nav_to(f"/{dash}/weather"))


def glance_tiles(dash, energy=True, door=False):
    tiles = [
        tile("Security", "mdi:shield-home", "ok", "const s = states['{{LOCK}}']; const w = {locked: 'Gate locked', unlocked: 'Gate unlocked', locking: 'Locking…', unlocking: 'Unlocking…', open: 'Gate open', jammed: 'Gate jammed'};"
             " const d = (states['sensor.front_door_lock'] || {}).state;"   # front door from the lock's events (packages/lamplight_templates.yaml)
             " if (s && s.state !== 'locked') return w[s.state] || 'Gate status unknown';"
             " return d === 'Open' ? 'Door open' : (d === 'Unlocked' || d === 'Closed') ? 'Door unlocked' : s ? (d === 'Locked' ? 'All locked' : 'Gate locked') : 'Gate status unknown';",
             "const m = ['doorbell','front_door','living_room'].filter(p => states['binary_sensor.' + p + '_motion'] && states['binary_sensor.' + p + '_motion'].state === 'on').length; return m ? `Motion on ${m} camera${m > 1 ? 's' : ''}` : 'All quiet';",
             [E["LOCK"], "sensor.front_door_lock"] + [f"binary_sensor.{p}_motion" for _, _, p in CAMERAS], nav_to(f"/{dash}/security")),
        tile("Alex's room", J("const m = states['{{AC}}']; return ({dry: 'mdi:water-percent', fan_only: 'mdi:fan'})[m && m.state] || 'mdi:snowflake';"), "sky", "const m = states['{{AC}}']; return m && ['cool','dry','fan_only','heat','heat_cool','auto'].includes(m.state) ? Math.round(Number(((states['{{AC}}'] || {}).attributes || {}).temperature) || 0) + '° ' + (m.state === 'cool' ? 'cooling' : m.state.replace('_only', '')) : (m && m.state === 'unavailable' ? 'AC remote offline' : 'AC off');",
             "const s = states['{{AC}}']; return s && s.attributes.fan_mode ? 'Fan ' + s.attributes.fan_mode : '';",
             [E["AC"]], nav_to(f"/{dash}/room-alex")),
        tile("Power now", "mdi:flash", "orange", KW + "return kw(st('{{LOAD}}'));",
             "const t = states['{{TODAY}}']; return t ? `Today ${Math.round(Number(t.state))} kWh` : '';", [E["LOAD"], E["TODAY"]], nav_to(f"/{dash}/energy")),
        tile("Battery", "mdi:home-battery", "green", "return Math.round(Number(states['{{SOC}}'].state)) + '%';",
             KW + "const c = Number(st('{{BCHG}}')), d = Number(st('{{BDIS}}')); return c > 30 ? 'Charging' : d > 30 ? 'In use' : 'Resting';",
             [E["SOC"], E["BCHG"], E["BDIS"]], nav_to(f"/{dash}/energy")),
        tile("Vacuum", "mdi:robot-vacuum", "violet", "const s = states['{{VAC}}'] ? states['{{VAC}}'].state : ''; return {docked: 'Docked', cleaning: 'Cleaning', returning: 'Heading home', error: 'Needs help', paused: 'Paused'}[s] || s;",
             "return 'Battery ' + Math.round(Number((states['{{VBAT}}'] || {}).state) || 0) + '%';", [E["VAC"], E["VBAT"]], nav_to(f"/{dash}/vacuum")),
        tile("Lights", "mdi:lightbulb-group", "lamp", "const n = Number((states['{{LIGHTS_ON}}'] || {}).state) || 0; return n ? `${n} on inside` : 'All off';",
             "const o = Number((states['{{LIGHTS_OUT}}'] || {}).state) || 0; return o ? `${o} on outside` : 'Outside off';", [E["LIGHTS_ON"], E["LIGHTS_OUT"]], nav_to(f"/{dash}/rooms")),
        tile("Cameras", "mdi:cctv", "pink", "const n = ['camera.doorbell','camera.front_door','camera.living_room'].filter(c => states[c] && states[c].state !== 'unavailable').length; return n === 3 ? 'All working' : `${n} of 3 working`;",
             GATE_JS + " return gateOff ? gate : gate ? gate + ' at the gate' : 'Nobody at the gate';",
             [c[0] for c in CAMERAS] + GATE_IDS, nav_to(f"/{dash}/security")),
        tile("Home server", "mdi:server", "indigo", "const u = Object.keys(states).filter(k => k.startsWith('update.') && states[k].state === 'on').length; return u ? `${u} update${u > 1 ? 's' : ''}` : 'Up to date';",
             "const b = states['{{BACKUP_NEXT}}']; if (!b) return ''; const h = Math.round((new Date(b.state) - Date.now()) / 3600000); return h > 0 ? `Backup in ${h} h` : 'Backup soon';",
             [E["BACKUP_NEXT"], E["CLOCK"]], tap=nav_to("/config/updates")),
    ]
    if door:
        swap = {"Alex's room": leave_tile(dash), "Home server": rain_tile(dash)}
        tiles = [swap.get(t["variables"]["cap"], t) for t in tiles]
        tiles.sort(key=lambda t: t["variables"]["cap"] != "Next rain")   # rain first, right under the weather picture
    return tiles if energy else [t for t in tiles if t["variables"]["cap"] not in ("Power now", "Battery")]


def climate_alex(ac=None):
    """AC box: www/lamplight/ll-ac-card.js. + and - send one command after the last tap; hold the middle = all controls."""
    ac = ac or E["AC"]
    return {"type": "custom:ll-ac-card", "entity": ac, "name": "Master bedroom" if ac == MASTER_AC else "Alex's room"}


# ---------------------------------------------------------------- navigation
NAV = {  # path: (name, icon, hue)
    "home": ("Home", "mdi:home-variant", "indigo"), "security": ("Security", "mdi:shield-home-outline", "green"),
    "vacuum": ("Vacuum", "mdi:robot-vacuum", "violet"), "weather": ("Weather", "mdi:weather-partly-cloudy", "sky"),
    "energy": ("Energy", "mdi:lightning-bolt-outline", "amber"), "rooms": ("Lights", "mdi:lightbulb-group-outline", "orange"),
    "family": ("Family", "mdi:account-group-outline", "pink"), "cameras": ("Cameras", "mdi:cctv", "pink"),
}
NAV_SETS = {"tablet": ["home", "security", "vacuum", "weather", "energy", "rooms", "family"],
            "family": ["home", "security", "vacuum", "weather", "family"],   # same order as the tablet
            "phone": ["home", "security", "vacuum", "weather", "rooms"]}


def nav(dash, kind, cur):
    tpl = "ll_tab" if kind == "tablet" else "ll_navb"
    cards = [bc(tpl, name=NAV[p][0] if p != "security" or kind == "tablet" else "Cameras", icon=NAV[p][1],
                variables={"path": f"/{dash}/{p}", "cur": p == cur, "hue": T[NAV[p][2]]}) for p in NAV_SETS[kind]]
    bar = grid(cards, len(cards))
    if kind == "tablet":
        bar["card_mod"] = {"style": ":host { display: block; padding: 0; margin-top: 6px; } #root { grid-auto-rows: min-content !important; } hui-card, #root > * { height: auto !important; }"}
        return bar
    bar["card_mod"] = {"style": ":host { position: fixed; left: calc(var(--ha-sidebar-width, 0px) + 12px); right: 12px; bottom: calc(10px + env(safe-area-inset-bottom)); top: auto !important;"
                                " height: auto !important; max-height: 80px; z-index: 4; max-width: 560px; margin: 0 auto;"
                                " background: var(--ll-nav); border: 1px solid var(--ll-line); border-radius: 26px;"
                                " box-shadow: 0 14px 40px rgba(0,0,0,.45); padding: 4px 6px; backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); }"}
    return bar


# ---------------------------------------------------------------- rooms
def lights_head(name, icon, ids, hue, tap):
    """Page header of a room or scene: icon, name, how many lights are on, X."""
    head = html(ANY_ON + f" return `<div style='display:flex;align-items:center;gap:14px'><div style='width:52px;height:52px;border-radius:18px;background:linear-gradient(135deg, {T[hue]}, {T[hue]}aa);"
                f"display:flex;align-items:center;justify-content:center;box-shadow:0 8px 22px {T[hue]}55'><ha-icon icon='{icon}' style='width:28px;color:#16123a'></ha-icon></div>"
                f"<div><div style='font-size:26px;font-weight:800;letter-spacing:-.5px'>{name}</div><div style='font-size:14px;font-weight:700;color:${{on ? '{{{{lamp}}}}' : '{{{{muted}}}}'}}'>${{n}} of ${{ids.length}} light${{ids.length > 1 ? 's' : ''}} on</div></div>"
                "<ha-icon icon='mdi:close' style='margin:0 6px 0 auto;flex:none;width:26px;color:{{muted}}'></ha-icon></div>`;",
                ids, tap=tap, extra=[{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "8px 4px"}])
    head["variables"] = {"ids": json.dumps(ids)}
    return head


def room_head(key, dash, back):
    name, icon, ids, hue = ROOMS[key]
    head = lights_head(name, icon, ids, hue, back_to(back))
    allb = [btn("Lights on", "mdi:lightbulb-on", room_tap(key, "on"), "amber"), btn("Lights off", "mdi:power", room_tap(key, "off"))]
    return [head, grid(allb, 2)]


def room_views(dash, kind):
    out = []
    for key, (name, icon, ids, _) in ROOMS.items():
        parts = by_place(ids)
        if len(parts) == 1:   # all in this room
            parts = [("Lights", ids, STRIP.get(key, ""))]
        cards = room_head(key, dash, f"/{dash}/rooms")
        for title, part, strip in parts:
            cards += [sec(title), grid([light(i, strip) for i in part], 2 if kind != "tablet" else 4)]
        if key == "alex":
            room = stack(live_room_ac(("alex_bright", "alex_relax", "alex_dim", "alex_off")))
            room["card_mod"] = {"style": ":host { display: block; width: 100%; max-width: 560px; margin: 0 auto; }"}
            cards[1:2] = [room]   # the mood bar replaces Lights on / Lights off + Presets
        if key == "emma":
            cards[1:2] = [mood_bar(("emma_all", "emma_corner", "emma_dim", "emma_off"))]
        if key == "outdoor":
            cards[2:2] = [sec("Presets"), grid([scene(f"outdoor_{p}", "96px") for p in ("minimal", "welcome", "full", "off")], 2 if kind != "tablet" else 4)]
        if f"{key}_bright" in SCENES and key != "alex":   # rooms with feels: same three as the bedrooms
            cards[2:2] = [sec("Presets"), grid([scene(f"{key}_{p}", "96px") for p in ("bright", "relax", "off")], 3)]
        if kind == "tablet":
            out.append(TABLET_ONE[0](f"room-{key}", name, cards, cur="rooms"))
        else:
            out.append(phone_view(f"room-{key}", cards, dash, kind, name, subview=True))
    return out


UNUSED = ["switch.1f_dining_switch_2_right"]   # switches with nothing connected: never shown


def scene_lights(key):
    """[(title, lights)] a scene switches, read from its script, in the Rooms order."""
    on, off, day = [], [], []
    _scene_steps(SCRIPTS.get(SCENES[key][3].split(".", 1)[1], {}).get("sequence", []), on, off, day)
    order = [i for r in ROOMS.values() for i in r[2]]
    def tidy(ids, skip=()):
        ids = [i for i in dict.fromkeys(ids) if i not in UNUSED and i not in skip]
        return sorted(ids, key=lambda i: order.index(i) if i in order else len(order))
    on = tidy(on); off = tidy(off, on); day = tidy(day, on + off)
    if on:   # peeking at a scene: only what comes on
        return [("Lights", on)]
    return [(t, ids) for t, ids in (("Turns off", off), ("Turns off in the daytime", day)) if ids]


# lights of the same spot that are not a room of their own: (heading, name part to hide, lights)
Alex_OUTSIDE = ("Outside Alex's room", "Alex Outside", ["switch.1f_door_switch_5_left", "switch.1f_door_switch_5_center", "switch.alex_bedroom_window_light"])


def by_place(ids):
    """[(heading, lights, name part to hide)]: lights under the place they are in; a place with one light here goes under Others, last."""
    places = [Alex_OUTSIDE] + [(v[0], STRIP.get(k, ""), v[2]) for k, v in ROOMS.items() if k != "outdoor"]   # Night lights is a mix of places
    found = {}
    for i in ids:
        found.setdefault(next((n for n, p in enumerate(places) if i in p[2]), None), []).append(i)
    order = sorted((n for n in found if n is not None and len(found[n]) > 1), key=lambda n: (1.5 if n == 0 else n))   # outside Alex's room comes after the front porch
    rest = [i for i in ids if not any(i in found[n] for n in order)]
    return [(places[n][0], found[n], places[n][1]) for n in order] + ([("Others" if order else "Lights", rest, "")] if rest else [])


def scene_groups(key):
    """A scene's lights by place."""
    out = [(h + (" (daytime)" if "daytime" in title else ""), part, strip) for title, ids in scene_lights(key) for h, part, strip in by_place(ids)]
    return sorted(out, key=lambda g: g[0] != "Dining") if key.startswith("dinner") else out   # Dinner: dining first


def scene_presets(key, kind):
    """Presets on a scene's page, like a room. Bright = the scene itself."""
    if key == "garden":
        return [sec("Presets"), grid([scene(f"yard_{p}", "96px") for p in ("bright", "relax", "off")], 3)]
    if f"{key}_cozy" not in SCENES:
        return []
    full = scene(key, "96px")
    full.update(name="Bright", icon="mdi:brightness-7", hold_action={"action": "none"})
    full["variables"]["hue"] = T["sky"]
    return [sec("Presets"), grid([full] + [scene(f"{key}_{p}", "96px") for p in ("relax", "cozy", "off")], 2 if kind != "tablet" else 4)]


def scene_views(dash, kind):
    """One page per scene: hold the scene button to get to its lights."""
    out = []
    back = back_to(f"/{dash}/home")   # scenes are on several pages
    for key, (name, icon, hue, _) in SCENES.items():
        parts = scene_groups(key)
        cards = [lights_head(name, icon, [i for _, ids, _ in parts for i in ids], hue, back)] + scene_presets(key, kind)
        for title, ids, strip in parts:
            cards += [sec(title), grid([light(i, STRIP["fireplace"] if i in ROOMS["fireplace"][2] else strip) for i in ids], 2 if kind != "tablet" else 4)]
        if kind == "tablet":
            out.append(TABLET_ONE[0](f"scene-{key}", name, cards, cur="home"))
        else:
            out.append(phone_view(f"scene-{key}", cards, dash, kind, name, subview=True))
    return out


def leave_cards(dash, cols):
    """Before you go page: All off (asks first; tap again within 10 s to undo), the ACs, then every room by floor."""
    off = scene("alloff", sub="Every light in the house")
    off["styles"] = {"card": [{"--ll-scene-h": "76px"}, {"padding": "14px 16px"}],
                     "grid": [{"grid-template-areas": '"i n st" "i l st"'}, {"grid-template-columns": "auto 1fr auto"}, {"grid-template-rows": "1fr 1fr"}, {"column-gap": "14px"}, {"align-items": "center"}],
                     "name": [{"align-self": "end"}, {"font-size": "17px"}], "label": [{"align-self": "start"}], "custom_fields": {"st": [{"align-self": "center"}]}}
    off["tap_action"] = dict(TEMPLATES["ll_scene"]["tap_action"],
                             confirmation={"text": J(REC_JS + "return undo ? 'Turn the lights back on?' : 'Switch off all lights? Tap again within 10 s to undo.';")})
    acs = [stack([sec("Alex's room AC"), climate_alex()]), stack([sec("Master bedroom AC"), climate_alex(MASTER_AC)])]
    return [off] + (acs if cols == 1 else [grid(acs, 2)]) + rooms_view_cards(dash, 2 if cols == 1 else 4)


def room_grid(keys, dash, cols):
    """Room tiles in a fixed order (tiles never move when tapped)."""
    return grid([room_tile(k, dash) for k in keys], cols)


# Rooms page: grouped by floor, rooms next to each other in the house sit next to each other
ROOM_FLOORS = [("Outside", ["front", "outdoor", "yard"]),
               ("1st floor", ["entry", "chandelier", "fireplace", "kitchen", "dining", "alex", "christmas"]),
               ("2nd floor", ["living", "master", "emma"])]
assert sorted(k for _, ks in ROOM_FLOORS for k in ks) == sorted(ROOMS), "every room on exactly one floor"


def rooms_view_cards(dash, cols):
    out = [ROOM_HINT]
    for title, keys in ROOM_FLOORS:
        out += [sec(title), room_grid(keys, dash, cols)]
    return out


# ---------------------------------------------------------------- family
def family_cards(dash, cols):
    beds = [room_tile("alex", dash), room_tile("emma", dash)]
    for name in ("Master bedroom", "Chris's room"):
        beds.append(bc("ll_base", name=name, icon="mdi:bed-outline", label="No smart lights yet", show_label=True, tap_action={"action": "none"},
                       styles={"card": [{"height": "116px"}, {"padding": "14px 16px"}, {"opacity": ".75"}],
                               "grid": [{"grid-template-areas": '"i" "n" "l"'}, {"grid-template-rows": "1fr auto auto"}, {"row-gap": "4px"}, {"justify-items": "start"}],
                               "img_cell": [{"width": "40px"}, {"height": "40px"}, {"border-radius": "14px"}, {"background": "var(--ll-raised)"}],
                               "icon": [{"width": "22px"}, {"color": v("muted")}],
                               "name": [{"font-size": "clamp(14px, 4.1vw, 16px)"}, {"font-weight": "800"}, {"line-height": "20px"}], "label": [{"font-size": "12px"}, {"line-height": "16px"}, {"color": v("muted")}]}))
    together = [scene("dinner", sub="Everyone to the table"), scene("night", sub="Lights down for bed")]
    return [sec("Who's home"), grid([person(k) for k in PEOPLE], 5 if cols > 1 else 3), sec("Together"), grid(together, 2),
            sec("Bedrooms"), grid(beds, 4 if cols > 1 else 2)]


def mood_bar(keys, over=False):
    """My room presets in one bar: the gold part is the one that is on. over = lies on the live room picture."""
    on = TEMPLATES["ll_scene"]["custom_fields"]["st"].split("return a ?")[0].replace("[[[", "").strip() + " "   # sets a = this preset is on
    raw = lambda js: "[[[ " + on + js + " ]]]"
    ink = "#fff" if over else "var(--ll-ink)"
    cards = []
    for k in keys:
        c = scene(k, "56px")
        c["styles"] = {"card": [{"height": "56px"}, {"padding": "0"}, {"border-radius": "22px"}, {"border": "none"}, {"filter": "none"}, {"box-shadow": "none"},
                                {"background": raw("return a ? '{{lamp}}' : 'transparent';").replace("{{lamp}}", T["lamp"])}],
                       "grid": [{"grid-template-areas": '"i" "n"'}, {"grid-template-columns": "minmax(0, 1fr)"}, {"grid-template-rows": "24px 16px"}, {"row-gap": "2px"}, {"justify-items": "center"}, {"align-content": "center"}],
                       "img_cell": [{"width": "24px"}, {"height": "24px"}, {"border-radius": "50%"}, {"justify-self": "center"}, {"background": "none"}, {"box-shadow": "none"}],
                       "icon": [{"width": "22px"}, {"color": raw(f"return a ? '#16123a' : '{ink}';")}, {"opacity": raw("return a ? 1 : .8;")}],
                       "custom_fields": {"st": [{"display": "none"}]}, "label": [{"display": "none"}],
                       "name": [{"font-size": "12px"}, {"line-height": "16px"}, {"font-weight": "700"}, {"justify-self": "center"}, {"text-align": "center"}, {"letter-spacing": "0"}, {"color": raw(f"return a ? '#16123a' : '{ink}';")}]}
        c["name"] = raw(f"return undo ? 'Undo' : '{SCENES[k][0]}';")   # 10 s after a tap: tap it again to undo
        cards.append(c)
    g = grid(cards, len(keys))
    g["card_mod"] = {"style": "#root { height: 56px !important; } :host { display: block !important; box-sizing: border-box !important; height: 64px !important; --grid-card-gap: 0px; padding: 4px; border-radius: 26px; "
                              + ("padding: 0; height: 56px !important; }" if over == "plain" else "position: relative; z-index: 2; margin: -80px 8px 8px; background: rgba(14,14,50,.66); }" if over else "background: var(--ll-surface, rgba(255,255,255,.07)); box-shadow: inset 0 0 0 1px var(--ll-line, rgba(255,255,255,.12)); }")}
    return g


def live_room(keys):
    """A small bedroom that follows the real lights, AC and sky (www/lamplight/ll-room-card.js) with the mood bar on it."""
    names = ("big", "cabinet", "spot1", "spot2", "spot3", "lamp", "small")
    bulbs = {i: [dict(BULBS[i], stops=[SCENES[k][3] for k in SCENES if i in scene_touched(k)])] for i in Alex_LIGHTS if i in BULBS}
    return [{"type": "custom:ll-room-card", "lights": dict(zip(names, Alex_LIGHTS)), "ac": E["AC"], "weather": E["WEATHER"], "bulbs": bulbs, "title": "Alex's room"}, mood_bar(keys, over=True)]


def live_room_ac(keys):
    """Live room with the AC in it: tap the unit on the wall = on/off, hold it = all controls, - / + under the mood bar."""
    pic = dict(live_room(keys)[0], tall=True, ac_tap=True)
    panel = stack([mood_bar(keys, over="plain"), dict(climate_alex(), flat=True)])
    panel["card_mod"] = {"style": ":host { display: block !important; height: 116px !important; box-sizing: border-box; position: relative; z-index: 2; margin: -132px 8px 8px; padding: 4px; border-radius: 26px; --vertical-stack-card-gap: 4px; background: rgba(14,14,50,.7); }"}
    return [pic, panel]


def my_room_cards(pkey, dash):
    rk = PEOPLE[pkey][3]
    if rk == "alex":
        keys = ("alex_bright", "alex_relax", "alex_dim", "alex_off")
        return [sec("My room", f"/{dash}/room-alex", "Open"), mood_bar(keys), climate_alex()]
    if rk == "emma":
        keys = ("emma_all", "emma_corner", "emma_dim", "emma_off")
        return [sec("My room", f"/{dash}/room-emma", "Open"), mood_bar(keys)]
    if rk:
        return [sec("My room", f"/{dash}/room-{rk}", "Open"), room_tile(rk, dash)]
    if pkey in ("mom", "dad"):
        return [sec("Master bedroom"), climate_alex(MASTER_AC)]
    return []


# ---------------------------------------------------------------- phone views
PHONE_SCENES = ("welcome", "dinner", "night", "garden")   # All off lives on the Before you go page
PHONE_HOME_ROOMS = ["kitchen", "dining", "living", "outdoor", "front"]   # Home tiles = lights that need easy access, even if also in another group
TABLET_HOME_ROOMS = ["front", "entry", "chandelier", "kitchen", "dining", "yard", "outdoor", "christmas"]   # rooms on the tablet Home


def phone_view(path, cards, dash, kind, title, cur=None, subview=False):
    spacer = bc("ll_base", show_icon=False, name="", styles={"card": [{"height": "96px"}, {"background": "none"}, {"border": "none"}, {"box-shadow": "none"}]})
    body = stack(cards + ([] if subview else [spacer]))
    body["card_mod"] = {"style": ":host { display: block; max-width: 560px; margin: 0 auto; padding: 8px 14px 0; }"}
    v_ = {"title": title, "path": path, "type": "panel", 
          "cards": [stack([body] if subview else [body, nav(dash, kind, cur or path)])]}
    if subview:
        v_["subview"] = True
        v_["back_path"] = f"/{dash}/rooms"
    return v_


def phone_common(dash, kind):
    return [phone_view("rooms", [header(phone=True, title="Lights")] + rooms_view_cards(dash, 2), dash, kind, "Lights"),
            phone_view("leave", [header(phone=True, title="Before you go")] + leave_cards(dash, 1), dash, kind, "Before you go", cur="home"),
            phone_view("vacuum", [header(phone=True, title="Vacuum")] + vacuum_cards(1, live_map=True), dash, kind, "Vacuum"),
            phone_view("weather", [header(phone=True, title="Weather")] + weather_cards(dash, 1), dash, kind, "Weather"),
            phone_view("security", [header(phone=True, title="Security")] + security_cards(1, dash), dash, kind, "Security"), recordings_view(dash), doorbell_phone_view(dash),
            phone_view("energy", [header(phone=True, title="Energy")] + energy_cards(1, dash), dash, kind, "Energy", cur="energy")] + room_views(dash, kind) + scene_views(dash, kind)


def phone_home(dash, who=None, mine=()):
    info = {t["variables"]["cap"]: t for t in glance_tiles(dash)}
    info4 = [rain_tile(dash), leave_tile(dash), info["Security"], info["Vacuum"]]
    for t in info4:   # room for two lines of small text, so all four are the same size
        t.setdefault("styles", {}).setdefault("card", []).append({"min-height": "98px"})
    return [header(who=who, phone=True)] + list(mine) + [
        wx_hero(dash), energy_strip(dash), grid(info4, 2),   # order: room, weather, energy, info, scenes, who's home, lights
        sec("Scenes", undo=PHONE_SCENES), grid([scene_round(k) for k in PHONE_SCENES], 4),
        sec("Who's home"), grid([person(k) for k in PEOPLE], 3)]



KIOSK_PHONE = {"hide_header": True, "non_admin_settings": {"hide_header": True, "hide_sidebar": True}}   # family phones get no HA side panel; admin keeps it

def phone_dash(pkey):
    dash = f"ll-{pkey}"
    who = PEOPLE[pkey][1]
    home = phone_home(dash, who, my_room_cards(pkey, dash)) + [
        sec("Lights", f"/{dash}/rooms", "All lights"), ROOM_HINT, room_grid(PHONE_HOME_ROOMS, dash, 2)]
    views = [phone_view("home", home, dash, "phone", "Home")] + phone_common(dash, "phone")
    return dash, f"{who} (Lamplight)", "mdi:cellphone", {"kiosk_mode": KIOSK_PHONE, "views": views}


def family_dash():
    dash = "ll-family"
    home = phone_home(dash) + [sec("Lights", f"/{dash}/rooms", "All lights"), ROOM_HINT, room_grid(PHONE_HOME_ROOMS, dash, 2)]
    fam = [header(phone=True, title="The family")] + family_cards(dash, 1)
    views = [phone_view("home", home, dash, "family", "Home"), phone_view("family", fam, dash, "family", "Family")] + phone_common(dash, "family")
    return dash, "Family (Lamplight)", "mdi:account-group", {"kiosk_mode": KIOSK_PHONE, "views": views}


# ---------------------------------------------------------------- tablet
TABLET_ONE = [None]


# sun for the page without a sky: small, pale, soft glow (redder near sunrise and sunset); its light: house_light()
BLEND_SUN = ("<defs><radialGradient id='llsh' cx='${sx}' cy='${sy}' r='120' gradientUnits='userSpaceOnUse'><stop offset='.14' stop-color='${mix('ffdf8a','ffa066',dusk)}' stop-opacity='.7'/><stop offset='.45' stop-color='${mix('ffeab0','ffb98a',dusk)}' stop-opacity='.25'/><stop offset='1' stop-color='#fff1c8' stop-opacity='0'/></radialGradient>"
             "<radialGradient id='llsd' cx='${sx}' cy='${sy}' r='25' gradientUnits='userSpaceOnUse'><stop offset='0' stop-color='#fffdf2'/><stop offset='.55' stop-color='${mix('fff0b8','ffc894',dusk)}'/><stop offset='.86' stop-color='${mix('ffdd7c','ff9d58',dusk)}'/><stop offset='1' stop-color='${mix('ffdd7c','ff9d58',dusk)}' stop-opacity='0'/></radialGradient></defs>"
             "<circle cx='${sx}' cy='${sy}' r='120' fill='url(#llsh)'/><circle cx='${sx}' cy='${sy}' r='25' fill='url(#llsd)'/>")
# the sun's path for the blended house: higher, and quickly past the roof tower at noon, so at 1 PM it is already beside it
SUN_PATH = ("const sx = 20 + t*960, sy = HZ - Math.sin(Math.PI*t)*125;", "const sx = t < .5 ? 30 + t*880 : t < .59 ? 470 + (t - .5)*3170 : 755 + (t - .59)*525, sy = HZ - Math.sin(Math.PI*t)*160;")
DAY_SKY = "radial-gradient(75% 62% at 34% 30%, #a5cdfb 0%, #bddafd 30%, rgba(214,231,255,.75) 58%, rgba(238,243,255,0) 100%), radial-gradient(60% 50% at 100% 0%, rgba(246,214,240,.55), rgba(246,214,240,0) 100%), linear-gradient(180deg, #e9f1ff 0%, #f3f5ff 60%, #eef6fb 100%)"


SUN_V = 5    # version of the traced light pictures (house/shade_<i> and glow_<i>.webp on the house, air_<i>.webp over the page), made by sun3d.py


def blend_js(js):
    """SUN_JS (or its start) for the blended house. Preview with ?llsun=0..1."""
    assert SUN_PATH[0] in js
    return js.replace(*SUN_PATH)


SUN_HEAD = blend_js(SUN_JS.replace("__WX__", E["WEATHER"]).split("const rays =")[0]) + f"""
const TS = [0,.1,.2,.3,.4,.5,.545,.59,.7,.8,.9,1]; let q0 = 0; while (q0 < 10 && t > TS[q0+1]) q0++;   // the two traced sun positions around now
const qf = (t - TS[q0]) / (TS[q0+1] - TS[q0]), two = [[q0, 1 - qf], [q0+1, qf]].filter(x => x[1] > .01), IMG = '{HOUSE_IMG}', V = {SUN_V};
const wetw = ['rainy','pouring','lightning','lightning-rainy','hail','snowy-rainy'].includes(w), up = Math.min(1, Math.max(0, el) / 4);
const airs = box => ks ? two.map(([i, o]) => `<img src="${{IMG}}air_${{i}}.webp?v=${{V}}" style="position:absolute;${{box}};opacity:${{(o * .36 * ks / .8 * up).toFixed(3)}}${{dusk > .3 ? ';filter:hue-rotate(-16deg) saturate(1.7)' : ''}}">`).join('') : '';
"""


def plain_layer(js, style, card=None):
    """a button-card that only draws html, never catches a tap"""
    return {"type": "custom:button-card", "entity": "sun.sun", "show_name": False, "show_icon": False, "show_state": False, "show_label": False,
            "tap_action": {"action": "none"}, "triggers_update": [E["WEATHER"], E["CLOCK"]], **(card or {}),
            "styles": {"card": [{"background": "none"}, {"border": "none"}, {"box-shadow": "none"}, {"padding": "0"}, {"border-radius": "0"}, {"overflow": "visible"}, {"pointer-events": "none"}] + style,
                       "grid": [{"position": "static"}], "custom_fields": {"r": [{"position": "absolute"}, {"inset": "0"}, {"overflow": "visible"}, {"pointer-events": "none"}]}},
            "custom_fields": {"r": "[[[" + js + "]]]"}}


def house_light():
    """Sun and shadow on the house and garden, traced on a 3D model from the drawn sun, plus the light in the air in front of it. Under the labels. Two layers: sunny parts blend as soft-light so they keep their colours."""
    pos = {"left": "0", "top": "0", "width": "100%", "height": "100%", "transform": "none", "pointer-events": "none"}
    wide, on = "left:-5.814%;top:0;width:105.814%;height:128.646%", "on = up * (wetw ? 0 : ['sunny','windy','partlycloudy'].includes(w) ? 1 : .3)"
    pics = lambda f: "two.map(([i, o]) => `<img src=\"${IMG}" + f + "_${i}.webp?v=${V}\" style=\"position:absolute;" + wide + ";opacity:${(o * on).toFixed(3)}\">`).join('')"
    glow = SUN_HEAD + f"if (el <= 0) return ''; const {on}; return {pics('glow')};"
    js = SUN_HEAD + """if (el <= 0) return '';
const wide = '""" + wide + """', """ + on + """, dull = wetw ? .3 : w == 'cloudy' || w == 'fog' ? .12 : 0;
const m = `-webkit-mask:url(${IMG}wide_day.webp?v=6) 0 0/100% 100%;mask:url(${IMG}wide_day.webp?v=6) 0 0/100% 100%`;
return """ + pics("shade") + """
  + (dusk || dull ? `<div style="position:absolute;${wide};${m};background:${dull ? `rgba(58,72,104,${dull})` : `linear-gradient(180deg,rgba(255,120,60,${(dusk*.5).toFixed(3)}),rgba(255,160,95,${(dusk*.26).toFixed(3)}) 75%)`}"></div>` : '')
  + (ks ? `<div style="position:absolute;inset:0;container-type:inline-size"><div style="position:absolute;left:-22px;top:-400px;width:calc(100vw - 34px);height:calc(400px + 116.3cqw);overflow:hidden">${airs('left:calc(22px - 4.36cqw);top:calc(400px - 23.256cqw);width:178.779cqw;height:139.535cqw;max-width:none')}</div></div>` : '');"""   # one piece for the whole page, so no seam at the picture's edge
    return [plain_layer(glow, [{"height": "100%"}], {"style": {**pos, "mix-blend-mode": "soft-light"}}), plain_layer(js, [{"height": "100%"}], {"style": pos})]


STRUT = ":host { display: block; height: 0; margin-bottom: calc(-1 * var(--vertical-stack-card-gap, var(--stack-card-gap, 8px))); position: relative; z-index: %s !important; pointer-events: none; }"


WX_HEAD = SUN_HEAD + SUN_JS[SUN_JS.index("const wet = "):SUN_JS.index("const pic = ")].replace("__FC__", E["FC"]) + """
const dn = el > 0 ? 'day' : 'night', full = (name, css = '') => `<img src="${IMG}wx/${name}.svg?v=${V}" style="position:fixed;left:0;top:0;width:100vw;height:100vh;object-fit:cover;pointer-events:none;${css}">`;
// ready-made pictures that only slide or fade (house/wx_tiles.py): the door tablet redrew every drop of the old drawings on each frame (16 frames/s in rain)
const RS = ({1:[1.1,.8],2:[.85,.58],3:[.64,.46],4:[.5,.38]})[lv], RK = '<style>@keyframes pgr{to{transform:translate3d(0,var(--rh),0)}}@keyframes pgt{50%{opacity:.25}}@keyframes pgc{from{transform:translate3d(-6vw,0,0)}to{transform:translate3d(6vw,0,0)}}</style>';
const sheet = (k, sp) => `<div style="position:absolute;left:0;right:0;top:calc(-1*var(--rh));bottom:0;background:url(${IMG}wx/tile${lv}_${dn}_${k}.webp?v=${V}) 0 0/auto var(--rh);animation:pgr ${(sp*2.143).toFixed(2)}s linear infinite;will-change:transform"></div>`;
const rain = ks => RK + `<div style="position:fixed;inset:0;overflow:hidden;pointer-events:none"><div style="--rh:max(75vw,100vh);position:absolute;inset:-14vw -10vw;transform:rotate(6.84deg)">${ks.map(([k, m]) => sheet(k, RS[k == 'c' ? 1 : 0]*m)).join('')}</div></div>`;
"""


def page_sky():
    """The whole page's sky, behind everything: grey when cloudy, darker in rain, warm near sunrise and sunset; clouds, lightning, far rain and stars. Fills the screen, never stops at the picture's borders."""
    js = WX_HEAD + """
const TW = [[8,22],[31,6],[47,17],[63,9],[82,4],[95,30]];   // the few stars that twinkle; the rest is one still picture (the tablet lagged)
const G = el <= 0 ? '' : storm ? '#8797b1,#a9b6c9 45%,#cbd4e0' : wetw ? '#a3b2c8,#c0ccdb 45%,#dae1ea' : w == 'cloudy' ? '#c2cfe1,#d9e2ee 50%,#e9eef5' : w == 'fog' ? '#d3dae4,#e4e8ee 50%,#eef0f4' : '';
const wash = !dusk || wetw ? '' : el > 0 ? `rgba(150,150,225,${(dusk*.75).toFixed(2)}),rgba(250,178,160,${(dusk*.8).toFixed(2)}) 45%,rgba(255,216,176,${(dusk*.7).toFixed(2)})` : `rgba(58,60,130,${(dusk*.8).toFixed(2)}),rgba(150,86,140,${(dusk*.7).toFixed(2)}) 45%,rgba(214,120,90,${(dusk*.55).toFixed(2)})`;
const CL = [[9,7,1.25,95],[36,4,.95,120],[61,9,1.35,105],[88,5,1.05,140],[22,17,.8,130],[76,20,.9,115]].slice(0, w == 'partlycloudy' ? 4 : 6);
const co = ((wet ? .8 : w == 'cloudy' ? .85 : .7) * (el > 0 ? 1 : .16 + .3*dusk) * .9).toFixed(2);
const clouds = wet || ['partlycloudy','cloudy'].includes(w) ? RK + `<div style="position:fixed;inset:0;overflow:hidden;pointer-events:none;--u:max(.0625vw,.0833vh)">` + CL.map(([x,y,sc,d], i) => { const z = sc*1.7;   // each cloud is drawn once, then only slides
  return `<svg viewBox="-150 -90 300 180" style="position:absolute;left:calc(50% + ${((x*16 - 800) - 150*z).toFixed(0)}*var(--u));top:calc(50% + ${((y*12 - 600) - 90*z).toFixed(0)}*var(--u));width:calc(${(300*z).toFixed(0)}*var(--u));height:calc(${(180*z).toFixed(0)}*var(--u));opacity:${co};animation:pgc ${d}s ease-in-out ${-i*17}s infinite alternate;will-change:transform">
<defs><filter id="pgf" x="-50%" y="-80%" width="200%" height="260%"><feGaussianBlur stdDeviation="6"/></filter><linearGradient id="pgc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${wet ? '#c9d1dd' : '#fff'}"/><stop offset="1" stop-color="${wet ? '#8b98ad' : dusk ? mix('e6ecf5','ffc9a0',dusk) : '#dfe7f2'}"/></linearGradient></defs>
<g filter="url(#pgf)" fill="url(#pgc)"><ellipse cx="0" cy="14" rx="78" ry="17"/><ellipse cx="-30" cy="4" rx="34" ry="21"/><ellipse cx="12" cy="-4" rx="40" ry="28"/><ellipse cx="44" cy="6" rx="28" ry="18"/></g></svg>`; }).join('') + '</div>' : '';
return [G, wash].filter(Boolean).map(b => `<div style="position:fixed;inset:0;background:linear-gradient(180deg,${b});pointer-events:none"></div>`).join('')
  + (el <= 0 && !dusk && ['clear-night','sunny','partlycloudy','windy'].includes(w) ? full('stars').replace('.svg', '.webp') + RK + TW.map(([x, y], i) => `<i style="position:fixed;left:${x}vw;top:${y}vh;width:3px;height:3px;border-radius:50%;background:#fff;animation:pgt ${3.2 + i*.7}s ease-in-out ${-i*1.1}s infinite"></i>`).join('') : '') + clouds + (storm ? full('pbolt') : '') + (lv ? rain([['a', 1], ['b', 1.25]]) : '');"""
    return plain_layer(js, [{"height": "0"}, {"min-height": "0"}], {"triggers_update": [E["WEATHER"], E["CLOCK"], E["FC"]], "card_mod": {"style": STRUT % -1}})


def page_near():
    """In front of the house but behind the cards, over the whole page: the nearest raindrops, and the Christmas snow."""
    snow = SPECIAL_JS[SPECIAL_JS.index("const xon = "):SPECIAL_JS.index("// ---- life:")].replace("__XMAS__", json.dumps(XMAS)).replace("cqw", "vw").replace("i < 46", "i < 70").replace("* .35", "* .35")
    js = WX_HEAD + "const q = new URLSearchParams(location.search).get('llday'), n = new Date(), m = n.getMonth() + 1, d = n.getDate();\n" + snow + """
return (lv ? rain([['c', 1]]) : '') + (sn ? `<div style="position:fixed;left:0;top:0;width:100vw;height:100vh;overflow:hidden;pointer-events:none;animation:llsnin 3s ease">${sn}</div>` : '');"""
    return plain_layer(js, [{"height": "0"}, {"min-height": "0"}], {"triggers_update": [E["WEATHER"], E["CLOCK"], E["FC"]] + XMAS, "card_mod": {"style": STRUT % 0},
                       "extra_styles": "@keyframes llsnin { from { opacity: 0 } } @keyframes llsnow { to { transform: translateY(108vh) } } @keyframes llsway { to { margin-left: 2.2vw } }"})


def blended_home(home):
    """Tablet Home: the house is cut out of its sky and sits on the page, no card, no frame. Day and night follow the real sun."""
    v = json.loads(json.dumps(home))
    v["background"] = "var(--ll-home-bg)"   # part of the page (never "fixed", never its own layer): each full-screen see-through layer costs the door tablet 3-5 frames/s when scrolling
    DAY_ON = {"condition": "numeric_state", "entity": "sensor.sun_solar_elevation", "above": 0}   # the moment the theme switches
    SUN = lambda st: DAY_ON if st == "above_horizon" else {"condition": "not", "conditions": [DAY_ON]}   # sensor gone = night picture, never an empty yard
    edge = "linear-gradient(#0000, #000 12%, #000 86%, #0000), linear-gradient(90deg, #0000, #000 8%, #000 92%, #0000)"
    # the garden is wider and taller than the picture box: it runs to the screen's left edge and down behind the scene cards
    wide = lambda k, conds=None: (lambda im: {"type": "conditional", "conditions": conds, "elements": [im]} if conds else im)(
        {"type": "image", "image": f"{HOUSE_IMG}wide_{k}.webp?v=6", "tap_action": {"action": "none"},
         "style": {"left": f"{-80/1376*100:.3f}%", "top": "0", "width": f"{1456/1376*100:.3f}%", "transform": "none", "pointer-events": "none"}})
    def fix(pe):
        pe["image"] = pe["dark_mode_image"] = f"{HOUSE_IMG}blank.webp?v=1"
        pe["card_mod"]["style"] = "ha-card { background: none !important; border: none !important; box-shadow: none !important; border-radius: 0 !important; overflow: visible !important; --ll-ready: 1; } @keyframes llfade { from { opacity: 0 } }"
        out, top = [wide("night", [SUN("below_horizon")]), wide("day", [SUN("above_horizon")])], None   # never both: the soft edges would double up
        for e in pe["elements"]:
            t = json.dumps(e)
            if "L_flood.png" in t:   # the flood light's white glow looks like fog on a bright day: only after dark
                e = {"type": "conditional", "conditions": [SUN("below_horizon")], "elements": [e]}
            if "L_battery.png" in t:   # battery glow cut to the real two steps
                e = json.loads(t.replace("L_battery.png", "L_battery_steps.png"))
            elif "L_string.png" in t:   # by day: the bulbs without the night haze around them
                dy = json.loads(t.replace("L_string.png", "L_string_day.png"))
                e["conditions"].append(SUN("below_horizon")); dy["conditions"].append(SUN("above_horizon")); out.append(dy)
            elif "stars.svg" in t:   # page_sky() draws them over the whole page
                continue
            elif "L_skymask.png" in t and "sky" in (e.get("custom_fields") or {}):
                sky, back = e["custom_fields"]["sky"], "'back' == 'back'" in t
                swaps = [('<rect width="1000" height="560" fill="url(#llglow)"/>${rays}', ""), ('<circle cx="${sx}" cy="${sy}" r="38" fill="url(#lldisc)"/>', BLEND_SUN),
                         (";-webkit-mask:url(__SKM__) 0 0/100% 100%;mask:url(__SKM__) 0 0/100% 100%\">\n<defs><radialGradient id=\"llglow\"".replace("__SKM__", f"{HOUSE_IMG}L_skymask.png?v={HOUSE_V}"), ";overflow:visible\">\n<defs><radialGradient id=\"llglow\""),
                         ("dull + twi + sun + drops('_back', MSK) + clouds : shade + tint + warm + drops('', '')",   # the rest of the weather is page-wide: page_sky(), page_near(); only splashes and the flash stay on the house
                          "sun : (lv ? `<style>@keyframes pgs{to{transform:translate3d(-100%,0,0)}}</style><div style=\"position:absolute;inset:0;overflow:hidden\"><img src=\"" + HOUSE_IMG + "wx/splash${lv}_${el > 0 ? 'day' : 'night'}.webp?v=" + str(SUN_V) + "\" style=\"position:absolute;left:0;top:0;width:600%;height:100%;max-width:none;animation:pgs ${[0,2.6,2.2,1.8,1.4][lv]}s steps(6) infinite;will-change:transform\"></div>` : '') + (storm ? `<img src=\"" + HOUSE_IMG + "bolt_front.svg?v=" + HOUSE_V + "\" style=\"position:absolute;left:-5.814%;top:0;width:105.814%;height:128.646%;-webkit-mask:url(" + HOUSE_IMG + "wide_day.webp?v=6) 0 0/100% 100%;mask:url(" + HOUSE_IMG + "wide_day.webp?v=6) 0 0/100% 100%\">` : '')")]
                for a, b in swaps:
                    assert a in sky, a
                    sky = sky.replace(a, b)
                e["custom_fields"]["sky"] = blend_js(sky)
                e["styles"]["card"] = [x for x in e["styles"]["card"] if "overflow" not in x] + [{"overflow": "visible"}]; e["styles"]["custom_fields"]["sky"] += [{"overflow": "visible"}]
                if back:   # under the house picture, which hides it the natural way
                    out.insert(0, e); continue
                out += house_light()
            elif "const LF = " in t:   # snow falls over the whole page: page_near()
                a = '${lf}${am}${sn && `<div style="position:absolute;inset:0;animation:llsnin 3s ease">${sn}</div>`}${h}'
                assert a in e["custom_fields"]["fx"]
                e["styles"]["custom_fields"]["fx"] += [{"overflow": "visible"}]
                fx, ret = e["custom_fields"]["fx"], "return `<div style=\"position:absolute;inset:0;container-type:size"
                assert ret in fx
                for a2, b2 in (("container-type:size;overflow:hidden", "container-type:size"), ("['s', 106, 3 - i, 'ny', 'fly']", "['s', 165, -9 - i, 'ny', 'fly']")):   # birds fly on, past the picture
                    assert a2 in fx; fx = fx.replace(a2, b2)
                fx = fx.replace(ret, "const bn = (h.match(/<div style=\"position:absolute;left:3%;bottom:5%[^]*?<\\/div>/) || [''])[0];\n" + ret)
                top = json.loads(json.dumps(e)); top["custom_fields"]["fx"] = fx.replace("<style>${kf}</style>" + a, "${bn}")   # the greeting is a label: above all light and weather
                e["custom_fields"]["fx"] = fx.replace(a, "${lf}${am}${h.replace(bn, '')}")
            out.append(e)
        pe["elements"] = out + ([top] if top else [])
        # no frame while the page loads: the theme gives the card no box from the first moment, and everything stays invisible until card_mod is in (--ll-ready), then fades in together
        pe["theme"] = "Lamplight Clear"
        for e in pe["elements"]:
            for x in e.get("elements") or [e]:
                st = x.setdefault("style", {})
                if (st.get("left"), st.get("top")) == ("63%", "75%"): st["left"] = "67.5%"   # battery label: clear of the big dog's second spot
                st["opacity"] = f"calc({st.get('opacity', 1)} * var(--ll-ready, 0))"; st["transition"] = "opacity .5s ease"
    def walk(o):
        if isinstance(o, dict):
            cs, seen = o.get("cards") or [], False
            for c in cs:
                if seen:   # everything after the house lies on top of the lawn
                    cm = c.setdefault("card_mod", {}); cm["style"] = ":host { position: relative; z-index: 1; } " + (cm.get("style") or "")
                if isinstance(c, dict) and c.get("type") == "picture-elements":
                    fix(c); o["card_mod"] = {"style": ":host { display: block; overflow: visible; position: relative; z-index: 0; }"}
                else:
                    walk(c)
                    if not seen and any(isinstance(k, dict) and k.get("type") == "picture-elements" for k in c.get("cards") or []):
                        seen, house_at = True, cs.index(c)
            if seen:
                cs.insert(house_at + 1, page_near()); cs.insert(0, page_sky())
    walk(v)
    for c in v["cards"]:   # the page's sky lies in the left column: the tabs and the right column stay above it
        if (c.get("view_layout") or {}).get("grid-area") in ("tabs", "r"): c["view_layout"]["z-index"] = "1"
    return v


def tablet_dash():
    dash = "ll-tablet"

    def view(path, title, cur, content, columns="minmax(0, 1fr)", areas=('"c"',), rows="auto", top=None):
        hdr = dict(header(pills=(cur != "home")), view_layout={"grid-area": "hdr", "z-index": "3"})
        tabs = dict(nav(dash, "tablet", cur), view_layout={"grid-area": "tabs"})
        ncol = len(columns.split(" minmax")) if "minmax" in columns else 1
        full = lambda a: '"' + " ".join([a] * ncol) + '"'
        return {"title": title, "path": path, "type": "custom:grid-layout", 
                "layout": {"grid-template-columns": columns, "grid-template-rows": f"auto auto {rows}",
                           "grid-template-areas": " ".join([top or full("hdr"), full("tabs")] + list(areas)),
                           "grid-gap": "0 18px", "margin": "0", "padding": "6px 22px 8px"},
                "cards": [hdr, tabs] + content}

    def area(name, cards):
        s = stack(cards)
        s["view_layout"] = {"grid-area": name}
        s["card_mod"] = {"style": ":host { display: block; margin-top: 4px; }"}
        return s

    # Home: live solar picture (same card as the Solar dashboard, copied in solar_pe.json) + scenes on the left
    solar_pe = json.loads(open(os.path.join(HERE, "data", "solar_pe.json"), encoding="utf-8").read().replace("__ENERGY__", f"/{dash}/energy"))
    solar_pe["card_mod"] = {"style": "ha-card { border-radius: 18px; overflow: hidden; border: none; box-shadow: none; }"}
    solar_pe["image"] = solar_pe["dark_mode_image"] = HOUSE_IMG + "blank.webp"
    for e in solar_pe["elements"]:   # power boxes at 80% so more of the house shows
        e["style"]["transform"] = "translate(-50%,-50%) scale(.8)"
    solar_pe["elements"] = house_layers() + solar_pe["elements"] + [house_bubble(dash)]   # window glows under the power labels
    solar_pe["card_mod"]["style"] += " @keyframes llfade { from { opacity: 0 } }"
    house3d = stack([solar_pe])   # just the picture; the Energy tab has the details
    house3d["card_mod"] = {"style": ":host { display: block; background: var(--ll-surface); border: 1px solid var(--ll-line); border-radius: 24px; padding: 12px; }"}
    house_box = house3d["card_mod"]["style"]   # the vacuum map keeps this framed box
    house3d["card_mod"] = {"style": ":host { display: block; border-radius: 24px; overflow: hidden; }"}   # picture only, no frame
    scenes_row = grid([scene(k, "92px") for k in PHONE_SCENES], 4)   # same four as the phones
    scenes_row["card_mod"] = {"style": ":host { display: block; margin-top: 12px; }"}
    left = [house3d, scenes_row, sec("Lights", f"/{dash}/rooms", "All lights"), room_grid(TABLET_HOME_ROOMS, dash, 4)]   # door tablet: no bedroom.
    gate = cam_tile(*CAMERAS[0])
    wx = wx_hero(dash, 175)
    wx["styles"]["card"].append({"margin-bottom": "12px"})
    right = [wx, grid(glance_tiles(dash, energy=False, door=True), 2),
             stack([sec("Front gate", f"/{dash}/security", "Cameras"), gate]),
             sec("Who's home", f"/{dash}/family", "Family"), grid([person(k) for k in PEOPLE], 5)]
    home = view("home", "Home", "home", [area("l", left), area("r", right)],
                columns="minmax(0, 1.5fr) minmax(0, 1fr)", areas=('"l r"',), rows="1fr")

    def one(path, title, cards, cur=None):
        return view(path, title, cur or path, [area("c", cards)])
    TABLET_ONE[0] = one

    # Vacuum: status, buttons, routines on the left; floor, map, rooms, settings on the right
    vp = vacuum_cards(1, parts=True)
    vac_house = vac_map(280, "tab")  # one box, same padding all round (height auto: HA stretched it)
    vac_house["card_mod"] = {"style": house_box.replace("padding: 12px; }", "padding: 12px; margin: 6px 0 10px; height: auto !important; }")}
    vac = view("vacuum", "Vacuum", "vacuum", [area("l", vp["top"] + vp["routines"]), area("r", vp["pick"][:1] + [vac_house] + vp["pick"][1:] + vp["setup"])],
               columns="minmax(0, 1fr) minmax(0, 1fr)", areas=('"l r"',))
    views = [blended_home(home),
             one("security", "Security", security_cards(3, dash)), recordings_view(dash, talk=False), doorbell_tablet_view(dash), announce_view(dash),
             vac,
             one("weather", "Weather", weather_cards(dash, 3)),
             one("energy", "Energy", energy_cards(4, dash)),
             one("rooms", "Lights", rooms_view_cards(dash, 4)),
             one("leave", "Before you go", leave_cards(dash, 4), cur="home"),
             one("family", "Family", family_cards(dash, 3))] + room_views(dash, "tablet") + scene_views(dash, "tablet")
    return dash, "Tablet (Lamplight)", "mdi:tablet", {"kiosk_mode": {"hide_header": True, "hide_sidebar": True}, "views": views}


# ---------------------------------------------------------------- theme
def theme_yaml():
    def block(tok):
        d = {f"ll-{k}": val for k, val in tok.items()}
        d.update({
            "primary-background-color": tok["bg"], "lovelace-background": PAGE_BG if tok is T else PAGE_BG_DAY,
            "ll-home-bg": PAGE_BG.replace(" fixed", "") if tok is T else DAY_SKY,   # tablet Home, behind the blended house
            "secondary-background-color": tok["solid"], "card-background-color": tok["solid"],
            "ha-card-background": tok["surface"], "ha-card-border-color": tok["line"], "ha-card-border-radius": "22px",
            "ha-dialog-surface-background": tok["solid"], "mdc-theme-surface": tok["solid"],
            "primary-text-color": tok["ink"], "secondary-text-color": tok["muted"], "primary-color": tok["info"],
            "accent-color": tok["info"], "app-header-background-color": tok["bg"], "app-header-text-color": tok["ink"],
            "sidebar-background-color": tok["solid"], "divider-color": tok["line"],
            "state-icon-active-color": tok["lamp"], "state-light-active-color": tok["lamp"],
            "primary-font-family": FONT, "paper-font-common-base_-_font-family": FONT, "ha-font-family-body": FONT,
            "ha-font-family-heading": FONT,
        })
        return d
    return yaml.safe_dump({"Lamplight": block(T), "Lamplight Day": block(DAY)}, sort_keys=False, allow_unicode=True)


def hold_now(o):
    """Long-press fires while the finger is still down: button-card's repeat runs the hold
    action once at the hold time instead of waiting for release."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("hold_action", "icon_hold_action") and isinstance(v, dict) and v.get("action", "none") != "none":
                v.setdefault("repeat", 1); v.setdefault("repeat_limit", 1)   # fires 1 ms after the 500 ms hold mark = same moment as the hold animation + vibration
            else:
                hold_now(v)
    elif isinstance(o, list):
        for v in o: hold_now(v)
    return o


def main():
    dashes = [tablet_dash(), family_dash()] + [phone_dash(k) for k in PEOPLE]
    reg = []
    for url, title, icon, cfg in dashes:
        cfg["button_card_templates"] = TEMPLATES
        hold_now(cfg)
        cfg["title"] = title
        cfg = json.loads(json.dumps(cfg).replace("/__DASH__/", f"/{url}/"))
        json.dump(cfg, open(os.path.join(OUT, url + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        reg.append({"url_path": url, "title": title, "icon": icon})
    json.dump(reg, open(os.path.join(OUT, "dashboards.json"), "w"), indent=1)
    open(os.path.join(OUT, "lamplight.yaml"), "w", encoding="utf-8").write(theme_yaml())
    # YAML-mode dashboards: "lovelace: !include lamplight/lovelace.yaml" in configuration.yaml (JSON is valid YAML)
    yaml.safe_dump({"dashboards": {r["url_path"]: {"mode": "yaml", "title": r["title"], "icon": r["icon"], "show_in_sidebar": True,
                    "filename": f"lamplight/{r['url_path']}.json"} for r in reg}}, open(os.path.join(OUT, "lovelace.yaml"), "w", encoding="utf-8"), sort_keys=False)
    print("built", [r["url_path"] for r in reg])


if __name__ == "__main__":
    main()
