# Troubleshooting

| What you see | What to do |
|---|---|
| "Custom element doesn't exist" | A card or resource is missing. Check *Settings → Dashboards → Resources*, then reload with Ctrl+F5. |
| Tiles say "unavailable" or show "–" | The entity name is not yours yet. Run `python dashboards/check_entities.py`. |
| The house stays invisible | It waits for card-mod. Add card-mod under `extra_module_url`, not only as a resource. |
| The house is always dark, or the sun does not move | Turn on `sensor.sun_solar_elevation`. It is off by default. |
| No weather forecast | Change `weather.forecast_home` to your weather entity in the generator and in `lamplight_templates_house.yaml`. |
| Scene buttons do nothing | Check that `lamplight_scripts` and `lamplight_templates` are both loaded. |
| A change does not show | Build again, copy the files, refresh the page, and raise `?v=` for JavaScript files. |
| "Install t90-map-card" on the vacuum page | That card is optional. Install it, or delete the map from the generator. |
| Recordings do not open | The replay page needs the Frigate integration and the Frigate app on Home Assistant OS. Outside of Home Assistant OS, preview pictures do not load. |
| The header and sidebar are gone | That is kiosk-mode. Add `?disable_km` to the address to bring them back. |
| The tablet is slow | Older tablets struggle with the blurred, animated house. Use `/ll-family/home` there instead. |

## Questions

**Can I use only one part?** Yes. Each file in `www/lamplight/` is a separate card. The comment at the top says what it does.

**Do I have to use Python?** Only to build. Home Assistant just reads the JSON that comes out.

**Can I edit in the visual editor?** No. These are YAML-mode dashboards, so change the generator instead.

**Does it send my data anywhere?** The files in this repo contain no tracking. Your browser loads one font from Google Fonts. Remove that line from the resources to stop it.

**Is it safe to put the demo online?** No. The demo is made to open easily on your own computer. Never copy its `configuration.yaml` or `lamplight_demo` to a real home.
