# UnicornClock

A MicroPython clock and calendar for the **Pimoroni Galactic Unicorn**. Choose animated time effects, show the date and weekday, and let the onboard light sensor adjust the display brightness.

![Close-up of UnicornClock showing the date and yellow time digits](docs/images/clock-closeup.jpg)

![Galactic Unicorn board running UnicornClock with purple time digits](docs/images/clock-board.jpg)

These photos show the clock before the weekday indicator was added.

## Features

- Wi-Fi connection and NTP time synchronisation at startup.
- US Central time with automatic selection of CST (UTC−6) or CDT (UTC−5) when synchronising.
- Four layouts: calendar left, calendar right, centred time with seconds, or centred time without seconds.
- 12-hour or 24-hour time. In 12-hour mode, the leading hour zero is hidden; no AM/PM label is displayed.
- Eleven selectable effects, including sliding digits, rainbows, six solid colors, and an hourly color cycle.
- A date widget with a red banner and a two-pixel weekday indicator that follows the time color.
- Automatic brightness with sensor averaging, a stability delay, and gradual transitions; manual brightness is available on the device.
- Layout, effect, and 12/24-hour settings saved after five seconds without changes and restored at startup.
- Reusable clock, calendar, font, effect, positioning, and brightness helpers for your own programs.

## Hardware and firmware

