"""Host-side rendering checks; hardware imports are replaced with small fakes."""
import asyncio
import builtins
import sys
import time
import types
import unittest
from unittest.mock import AsyncMock, patch


class RTC:
    value = (2025, 12, 28, 6, 1, 23, 45, 0)

    def datetime(self, value=None):
        if value is not None:
            self.value = value
        return self.value


class Graphics:
    def __init__(self, *args):
        self.pixels = {}
        self.clip = None

    def create_pen(self, *rgb):
        return rgb

    def set_pen(self, pen):
        self.pen = pen

    def set_clip(self, x, y, width, height):
        self.clip = (x, y, width, height)

    def remove_clip(self):
        self.clip = None

    def pixel(self, x, y):
        if self.clip:
            cx, cy, w, h = self.clip
            if not (cx <= x < cx + w and cy <= y < cy + h):
                return
        if 0 <= x < 53 and 0 <= y < 11:
            self.pixels[x, y] = self.pen

    def rectangle(self, x, y, width, height):
        for py in range(y, y + height):
            for px in range(x, x + width):
                self.pixel(px, py)

    def clear(self):
        self.rectangle(0, 0, 53, 11)

    def get_bounds(self):
        return 53, 11

    def measure_text(self, text, scale):
        return len(text) * 5

    def text(self, *args):
        pass


class Galactic:
    WIDTH = 53

    def update(self, graphics):
        if hasattr(self, 'check_frame'):
            self.check_frame(graphics)


sys.modules['uasyncio'] = asyncio
sys.modules['machine'] = types.SimpleNamespace(RTC=RTC, Pin=object, freq=lambda _: None)
sys.modules['ntptime'] = types.SimpleNamespace(settime=lambda: None)
sys.modules['network'] = types.SimpleNamespace()
sys.modules['galactic'] = types.SimpleNamespace(GalacticUnicorn=Galactic)
sys.modules['picographics'] = types.SimpleNamespace(
    DISPLAY_GALACTIC_UNICORN=0, PicoGraphics=Graphics)
sys.modules['secrets'] = types.SimpleNamespace(WLAN_SSID='', WLAN_PASSWORD='')
# MicroPython exposes this decorator as a builtin.
builtins.micropython = types.SimpleNamespace(native=lambda fn: fn)

import example  # noqa: E402
from unicornclock import Clock, Position  # noqa: E402
from unicornclock.effects import RainbowCharEffect  # noqa: E402
from unicornclock.utils import set_time  # noqa: E402
from unicornclock.widgets import Calendar  # noqa: E402


