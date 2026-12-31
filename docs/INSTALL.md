# Install

Tested with Home Assistant 2026.12. **Make a backup first**, and try the [demo](../README.md#-try-it-in-5-minutes) before your real home.

## 1. Install the cards

With [HACS](https://hacs.xyz), install: **button-card**, **card-mod**, **layout-card**, **mini-graph-card** and **kiosk-mode**.

Optional:
- **advanced-camera-card**, for the doorbell page on phones
- [**t90-map-card**](https://github.com/gdelagardelle/t90-map-card), for the 3D vacuum map

## 2. Change the settings to match your house

Do this before copying. See [Make it yours](CUSTOMISE.md). At least change the lights and people, or most tiles will say "unavailable".

## 3. Build the dashboards

```bash
pip install pyyaml
python dashboards/lamplight.py
```

The result is in `dashboards/out/`. Run this again after every change.

## 4. Copy the files

| From this repo | To your Home Assistant `config` folder |
|---|---|
| `dashboards/out/ll-*.json` | `lamplight/` |
| `dashboards/out/lovelace.yaml` | `lamplight/lovelace.yaml` |
| `www/lamplight/` | `www/lamplight/` |
| `dashboards/out/lamplight.yaml` and `themes/lamplight_clear.yaml` | `themes/` |
| the packages you want, see below | `packages/` |

| Package | Needed? | What it does |
|---|---|---|
| `lamplight_helpers` | Yes | Helpers the pages read and write |
| `lamplight_scripts` | Yes | Scenes, undo, vacuum, messages |
| `lamplight_templates` | Yes | Sensors for undo, effects and messages |
| `lamplight_automations_core` | Yes | Day and night theme, arrival times, vacuum page |
| `lamplight_templates_house` | Edit first | Light counts, forecast, battery forecast |
| `lamplight_frigate` | With Frigate | "Last seen" times |
| `lamplight_automations_tablet` | With Fully Kiosk | Doorbell on the wall tablet |
| `lamplight_automations_alerts` | Ideas to copy | Power cut, rain, battery and vacuum alerts |

## 5. Edit `configuration.yaml`

```yaml
homeassistant:
  packages: !include_dir_named packages

frontend:
  themes: !include_dir_merge_named themes
  extra_module_url:
    - /hacsfiles/lovelace-card-mod/card-mod.js

lovelace: !include lamplight/lovelace.yaml
```

If you already have a `lovelace:` section, copy the entries from `lovelace.yaml` under its `dashboards:` instead. Your other dashboards stay as they are.

## 6. Add the resources

Go to *Settings → Dashboards → ⋮ → Resources*. Add the Google Fonts line and each `/local/lamplight/...` line from [`dashboards/resources.yaml`](../dashboards/resources.yaml). HACS adds its own cards, so skip the `/local/community/...` lines.

After changing one of these files, raise its `?v=` number so browsers load the new one.

## 7. Restart and check

1. Run *Developer tools → YAML → Check configuration*, then restart.
2. Turn on the sun's **Solar elevation** sensor (`sensor.sun_solar_elevation`). It is off by default: *Settings → Devices & services → Sun*.
3. Open `/ll-tablet/home`.
4. See what is still missing:

```bash
HA_URL=http://homeassistant.local:8123 HA_TOKEN=your-long-lived-token python dashboards/check_entities.py
```

Create the token in your Home Assistant profile, under *Security*. Never commit it or share it.

## Wall tablet

The tablet was designed at 1280 × 800. In Fully Kiosk Browser, set the start address to `/ll-tablet/home?lltablet=1`. Add the Fully Kiosk integration, then replace `YOUR_TABLET_DEVICE_ID` in `lamplight_scripts.yaml` and the `wall_tablet` entity names.

## Remove it

Delete the `lovelace:` entries, the `lamplight*` packages and themes, `lamplight/` and `www/lamplight/`, then restart.
