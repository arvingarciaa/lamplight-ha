<div align="center">

# 🏮 Lamplight

### A Home Assistant dashboard where your house is alive

The sun moves across the roof. Windows glow when you switch on a light. Rain falls when it rains.<br>
And on New Year's Eve, it throws a party.

<img src="docs/images/hero.webp" width="900" alt="The Lamplight tablet dashboard going from a sunny day to rain, then night, then New Year fireworks">

![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.12-41BDF5?logo=homeassistant&logoColor=white)
![Licence](https://img.shields.io/badge/licence-MIT-34d399)
![Dashboards](https://img.shields.io/badge/dashboards-7-a78bfa)

**[Try the demo](#-try-it-in-5-minutes)** · **[Install](docs/INSTALL.md)** · **[Make it yours](docs/CUSTOMISE.md)** · **[Features](docs/FEATURES.md)** · **[Help](docs/TROUBLESHOOTING.md)**

</div>

---

## ✨ What makes it different

| | |
|---|---|
| 🏠 **A living house** | A 3D picture of a home, blended into the page. Real sun position, real weather, windows that light up with your rooms, and power flowing between solar, battery and grid. |
| ↩️ **Scenes you can undo** | Tap a scene, change your mind, tap again within 10 seconds. Every light goes back to how it was. |
| 🛏️ **A room you can touch** | The bedroom card is a drawing of the room. Tap the lamp to switch the lamp. There is a sleeping cat. You can pet the cat. |
| 📱 **One design, seven dashboards** | A wall tablet, a shared family view, and a personal phone dashboard for each person, all generated from one Python file. |
| 📣 **A tablet that speaks up** | Full-screen messages for a parcel, rain on the way, a power cut or a stuck vacuum. |
| 🔋 **Energy in plain words** | "Solar is charging the battery." "Battery may run out around 4 AM." No chart reading needed. |

## 📸 Tour

### Day, night and rain
The theme follows the sun, and the page follows the weather.

<p>
<img src="docs/images/tablet-day.webp" width="49%" alt="Tablet home on a sunny day">
<img src="docs/images/tablet-night.webp" width="49%" alt="Tablet home at night, with windows glowing">
</p>

### On your phone
Your own room comes first: moods, air conditioner, then the house. Hold a lamp for brightness, colour and effects.

<img src="docs/images/phones.webp" width="100%" alt="Four phone screens: home, the live bedroom, air conditioner controls and bulb controls">

### Energy
Each bar is one hour. Its colours show where the power came from.

<img src="docs/images/tablet-energy.webp" width="100%" alt="Energy page with power sources per hour and battery level">

### Security, weather, vacuum and lights
<p>
<img src="docs/images/tablet-security.webp" width="49%" alt="Security page with recent people, animals and cars">
<img src="docs/images/tablet-weather.webp" width="49%" alt="Weather page with forecast, sun path and moon phase">
<img src="docs/images/tablet-vacuum.webp" width="49%" alt="Vacuum page with routines and rooms">
<img src="docs/images/tablet-lights.webp" width="49%" alt="Lights page with one tile per room">
</p>

### Announcements and special days
Christmas, New Year, Valentine's, Lunar New Year, birthdays and more each bring their own show.

<p>
<img src="docs/images/tablet-announce.webp" width="49%" alt="Full-screen message: Parcel arrived!">
<img src="docs/images/tablet-fireworks.webp" width="49%" alt="New Year fireworks over the house">
</p>

> Every screenshot comes from the included demo, with made-up people and data. The camera pictures are drawings.

## 🚀 Try it in 5 minutes

The demo is a make-believe house with fake lights, cameras, solar and weather. **It needs no smart devices and does not touch your real Home Assistant.**

You need Docker, Python 3 with PyYAML, and a Bash shell (Linux, macOS or WSL).

```bash
git clone https://github.com/arvingarciaa/lamplight-ha.git
cd lamplight-ha
pip install pyyaml
bash demo/start.sh
docker compose -f demo/docker-compose.yml up
```

Create an account when Home Assistant asks, then open:

| Page | Address |
|---|---|
| Wall tablet | http://localhost:8123/ll-tablet/home |
| Phone (make the window narrow) | http://localhost:8123/ll-alex/home |
| New Year fireworks | http://localhost:8123/ll-tablet/home?llfx=nye |
| Christmas | http://localhost:8123/ll-tablet/home?llfx=xmas |

**Change the time and weather:** go to *Developer tools → Actions* and run `lamplight_demo.look` with, for example, `time: night` and `weather: pouring`.

## 🏡 Use it at home

Lamplight is a **starting point, not a one-click install**. It was built around one house, so the entity names, rooms and house picture in this repo are placeholders for yours. If you can edit YAML and a Python list, you can make it your own.

1. **[Install](docs/INSTALL.md)**: cards, files and `configuration.yaml`.
2. **[Make it yours](docs/CUSTOMISE.md)**: people, rooms, lights, scenes and the house picture.
3. **Check your work**: `python dashboards/check_entities.py` lists what your Home Assistant does not have yet.

### What works with what

| You have | You get |
|---|---|
| Any lights or switches | Rooms, scenes with undo, glowing windows, live room |
| A weather integration | Weather page, rain on the house, "bring an umbrella" |
| Solar inverter and battery | Energy page, power flow, battery forecast |
| [Frigate](https://frigate.video) and MQTT | Recent activity, camera replay, person and car badges |
| Roborock vacuum | Vacuum page, routines, room picking |
| Android tablet with [Fully Kiosk](https://www.fully-kiosk.com) | Doorbell pop-up, announcements |

Missing something? Remove that page from the generator. The rest keeps working.

## 🧩 How it works

```mermaid
flowchart LR
    A["dashboards/lamplight.py<br>rooms, people, scenes, design"] --> B["7 dashboards<br>as JSON"]
    P["packages/<br>scripts, helpers, alerts"] --> H((Home<br>Assistant))
    B --> H
    W["www/lamplight/<br>cards and house art"] --> H
    T["themes/<br>day and night"] --> H
```

One Python file writes every dashboard, so a design change lands everywhere at once.

| Folder | What is inside |
|---|---|
| `dashboards/` | The generator, its data and the entity checker |
| `packages/` | Scripts, helpers, template sensors and automations |
| `www/lamplight/` | Custom cards, sounds and the house pictures |
| `themes/` | A small extra theme. The day and night themes are written by the generator |
| `demo/` | The make-believe house |
| `docs/` | Guides |

## 🙋 Help and ideas

Start with [Troubleshooting](docs/TROUBLESHOOTING.md). Still stuck? Open an issue with your Home Assistant version, the page, and any red text from the browser console. **Remove tokens, addresses and camera pictures first.**

Pull requests are welcome. Built your own house picture? Please share it.

## 📄 Licence

[MIT](LICENSE). Other people's work is listed in [THIRD_PARTY.md](THIRD_PARTY.md). Lamplight is not affiliated with Home Assistant.