class WeekdayTests(unittest.TestCase):
    def test_all_days_positions_and_banner_reset(self):
        for x in (Position.LEFT, Position.RIGHT):
            g, hardware, rtc = Graphics(), Galactic(), RTC()
            calendar = Calendar(hardware, g, x=x, rtc=rtc,
                                weekday_color=(0, 255, 0))
            for weekday, columns in ((6, (0,)), (0, (1, 2)),
                                     (1, (3, 4)), (2, (5, 6)),
                                     (3, (7, 8)), (4, (9, 10)),
                                     (5, (11,)), (6, (0,))):
                rtc.value = (2025, 12, 28, weekday, 1, 23, 45, 0)
                calendar.draw_all()
                for row in range(3):
                    for col in range(12):
                        expected = ((0, 255, 0) if row == 1 and col in columns
                                    else (255, 0, 0))
                        self.assertEqual(g.pixels[calendar.x + col, row], expected)

    def test_optional_indicator_and_nonzero_origin(self):
        g = Graphics()
        calendar = Calendar(Galactic(), g, x=4, y=2, rtc=RTC())
        calendar.draw_all()
        self.assertEqual(g.pixels[4, 3], (255, 0, 0))
        calendar.weekday_color = (4, 5, 6)
        calendar.draw_all()
        self.assertEqual(g.pixels[4, 3], (4, 5, 6))
        self.assertEqual(g.pixels[5, 3], (255, 0, 0))
        self.assertEqual(g.pixels[6, 3], (255, 0, 0))

    def test_indicator_stays_date_blue_across_every_effect(self):
        for effect in example.effects:
            for position in (Position.LEFT, Position.RIGHT):
                g, hardware = Graphics(), Galactic()
                example.graphics = g
                calendar = Calendar(hardware, g, x=(Position.RIGHT if
                                    position == Position.LEFT else Position.LEFT),
                                    rtc=RTC())
                calendar.weekday_color = calendar.day_color
                def draw_calendar():
                    calendar.draw_all()
                clock = effect(hardware, g, x=position, rtc=RTC(),
                               am_pm_mode=True,
                               callback_before_update=draw_calendar)
                frames = []
                def check_frame(graphics):
                    color = graphics.pixels[calendar.x, 1]
                    self.assertEqual(color, (0, 0, 255))
                    self.assertEqual(color, calendar.day_color)
                    self.assertEqual(graphics.pixels[calendar.x + 1, 1], (255, 0, 0))
                    self.assertEqual(graphics.pixels[calendar.x + 2, 1], (255, 0, 0))
                    frames.append(color)
                hardware.check_frame = check_frame
                asyncio.run(clock.need_update(1, 23, 45))
                asyncio.run(clock.update_time(clock.format_time(1, 23, 45)))
                self.assertTrue(frames)
                # Exercise changing rainbow colors while the indicator stays blue.
                px, py = next(clock.iter_pixel('1'))
                origin = clock.x + clock.chars_bounds[1][1]
                start, _ = clock.chars_font_bounds['1']
                time_color = g.pixels[origin + px - start, py]
                if hasattr(clock, 'hue_offset'):
                    clock.hue_offset = 0.37
                    clock.full_update()
                    asyncio.run(clock.update_time(clock.format_time(1, 23, 46)))
                    if not isinstance(clock, RainbowCharEffect):
                        self.assertNotEqual(
                            time_color, g.pixels[origin + px - start, py])
                    self.assertEqual(frames[-1], (0, 0, 255))

    def test_example_uses_date_blue_without_reading_clock_color(self):
        g = Graphics()
        with patch('example.graphics', g), \
                patch('example.clock', None), \
                patch('example.Brightness') as brightness, \
                patch('example.wlan_connection'), \
                patch('example.asyncio.create_task',
                      side_effect=lambda coro: coro.close()), \
                patch('example.load_example', new_callable=AsyncMock) as load:
            brightness.return_value.run = AsyncMock()
            brightness.return_value.galactic.get_brightness.return_value = 0.1
            asyncio.run(example.example())
            draw_calendar = load.call_args.kwargs['callback_before_update']
            draw_calendar()
            self.assertEqual(g.pixels[0, 1], (0, 0, 255))
            self.assertEqual(g.pixels[1, 1], (255, 0, 0))
            self.assertEqual(g.pixels[2, 1], (255, 0, 0))

    def test_clock_only_has_no_calendar_callback(self):
        clock = Clock(Galactic(), Graphics(), rtc=RTC())
        self.assertIsNone(clock.callback_before_update)
        asyncio.run(clock.update_time('01:23'))

    def test_timezone_weekday_matches_local_date_across_boundaries(self):
        for utc, offset, expected in (
            ((2025, 12, 29, 0, 1, 0, 0, 0), -6, (2025, 12, 28, 6)),
            ((2025, 12, 28, 6, 23, 0, 0, 0), 2, (2025, 12, 29, 0)),
        ):
            rtc = RTC()
            rtc.value = utc
            host_mktime, host_localtime = time.mktime, time.localtime
            def mktime(value):
                return host_mktime(value[:7] + (0, -1))
            def localtime(value):
                return host_localtime(value)[:8]
            with patch('machine.RTC', return_value=rtc), \
                    patch('time.mktime', side_effect=mktime), \
                    patch('time.localtime', side_effect=localtime):
                set_time(offset)
            self.assertEqual(rtc.value[:4], expected)


if __name__ == '__main__':
    unittest.main()
