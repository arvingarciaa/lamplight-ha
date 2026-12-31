# Make it yours

Nearly everything is in [`dashboards/lamplight.py`](../dashboards/lamplight.py). After a change, run `python dashboards/lamplight.py` and copy `dashboards/out/ll-*.json` again. If you changed colours, copy `dashboards/out/lamplight.yaml` to `themes/` too.

## The lists to edit

| Look for | What it sets |
|---|---|
| `ROOMS` | Each room's name, icon, lights and colour |
| `GROUPS` | Rooms that have a Zigbee group, so all lights switch together |
| `SCENES` | Scene buttons and the script each one runs |
| `PEOPLE` | Name, avatar colour and own room |
| `CAMERAS` | Camera, name and Frigate name |
| `E` | Lock, vacuum, weather and solar entities |
| `BULBS` | Smart bulbs that open the colour panel when held |
| `BIRTHDAYS` | `"MM-DD": "Name"` for balloons and a banner |
| `T` and `DAY` | Night and day colours |

A room looks like this:

```python
"kitchen": ("Kitchen", "mdi:stove", ["switch.kitchen_left", "light.kitchen_strip"], "orange"),
```

**Rename with care.** The same entity names are used in `packages/`. Search and replace across the whole repo, then run `python dashboards/check_entities.py`.

## Add a scene

1. Add a script to `packages/lamplight_scripts.yaml`:

   ```yaml
   scene_movie:
     alias: Movie
     sequence:
     - action: light.turn_on
       target:
         entity_id: [light.sofa_lamp]
     - action: switch.turn_off
       target:
         entity_id: [switch.ceiling]
   ```

2. Add it to `SCENES`: `"movie": ("Movie", "mdi:movie", "violet", "script.scene_movie"),`
3. Add its key to `PHONE_SCENES`, the row of scene buttons on the phone and tablet Home.

The generator reads the script to learn which lights it touches, so undo and the "on" state work without extra setup. For that, use `light` or `switch` `turn_on` and `turn_off` with **entity ids written out**. Areas, labels, templates, `toggle` and scenes inside the script still run, but undo cannot see them. Name scenes by how they feel (Bright, Relax, Cozy), not by which lamp they use.

## Remove what you don't have

No solar, vacuum or cameras? Take it out in these places:

| Where | What to remove |
|---|---|
| `NAV_SETS` | The tab |
| `tablet_dash()`, `phone_common()`, `family_dash()` | The page |
| `glance_tiles()` | The tile on Home |
| `phone_home()` | `energy_strip(dash)`, or the tile in `info4` |

Then build. If a name is still used somewhere, Python tells you the line.

## Your own house picture

The included house is a sample. To use yours:

1. **Make the pictures.** Model your house in Blender or another 3D tool, or start from an illustration. Render the same view by day and by night, and save them in `www/lamplight/house/`:

   | File | Used by |
   |---|---|
   | `wide_day.webp`, `wide_night.webp` | Tablet Home. The sky is transparent |
   | `L_skymask.png` | White where the sky is, so the sun stays behind the house |

2. **Cut the lights.** For each room, save only its glowing windows as a transparent PNG named `L_<name>.png`.
3. **Set the positions.** Put each PNG's left, top and width, in percent of the picture, in `dashboards/data/house_layers.json`.
4. **Link rooms to layers** in `house_layers()` in the generator.
5. **Raise the version numbers** so browsers load the new pictures: `HOUSE_V`, and the `?v=6` after `wide_` in `blended_home()`.

This is the biggest job in the project. Start with day, night and two or three rooms. The sun-ray, glow and rain layers (`air_*`, `glow_*`, `L_sun_*`, `rain*`) also follow the shape of the sample house, so leave them out until you make your own.

> Thinking of sharing your version? A picture of your home, a floor plan and real room names can help someone recognise it.

## Your own floor plan

The vacuum map can show your floor in 3D with t90-map-card. Export the plan from that card to `dashboards/data/house_maps.json`. Git ignores this file, so it stays private.

## Phone messages

In `packages/lamplight_scripts.yaml`, `notify_people_home` has the list of phones. Change each `mobile_app_..._phone` to yours. There are four levels: `loud`, `real`, `normal` and `quiet`.
