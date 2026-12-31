"""Lamplight demo house: every entity the dashboards read, with made-up values and no hardware.

For trying Lamplight and taking screenshots only. Never add it to a real Home Assistant: it writes
states and answers light, switch, climate, lock, vacuum and select actions itself.
"""
from __future__ import annotations

import asyncio
import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.db_schema import States, StatesMeta, StatisticsShortTerm
from homeassistant.components.recorder.models import StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.components.recorder.util import session_scope
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.helpers.discovery import async_load_platform
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

DOMAIN = "lamplight_demo"
INV = "sensor.solar_inverter_"
VAC = "robot_vacuum"
ELEVATION = {"morning": 14.0, "day": 52.0, "dusk": -3.0, "night": -40.0}
HOUR = {"morning": 7.5, "day": 13.0, "dusk": 18.2, "night": 21.0}


def solar_kw(hour: float) -> float:
    return max(0.0, 6.2 * math.sin(math.pi * (hour - 6) / 12)) if 6 < hour < 18 else 0.0


def load_kw(hour: float) -> float:
    return 0.7 + 1.5 * math.exp(-((hour - 19.5) ** 2) / 6) + 0.9 * math.exp(-((hour - 12.5) ** 2) / 8)


def battery_soc(hour: float) -> int:
    if 7 <= hour < 18:
        return round(30 + 65 * min(1, (hour - 7) / 7))
    return round(95 - (hour - 18) % 24 * 5)


def power(hour: float) -> dict:
    """Watts for one moment. grid + = buying, battery + = in use."""
    pv, load = solar_kw(hour), load_kw(hour)
    spare = pv - load
    battery = -min(spare, 3.0) if spare > 0 else (min(-spare, 3.0) if hour > 17 or hour < 5 else 0)
    return {"pv": pv * 1000, "load": load * 1000, "battery": battery * 1000, "grid": (load - pv - battery) * 1000}


