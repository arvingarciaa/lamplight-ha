"""Lists every entity the built dashboards use. With HA_URL and HA_TOKEN set, shows only the ones your Home Assistant lacks.

    python dashboards/check_entities.py
    HA_URL=http://homeassistant.local:8123 HA_TOKEN=<long-lived token> python dashboards/check_entities.py
"""
import glob, json, os, re, sys, urllib.request

DOMAINS = ("binary_sensor|button|camera|climate|image|input_boolean|input_datetime|input_select|input_text|light|lock|media_player|"
           "person|script|select|sensor|sun|switch|vacuum|weather")
files = glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "ll-*.json"))
if not files:
    sys.exit("Build first: python dashboards/lamplight.py")
used = {}
for path in files:
    text = open(path, encoding="utf-8").read()
    for entity in re.findall(rf"(?<![\w./-])((?:{DOMAINS})\.[a-z0-9_]*[a-z0-9])(?![\w(.])", text):
        used.setdefault(entity, set()).add(os.path.basename(path)[:-5])

have = set()
if os.environ.get("HA_URL"):
    request = urllib.request.Request(os.environ["HA_URL"].rstrip("/") + "/api/states", headers={"Authorization": "Bearer " + os.environ["HA_TOKEN"]})
    have = {state["entity_id"] for state in json.load(urllib.request.urlopen(request, timeout=15))}
services = {f"{d}.{s}" for d in DOMAINS.split("|") for s in ("turn_on", "turn_off", "toggle", "select_option", "set_value", "press")}
missing = sorted(set(used) - have - services)
for entity in missing:
    print(f"{entity:62} {', '.join(sorted(used[entity]))}")
print(f"\n{len(missing)} {'missing' if have else 'used'} of {len(set(used) - services)}")