Use a [Pimoroni Galactic Unicorn](https://shop.pimoroni.com/products/galactic-unicorn) with its Pico W and Pimoroni's MicroPython firmware for Galactic Unicorn. The firmware must provide `galactic`, `picographics`, `machine`, `network`, `ntptime`, and `uasyncio`.

The Galactic Unicorn is the tested target. Cosmic Unicorn support is a work in progress; this example uses the Galactic display and controls directly.

## Install and run

1. Install the appropriate [Pimoroni MicroPython firmware](https://github.com/pimoroni/pimoroni-pico/releases) on the device if needed.
2. Download or clone this repository. With [Thonny](https://thonny.org/) or another MicroPython file tool, copy `main.py`, `example.py`, and the entire `unicornclock/` folder to the device's filesystem root. Documentation, photos, and tests can stay on your computer.
3. Create `secrets.py` on the device with your Wi-Fi credentials:

   ```python
   WLAN_SSID = "Your Wi-Fi network"
   WLAN_PASSWORD = "Your Wi-Fi password"
   ```

   Keep this file private. It is excluded from Git.

4. Configure the timezone if US Central is unsuitable (see below).
5. Restart the device. `main.py` calls the example automatically. You can also run `main.py` from Thonny.

At startup the example sets the processor to 200 MHz and shows connection progress: **red** for starting, **blue** while waiting for Wi-Fi, **orange** while setting the time, then **green** when complete. It waits for Wi-Fi before displaying the clock, so check credentials and network availability if the blue progress continues. Errors are visible in the serial console.

### Timezone and daylight saving

The example calls `set_time(central_utc_offset())` during startup. `central_utc_offset()` uses the current US Central rules: daylight saving starts on the second Sunday in March and ends on the first Sunday in November. The local weekday is adjusted along with the date and time.

For a fixed offset, replace that call in `wlan_connection()` with, for example:

```python
set_time(utc_offset=0)  # UTC
```

For another region with daylight saving, supply your own offset calculation. Time is synchronised and the offset is selected **at startup**, with no scheduled resynchronisation. Restart the clock after a daylight-saving transition to apply the new offset.

## On-device controls

| Button | Action |
| --- | --- |
| A | Cycle through the four layouts |
| B | Cycle through the eleven effects |
| C | Toggle 12-hour / 24-hour time |
| D | Toggle automatic / manual brightness |
| Brightness − | Lower manual brightness by 5 percentage points |
| Brightness + | Raise manual brightness by 5 percentage points |

The layout order is calendar left with time right, calendar right with time left, centred time with seconds, then centred time without seconds. Both calendar layouts show seconds.

Brightness buttons are disabled while automatic brightness is enabled. Automatic mode averages five sensor readings, requires a changed target to stay stable for one second, and approaches that target gradually. Its default brightness range is 6–31%, between sensor readings of 15 and 21; tune the constants in `unicornclock/brightness.py` for your room. Manual mode clamps brightness to 0–100% and starts with a configured level of 50%.

The layout (`mode`), effect (`effect`), and hour format (`am_pm_mode`) are saved to `demo.json` after five seconds without another change. Brightness mode and manual level are not saved; startup uses automatic brightness. To reset saved display preferences, delete `demo.json` from the device and restart.

## Weekday indicator

The date's red banner is **12 pixels wide and 3 pixels high**. Two pixels in its center row use the time color to mark the day. All remaining banner pixels stay red.

Columns below are numbered **1–12 from left to right**, matching the supplied illustration:

| Day | Highlighted columns |
| --- | --- |
| Sunday | 1–2 |
| Monday | 2–3 |
| Tuesday | 4–5 |
| Wednesday | 6–7 |
| Thursday | 8–9 |
| Friday | 10–11 |
| Saturday | 11–12 |

The pair refreshes with each clock frame, so it follows the hourly color cycle and moving rainbow. It moves to the next day's position at local midnight and appears in both calendar layouts. The clock-only layouts omit the calendar and indicator.

Solid and hourly cycle effects use their current digit color. Effects with several simultaneous colors use the **hour-units digit** as a reference: white in the simple effect, the digit's color in the character rainbow, or the first lit pixel's color in pixel rainbows. When the selected color matches the red banner, the pair blends into it.

## Clock effects

Button B cycles through these effects in order:

| Effect | Appearance |
| --- | --- |
| Simple | Grey hour/minute/second tens, white units, red separators |
| Character rainbow + slide | Each digit has a rainbow color; changed digits slide down |
| Pixel rainbow + slide | Rainbow colors vary across pixel columns; changed digits slide down |
| Moving rainbow | A continuously moving rainbow across the time, with white separators |
| Red | Red digits with white separators |
| Orange | Orange digits with white separators |
| Yellow | Yellow digits with white separators |
| Green | Green digits with white separators |
| Blue | Blue digits with white separators |
| Purple | Purple digits with white separators |
| Hourly color cycle | Smoothly blends through a shuffled order of red, orange, yellow, green, blue, and purple over an hour, with white separators |

The hourly cycle briefly previews white and its shuffled palette when it starts, and reshuffles the palette at each hour change.

## Use the library

Effects are mixins combined with `Clock`. This example shows a moving rainbow with a matching weekday indicator. It assumes the device's RTC has already been set, for example using `set_time()` after connecting to Wi-Fi.

```python
import uasyncio as asyncio
from galactic import GalacticUnicorn
from picographics import DISPLAY_GALACTIC_UNICORN, PicoGraphics

from unicornclock import Brightness, Clock, Position
from unicornclock.effects import RainbowMoveEffect
from unicornclock.widgets import Calendar


class RainbowClock(RainbowMoveEffect, Clock):
    pass


galactic = GalacticUnicorn()
graphics = PicoGraphics(DISPLAY_GALACTIC_UNICORN)
calendar = Calendar(galactic, graphics, x=Position.LEFT)


def draw_calendar():
    calendar.weekday_color = clock.get_indicator_color()
    calendar.draw_all()


clock = RainbowClock(
    galactic,
    graphics,
    x=Position.RIGHT,
    show_seconds=False,
    callback_before_update=draw_calendar,
)


async def run():
    brightness = Brightness(galactic)
    asyncio.create_task(brightness.run())
    await clock.run()


asyncio.run(run())
```

`callback_before_update` is synchronous and runs immediately before each rendered frame is sent to the LEDs, including animation frames. Draw companion widgets there to keep their colors in step with the clock. This setup does not need a separate `calendar.run()` task.

For a standalone calendar, pass a pen as `weekday_color` and use `calendar.run()`, which refreshes every 30 seconds. Leaving `weekday_color=None` keeps the banner solid. RTC weekday values follow MicroPython's convention: Monday is 0 and Sunday is 6.

Additional options:

- `Clock`: `x`, `y`, `show_seconds`, `am_pm_mode`, `font_color`, `background_color`, `font`, `rtc`, `space_between_char`, `callback_hour_change`, and `callback_before_update`.
- `Calendar`: `x`, `y`, `background_color`, `banner_color`, `day_color`, `rtc`, and `weekday_color`.
- `Position.LEFT`, `Position.CENTER`, and `Position.RIGHT`, or numeric coordinates, control horizontal placement.
- `Brightness(galactic, level=50, mode=Brightness.MODE_AUTO)` supports automatic and manual operation.

Custom effects can override `get_indicator_color()` to return the PicoGraphics pen the weekday pair should use. Explore [effects.py](unicornclock/effects.py), [widgets.py](unicornclock/widgets.py), and [fonts.py](unicornclock/fonts.py) to extend the display.

## Development

On a computer, check Python syntax and run the rendering regression tests with:

```sh
python -m compileall -q example.py main.py unicornclock tests
python -m unittest discover -s tests -v
```

The tests replace hardware APIs with fakes and cover weekday placement, banner clearing, effect color matching, frame callbacks, and local weekday changes across timezone boundaries. CI runs syntax validation and these tests. Check the final result on a Galactic Unicorn as well.

Follow `flake8` and `isort` conventions when contributing, and use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) for commit messages.

## License

[MIT](LICENSE).
