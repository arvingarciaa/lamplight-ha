# Features

## The living house
- The sun and its shadows follow the real sun position.
- Rain, clouds, stars and lightning follow your weather entity.
- Each room's windows light up when its lights are on.
- Moving light shows power going to and from solar, battery and grid.
- A speech bubble says what is happening in plain words.

**Preview any special day** by adding this to the address:

| Add | Shows |
|---|---|
| `?llfx=xmas` | Christmas |
| `?llfx=nye` | New Year fireworks |
| `?llfx=feb` | Valentine's Day |
| `?llfx=cny` | Lunar New Year |
| `?llfx=oct` | Halloween |
| `?llfx=mom` or `dad` | Mother's Day or Father's Day |
| `?llfx=bday` | A birthday |
| `?llday=life` | Visiting dogs, hens and birds |
| `?llsun=0.5` | The sun at midday (0 = sunrise, 1 = sunset) |

## Scenes with undo
The first tap saves the lights, then runs the scene. A gold ring circles the button until the lights really match. Tap again within 10 seconds to go back. Lights that someone changed in the meantime are left alone.

## Rooms
- **Mood bar:** Bright, Relax, Dim or Lights off in one tap. The current mood is gold.
- **Live room:** a drawing where each lamp is a button. The window shows the real sky, and the cat wakes up when the lights are bright.
- **Air conditioner:** tap the temperature as fast as you like. One command is sent after your last tap.
- **Bulb panel:** hold a smart bulb for brightness, warmth, colour and effects such as Candle, Sunset and Party.

## Energy
- Where the power came from, hour by hour.
- The last 14 days, with the highest and lowest day.
- A battery forecast that learns from your recent nights.

## Cameras (Frigate)
- Recent people, animals and cars. Tap one to watch it.
- A replay page with a timeline: drag to seek, pinch to zoom, jump to the next activity.

## Announcements
Call `script.tablet_announce` from any automation:

```yaml
- action: script.turn_on
  target:
    entity_id: script.tablet_announce
  data:
    variables:
      kind: happy        # happy = fireworks, warn = amber, alert = red
      title: Parcel arrived!
      message: Check the basket at the gate.
      icon: "📦"
      seconds: 30
```

Messages wait for the doorbell page to finish, and stay quiet from 10 PM to 7 AM unless you set `anytime: true`.

## Small things
- Swiping back closes a panel instead of leaving the page.
- A closed pop-up never leaves the page stuck without scrolling.
- The tablet turns into a dim clock late at night.
- An unanswered tap never leaves a button stuck.