async def async_setup(hass, config):
    here = Path(__file__).parent
    lights = json.loads(await hass.async_add_executor_job((here / "lights.json").read_text))
    look = {"time": "auto", "weather": None, "clock": False}
    rng = random.Random(7)

    def put(entity_id, state, **attributes):
        attributes.setdefault("friendly_name", entity_id.split(".")[1].replace("_", " ").title())
        hass.states.async_set(entity_id, str(state), attributes)

    def clock():
        """This computer's time, or the hour of the chosen look when the "clock" option is on."""
        now = dt_util.now()
        if look["clock"] and look["time"] != "auto":
            now = now.replace(hour=int(HOUR[look["time"]]), minute=int(HOUR[look["time"]] % 1 * 60))
        return now

    def moment():
        now = dt_util.now()
        if look["time"] != "auto":
            return HOUR[look["time"]], ELEVATION[look["time"]]
        hour = now.hour + now.minute / 60
        return hour, 65 * math.sin(math.pi * (hour - 6) / 12)

    def refresh(_=None):
        now = clock()
        hour, elevation = moment()
        day = elevation > 0
        cond = look["weather"] or ("partlycloudy" if day else "clear-night")
        noon = now.replace(hour=12, minute=0, second=0, microsecond=0)
        rise, sset = noon - timedelta(hours=6), noon + timedelta(hours=6)
        put("sun.sun", "above_horizon" if day else "below_horizon", elevation=round(elevation, 1), azimuth=round(hour * 15, 1),
            rising=hour < 12, next_rising=(rise + timedelta(days=1)).isoformat(),
            next_setting=(sset if now < sset else sset + timedelta(days=1)).isoformat())
        put("sensor.sun_solar_elevation", round(elevation, 1), unit_of_measurement="°")
        wet = cond in ("rainy", "pouring", "lightning-rainy")
        temp = 24 if wet else 31 if day else 26
        put("weather.forecast_home", cond, temperature=temp, humidity=88 if wet else 68, wind_speed=11, wind_bearing=70,
            cloud_coverage=90 if wet else 30, temperature_unit="°C", wind_speed_unit="km/h", pressure=1011, uv_index=8 if day else 0)
        first = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        hourly = [{"datetime": dt_util.as_utc(first + timedelta(hours=i)).isoformat(),
                   "condition": cond if i < 3 else "rainy" if i in (6, 7) else "partlycloudy", "temperature": temp - i % 5,
                   "precipitation": (6.0 if cond == "pouring" else 2.2) if wet and i < 3 else 1.4 if i in (6, 7) else 0,
                   "precipitation_probability": 80 if (wet and i < 3) or i in (6, 7) else 10, "humidity": 70, "wind_speed": 10} for i in range(12)]
        daily = [{"datetime": dt_util.as_utc(noon + timedelta(days=i)).isoformat(),
                  "condition": ["partlycloudy", "sunny", "rainy", "partlycloudy", "sunny", "cloudy"][i], "temperature": 32 - i % 3,
                  "templow": 24, "precipitation": [0.2, 0, 7, 1, 0, 0.4][i], "precipitation_probability": [20, 5, 85, 30, 5, 25][i]} for i in range(6)]
        put("sensor.weather_forecast", cond, hourly=hourly, daily=daily)
        put("sensor.lamplight_clock", now.strftime("%H:%M"))
        w = power(hour)
        watts = {"unit_of_measurement": "W", "device_class": "power", "state_class": "measurement"}
        kwh = {"unit_of_measurement": "kWh", "device_class": "energy", "state_class": "total_increasing"}
        for key, value in {"total_pv_power": w["pv"], "backup_load_power": w["load"], "grid_power_net": w["grid"], "battery_power_net": w["battery"],
                           "battery_charge_power": max(0, -w["battery"]), "battery_discharge_power": max(0, w["battery"])}.items():
            put(INV + key, round(value), **watts)
        put(INV + "battery_soc", battery_soc(hour), unit_of_measurement="%", device_class="battery", state_class="measurement")
        put(INV + "battery_soh", 99, unit_of_measurement="%")
        put(INV + "a_phase_voltage", 231, unit_of_measurement="V")
        put(INV + "temperature", 43, unit_of_measurement="°C")
        put(INV + "status_string", "Generating" if day else "Standby")
        for key, value in {"backup_load_today_energy": 14.2, "pv_today_energy_generation": 27.6, "today_battery_discharge_energy": 6.1,
                           "today_energy_fed_into_grid": 8.3, "today_energy_imported_from_grid": 0.6, "pv_total_energy_generation": 4210,
                           "total_energy_consumption": 3380, "total_energy_imported_from_grid": 412}.items():
            put(INV + key, value, **kwh)
        put("sensor.battery_runs_out", "unknown", device_class="timestamp")   # = lasts until the sun is back
        put("sensor.battery_hours_left", 11, unit_of_measurement="h")
        for cam, what, minutes in (("doorbell", "person", 2), ("front_door", "dog", 24), ("doorbell", "car", 51), ("front_door", "person", 63),
                                   ("living_room", "cat", 95), ("doorbell", "dog", 150), ("front_door", "cat", 260), ("living_room", "person", 310)):
            put(f"sensor.{cam}_{what}_last_seen", (now - timedelta(minutes=minutes)).isoformat(), device_class="timestamp")
            put(f"image.{cam}_{what}", now.isoformat(), entity_picture=f"/local/demo/{cam}_{what}.svg")
        put(f"sensor.{VAC}_last_clean_end", (now - timedelta(hours=5)).isoformat())
        inside = [e for e in lights["inside"] if hass.states.is_state(e, "on")]
        outside = [e for e in lights["outside"] if hass.states.is_state(e, "on")]
        put("sensor.lights_on_inside", len(inside))
        put("sensor.lights_on_outside", len(outside))

    def first_states():
        now = dt_util.utcnow()
        on = set(lights["start_on"])
        for eid in lights["inside"] + lights["outside"] + list(lights["groups"]):
            extra = {}
            if eid.startswith("light."):
                extra = {"supported_color_modes": ["color_temp", "hs"], "color_mode": "color_temp", "color_temp_kelvin": 2700, "min_color_temp_kelvin": 2200,
                         "max_color_temp_kelvin": 6500, "hs_color": [30, 60], "supported_features": 32, "brightness": 180}
            put(eid, "on" if eid in on else "off", **extra)
        for name, state in (("Alex", "home"), ("Mom", "home"), ("Dad", "not_home"), ("Chris", "home"), ("Emma", "not_home")):
            put(f"person.{name.lower()}", state, friendly_name=name)
        for ac, mode, t in (("alex_bedroom_ac", "cool", 24), ("master_bedroom_ac", "off", 25)):
            put(f"climate.{ac}", mode, temperature=t, current_temperature=26, min_temp=16, max_temp=30, hvac_modes=["off", "cool", "dry", "fan_only"],
                fan_mode="auto", fan_modes=["auto", "low", "medium", "high"], swing_mode="off", swing_modes=["off", "vertical"], preset_mode="none", preset_modes=["none", "sleep"])
        put("lock.front_gate", "locked", friendly_name="Front gate")
        put("sensor.front_door_lock", "Locked", unlocked_by="Alex fingerprint", changed=(now - timedelta(minutes=38)).isoformat())
        put(f"vacuum.{VAC}", "docked", fan_speed="balanced", fan_speed_list=["quiet", "balanced", "turbo", "max"], supported_features=14204)
        put(f"select.{VAC}_selected_map", "1st Floor", options=["1st Floor", "2nd Floor"])
        put(f"select.{VAC}_cleaning_mode", "vac_and_mop", options=["vacuum", "vac_and_mop", "mop"])
        put(f"select.{VAC}_mop_intensity", "medium", options=["low", "medium", "high"])
        put(f"binary_sensor.{VAC}_cleaning", "off")
        for key, value in {"battery": 100, "status": "charging", "cleaning_progress": 0, "current_room": "Kitchen", "vacuum_error": "none",
                           "filter_time_left": 96, "main_brush_time_left": 210,
                           "side_brush_time_left": 130, "sensor_time_left": 22}.items():
            put(f"sensor.{VAC}_{key}", value)
        for cam in ("doorbell", "front_door", "living_room"):
            put(f"binary_sensor.{cam}_motion", "on" if cam == "doorbell" else "off", device_class="motion")
            for what in ("person", "car"):
                put(f"binary_sensor.{'front_gate' if cam == 'doorbell' else cam}_{what}_occupancy", "on" if (cam, what) == ("doorbell", "person") else "off")
        put("sensor.front_gate_person_count", 1)
        put("sensor.front_gate_car_count", 0)
        for key, value in {"processor_use": 9, "processor_temperature": 47, "memory_usage": 38, "disk_usage": 31, "disk_free": 81.4}.items():
            put(f"sensor.system_monitor_{key}", value)
        put("sensor.backup_last_successful_automatic_backup", (now - timedelta(hours=9)).isoformat())
        put("sensor.backup_last_successful_automatic_backup_size", 412)
        put("sensor.backup_next_scheduled_automatic_backup", (now + timedelta(hours=15)).isoformat())
        tb = 1024**4
        for key, value in {"server_status": "Normal", "pool_1_status": "Normal", "pool_1_volume_1_health": "Normal", "pool_1_disk_1_status": "Normal",
                           "pool_1_disk_2_status": "Normal", "pool_1_volume_1_used_size_raw": 3 * tb, "pool_1_volume_1_total_size_raw": 8 * tb,
                           "pool_1_volume_1_available_size_raw": 5 * tb, "cpu_temperature": 44}.items():
            put(f"sensor.home_server_{key}", value)

    def history():
        """14 days of energy and 24 hours of power, so the charts have something to show."""
        midnight = dt_util.start_of_local_day() - timedelta(days=15)
        hours = int((dt_util.now() - midnight).total_seconds() // 3600)
        for key, base, unit_kw in (("pv_total_energy_generation", 4210, solar_kw), ("total_energy_consumption", 3380, load_kw),
                                   ("total_energy_imported_from_grid", 412, lambda h: 0.35 if 5 <= h < 7 else 0.0)):
            rows, total = [], 0.0
            for i in range(hours):
                start = midnight + timedelta(hours=i)
                total += unit_kw(start.hour + 0.5) * (0.65 + 0.5 * random.Random(start.toordinal()).random())
                rows.append((start, total))
            meta = {"source": "recorder", "statistic_id": INV + key, "name": None, "unit_of_measurement": "kWh", "unit_class": "energy",
                    "has_sum": True, "mean_type": StatisticMeanType.NONE}
            async_import_statistics(hass, meta, [{"start": dt_util.as_utc(s), "state": base - total + t, "sum": t} for s, t in rows])
        for key in ("total_pv_power", "backup_load_power", "grid_power_net", "battery_power_net"):
            meta = {"source": "recorder", "statistic_id": INV + key, "name": None, "unit_of_measurement": "W", "unit_class": "power",
                    "has_sum": False, "mean_type": StatisticMeanType.ARITHMETIC}
            field = {"total_pv_power": "pv", "backup_load_power": "load", "grid_power_net": "grid", "battery_power_net": "battery"}[key]
            top = dt_util.now().replace(minute=0, second=0, microsecond=0)
            rows = []
            for i in range(24, 0, -1):
                start = top - timedelta(hours=i)
                value = power(start.hour + 0.5)[field]
                rows.append({"start": dt_util.as_utc(start), "mean": value, "min": value, "max": value})
            async_import_statistics(hass, meta, rows)

    def short_term(instance):
        """The power chart reads 5-minute averages, which have no import function."""
        with session_scope(hass=hass) as session:
            metas = instance.statistics_meta_manager.get_many(session, statistic_ids={INV + k for k in ("total_pv_power", "backup_load_power", "grid_power_net", "battery_power_net")})
            now = dt_util.now().replace(second=0, microsecond=0)
            now -= timedelta(minutes=now.minute % 5 + 5)
            for sid, (mid, _) in metas.items():
                field = {"total_pv_power": "pv", "backup_load_power": "load", "grid_power_net": "grid", "battery_power_net": "battery"}[sid[len(INV):]]
                session.query(StatisticsShortTerm).filter_by(metadata_id=mid).delete()
                for i in range(288, 0, -1):
                    start = now - timedelta(minutes=5 * i)
                    value = power(start.hour + start.minute / 60)[field] * (0.93 + 0.14 * rng.random())
                    session.add(StatisticsShortTerm(metadata_id=mid, created_ts=start.timestamp(), start_ts=start.timestamp(), mean=value, min=value, max=value))

            # battery level of the last day, for the history chart
            found = session.query(StatesMeta.metadata_id).filter_by(entity_id=INV + "battery_soc").first()
            if found:
                mid = found[0]
                for i in range(96, 0, -1):
                    at = now - timedelta(minutes=15 * i)
                    session.add(States(metadata_id=mid, state=str(battery_soc(at.hour + at.minute / 60)), last_updated_ts=at.timestamp()))

    # ---- actions: change the made-up state, nothing else
    def targets(call):
        ids = call.data.get("entity_id", [])
        return [ids] if isinstance(ids, str) else list(ids)

    def change(eid, state=None, **attributes):
        old = hass.states.get(eid)
        if old:
            hass.states.async_set(eid, state or old.state, {**old.attributes, **attributes})

    def switcher(domain, word):
        async def handle(call):
            for eid in targets(call):
                old = hass.states.get(eid)
                state = word if word != "toggle" else "off" if old and old.state == "on" else "on"
                for member in lights["groups"].get(eid, [eid]) + [eid]:
                    extra = {}
                    if member.startswith("light.") and state == "on":
                        if "brightness_pct" in call.data:
                            extra["brightness"] = round(float(call.data["brightness_pct"]) * 2.55)
                        if "color_temp_kelvin" in call.data:
                            extra.update(color_temp_kelvin=int(call.data["color_temp_kelvin"]), color_mode="color_temp")
                        if "hs_color" in call.data:
                            extra.update(hs_color=list(call.data["hs_color"]), color_mode="hs")
                    change(member, state, **extra)
            refresh()
        hass.services.async_register(domain, {"toggle": "toggle"}.get(word, "turn_" + word), handle)

    for domain in ("switch", "light"):
        for word in ("on", "off", "toggle"):
            switcher(domain, word)

    def simple(domain, service, state=None, *fields):
        async def handle(call):
            for eid in targets(call):
                data = {k: call.data[k] for k in fields if k in call.data}
                new = data.pop("hvac_mode", None) or data.pop("option", None) or state
                change(eid, new, **data)
        hass.services.async_register(domain, service, handle)

    simple("climate", "set_temperature", None, "temperature", "hvac_mode")
    simple("climate", "set_hvac_mode", None, "hvac_mode")
    simple("climate", "set_fan_mode", None, "fan_mode")
    simple("climate", "set_swing_mode", None, "swing_mode")
    simple("climate", "set_preset_mode", None, "preset_mode")
    simple("lock", "lock", "locked")
    simple("lock", "unlock", "unlocked")
    simple("select", "select_option", None, "option")
    simple("vacuum", "start", "cleaning")
    simple("vacuum", "pause", "paused")
    simple("vacuum", "stop", "idle")
    simple("vacuum", "return_to_base", "docked")
    simple("vacuum", "send_command", "cleaning")
    simple("vacuum", "set_fan_speed", None, "fan_speed")

    async def set_look(call):
        look.update({k: call.data[k] for k in ("time", "weather", "clock") if k in call.data})
        refresh()

    hass.services.async_register(DOMAIN, "look", set_look)

    hass.async_create_task(async_load_platform(hass, "camera", DOMAIN, {}, config))

    async def started(_):
        first_states()
        refresh()
        for select, option in {"vacuum_mode": "vac_and_mop", "vacuum_suction": "balanced", "vacuum_mop": "medium"}.items():
            await hass.services.async_call("input_select", "select_option", {"entity_id": f"input_select.{select}", "option": option})
        now = dt_util.now()
        for who, hours in {"alex": 2, "mom": 5, "dad": 3, "chris": 9, "emma": 7}.items():
            await hass.services.async_call("input_datetime", "set_datetime", {"entity_id": f"input_datetime.{who}_home_since", "timestamp": (now - timedelta(hours=hours)).timestamp()})
        for who, date in {"alex": "1990-04-12", "mom": "1962-09-03", "dad": "1960-11-21", "chris": "1993-06-08", "emma": "1997-08-17"}.items():
            await hass.services.async_call("input_datetime", "set_datetime", {"entity_id": f"input_datetime.{who}_birthday", "date": date})
        history()
        instance = get_instance(hass)
        await asyncio.sleep(2)
        await instance.async_block_till_done()
        await instance.async_add_executor_job(short_term, instance)
        async_track_time_interval(hass, refresh, timedelta(seconds=20))

    hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, started)
    return True
