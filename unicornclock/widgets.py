import uasyncio as asyncio

from .common import Clip, ClockMixin, Position


class Calendar(ClockMixin):
    """Calendar widget

    Draw a calendar frame with the day
    """

    width = 12
    height = 11
    banner_height = 3

    def __init__(
            self,
            galactic,
            graphics,
            x=0,
            y=0,
            background_color=None,
            banner_color=None,
            day_color=None,
            rtc=None,
            weekday_color=None,
        ):
        self.galactic = galactic
        self.graphics = graphics
        self.background_color = background_color
        self.banner_color = banner_color
        self.day_color = day_color
        self.weekday_color = weekday_color

        if self.background_color is None:
            self.background_color = self.graphics.create_pen(255, 255, 255)

        if self.banner_color is None:
            self.banner_color = self.graphics.create_pen(255, 0, 0)

        if self.day_color is None:
            self.day_color = self.graphics.create_pen(0, 0, 255)

        self.set_position(x, y)

        if rtc is None:
            import machine
            rtc = machine.RTC()
        self.rtc = rtc

    def get_day(self):
        _, _, day, _, _, _, _, _ = self.rtc.datetime()
        return day

    def draw_frame(self):
        with Clip(self.graphics, self.x, self.y, self.width, self.height):
            self.graphics.set_pen(self.banner_color)
            self.graphics.rectangle(self.x, self.y, self.width,
                                    self.banner_height)

            self.graphics.set_pen(self.background_color)
            self.graphics.rectangle(self.x, self.y + self.banner_height,
                                    self.width,
                                    self.height - self.banner_height)

    def draw_day(self, day):
        width = self.graphics.measure_text(day, 1)

        # We are trying to center the day
        offset = 0
        if width < 6:
            offset = 3
        elif width < 7:
            offset = 2
        elif width in (8, 9):
            offset = 1

        self.graphics.set_pen(self.day_color)
        self.graphics.text(day, self.x + 1 + offset, self.y + 3, -1, 1)

    def draw_weekday(self):
        """Highlight weekdays with two LEDs and weekends with one."""
        if self.weekday_color is None:
            return
        weekday = self.rtc.datetime()[3]
        # Monday through Sunday, matching the supplied 12-column layout.
        start, width = (
            (1, 2), (3, 2), (5, 2), (7, 2), (9, 2), (11, 1), (0, 1),
        )[weekday]
        with Clip(self.graphics, self.x, self.y, self.width,
                  self.banner_height):
            self.graphics.set_pen(self.weekday_color)
            self.graphics.rectangle(self.x + start, self.y + 1, width, 1)

    def draw_all(self, day=None):
        self.draw_frame()
        self.draw_weekday()

        self.draw_day(str(day if day else self.get_day()))

    async def run(self):
        while True:
            self.draw_all()

            self.galactic.update(self.graphics)

            await asyncio.sleep(30)
