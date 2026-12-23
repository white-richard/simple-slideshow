"""Holiday themes and their dates."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]


@dataclass(frozen=True)
class Theme:
    name: str
    holiday: Callable[[int], date | None]  # Year -> date
    days_before: int  # Theme runs this many days up to the holiday
    bar_color: RGBA
    accent: RGB
    tint: RGB
    shapes: tuple[str, ...] = ()  # Names from decorations.SHAPES
    shape_colors: tuple[RGB, ...] = ()
    drift: tuple[float, float] = (0, 1)  # (right, down)
    spin: bool = False
    density: float = 1
    lights: tuple[RGB, ...] = ()
    fireworks: tuple[RGB, ...] = ()


def fixed(month: int, day: int) -> Callable[[int], date]:
    return lambda year: date(year, month, day)


def easter(year: int) -> date:
    """Western Easter (anonymous Gregorian algorithm)."""
    a, (b, c) = year % 19, divmod(year, 100)
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    month, day = divmod(h + m - 7 * n + 114, 31)
    return date(year, month, day + 1)


MON, THU, SUN = 0, 3, 6


def nth_weekday(month: int, weekday: int, n: int) -> Callable[[int], date]:
    def holiday(year: int) -> date:
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))

    return holiday


def mardi_gras(year: int) -> date:
    return easter(year) - timedelta(days=47)


def memorial_day(year: int) -> date:
    """Last Monday of May."""
    end = date(year, 5, 31)
    return end - timedelta(days=end.weekday())


def listed(*days: str) -> Callable[[int], date | None]:
    """Holidays on other calendars, one date per year from 2026 (extend after 2035)."""
    dates = dict(enumerate(map(date.fromisoformat, days), start=2026))
    return dates.get


lunar_new_year = listed(
    "2026-02-17", "2027-02-06", "2028-01-26", "2029-02-13", "2030-02-03",
    "2031-01-23", "2032-02-11", "2033-01-31", "2034-02-19", "2035-02-08",
)  # fmt: skip
diwali = listed(
    "2026-11-08", "2027-10-29", "2028-10-17", "2029-11-05", "2030-10-26",
    "2031-11-14", "2032-11-02", "2033-10-22", "2034-11-10", "2035-10-30",
)  # fmt: skip
# Last day; can fall in January
hanukkah = listed(
    "2026-12-12", "2028-01-01", "2028-12-20", "2029-12-09", "2030-12-28",
    "2031-12-17", "2032-12-05", "2033-12-24", "2034-12-14", "2036-01-02",
)  # fmt: skip

WHITE = (255, 255, 255)
GOLD = (255, 205, 90)
RED = (235, 60, 65)
BLUE = (75, 120, 255)
GREEN = (60, 185, 90)

THEMES = (
    Theme(
        name="new-year",
        holiday=fixed(1, 1),
        days_before=6,
        bar_color=(16, 16, 36, 185),
        accent=GOLD,
        tint=(24, 22, 60),
        shapes=("confetti",),
        shape_colors=(GOLD, (225, 225, 235), (130, 160, 255)),
        spin=True,
        fireworks=(GOLD, (235, 235, 255), (130, 160, 255)),
    ),
    Theme(
        name="lunar-new-year",
        holiday=lunar_new_year,
        days_before=7,
        bar_color=(110, 14, 18, 185),
        accent=GOLD,
        tint=(120, 20, 20),
        shapes=("lantern",),
        density=0.35,
        shape_colors=((215, 35, 40), (235, 70, 45)),
        drift=(0, -1),
        fireworks=(GOLD, (255, 90, 70)),
    ),
    Theme(
        name="mardi-gras",
        holiday=mardi_gras,
        days_before=4,
        bar_color=(58, 20, 84, 185),
        accent=GOLD,
        tint=(70, 25, 100),
        shapes=("confetti",),
        shape_colors=((150, 70, 210), GREEN, GOLD),
        spin=True,
        lights=((165, 80, 235), GREEN, GOLD),
    ),
    Theme(
        name="valentines",
        holiday=fixed(2, 14),
        days_before=6,
        bar_color=(84, 14, 38, 180),
        accent=(255, 150, 175),
        tint=(120, 20, 55),
        shapes=("heart",),
        shape_colors=((235, 60, 95), (255, 135, 165), (255, 195, 210)),
        drift=(0, -1),
    ),
    Theme(
        name="st-patricks",
        holiday=fixed(3, 17),
        days_before=6,
        bar_color=(10, 60, 34, 180),
        accent=GOLD,
        tint=(12, 85, 45),
        shapes=("shamrock",),
        shape_colors=((45, 150, 75), (85, 185, 100), (30, 120, 65)),
        spin=True,
    ),
    Theme(
        name="easter",
        holiday=easter,
        days_before=7,
        bar_color=(78, 56, 104, 175),
        accent=(255, 225, 140),
        tint=(130, 105, 160),
        shapes=("petal", "petal", "egg"),
        shape_colors=((255, 195, 215), (195, 180, 240), (170, 225, 205), (255, 232, 160)),
        spin=True,
    ),
    Theme(
        name="mothers-day",
        holiday=nth_weekday(5, SUN, 2),
        days_before=2,
        bar_color=(100, 40, 70, 175),
        accent=(255, 190, 210),
        tint=(140, 70, 100),
        shapes=("flower",),
        shape_colors=((255, 170, 195), (250, 215, 225), (205, 165, 235)),
        spin=True,
    ),
    Theme(
        name="memorial-day",
        holiday=memorial_day,
        days_before=3,
        bar_color=(16, 28, 74, 185),
        accent=WHITE,
        tint=(18, 30, 85),
        lights=(RED, WHITE, BLUE),
    ),
    Theme(
        name="juneteenth",
        holiday=fixed(6, 19),
        days_before=2,
        bar_color=(90, 16, 22, 185),
        accent=GREEN,
        tint=(60, 24, 20),
        shapes=("star",),
        shape_colors=((215, 45, 50), GREEN, GOLD),
        spin=True,
        lights=(RED, GREEN, GOLD),
    ),
    Theme(
        name="fathers-day",
        holiday=nth_weekday(6, SUN, 3),
        days_before=2,
        bar_color=(18, 44, 66, 185),
        accent=(120, 185, 225),
        tint=(25, 60, 90),
        shapes=("tie",),
        density=0.5,
        shape_colors=((60, 110, 165), (150, 55, 60), (55, 130, 120)),
        spin=True,
    ),
    Theme(
        name="independence-day",
        holiday=fixed(7, 4),
        days_before=6,
        bar_color=(16, 28, 74, 185),
        accent=(225, 60, 70),
        tint=(18, 30, 85),
        lights=(RED, WHITE, BLUE),
        fireworks=((255, 80, 80), WHITE, (100, 145, 255)),
    ),
    Theme(
        name="labor-day",
        holiday=nth_weekday(9, MON, 1),
        days_before=3,
        bar_color=(16, 28, 74, 185),
        accent=RED,
        tint=(18, 30, 85),
        shapes=("star",),
        shape_colors=(RED, WHITE, BLUE),
        spin=True,
    ),
    Theme(
        name="halloween",
        holiday=fixed(10, 31),
        days_before=30,
        bar_color=(34, 16, 48, 195),
        accent=(255, 130, 30),
        tint=(55, 20, 70),
        shapes=("bat",),
        shape_colors=((18, 12, 26), (42, 24, 58)),
        drift=(1, -0.15),
        density=0.25,
        lights=((255, 125, 25), (165, 80, 235)),
    ),
    Theme(
        name="diwali",
        holiday=diwali,
        days_before=7,
        bar_color=(88, 24, 60, 185),
        accent=(255, 170, 50),
        tint=(110, 40, 70),
        shapes=("diya",),
        density=0.5,
        shape_colors=((190, 85, 40), (170, 45, 80)),
        drift=(0, -1),
        lights=((255, 170, 50), (255, 110, 60), (235, 90, 170)),
        fireworks=(GOLD, (255, 130, 60), (235, 100, 180)),
    ),
    Theme(
        name="veterans-day",
        holiday=fixed(11, 11),
        days_before=2,
        bar_color=(16, 28, 74, 185),
        accent=GOLD,
        tint=(18, 30, 85),
        lights=(RED, WHITE, BLUE),
    ),
    Theme(
        name="thanksgiving",
        holiday=nth_weekday(11, THU, 4),
        days_before=7,
        bar_color=(82, 38, 14, 185),
        accent=(240, 170, 70),
        tint=(110, 55, 18),
        shapes=("leaf",),
        shape_colors=((205, 85, 35), (230, 150, 45), (160, 50, 35), (140, 95, 45)),
        drift=(0.35, 1),
        spin=True,
    ),
    Theme(
        name="hanukkah",
        holiday=hanukkah,
        days_before=8,
        bar_color=(16, 36, 92, 185),
        accent=(205, 220, 245),
        tint=(20, 50, 120),
        shapes=("star-of-david",),
        shape_colors=((120, 165, 255), (225, 232, 250), GOLD),
        lights=(BLUE, WHITE, GOLD),
    ),
    Theme(
        name="christmas",
        holiday=fixed(12, 25),
        days_before=24,
        bar_color=(98, 16, 24, 185),
        accent=GOLD,
        tint=(16, 64, 40),
        shapes=("snow", "snow", "snow", "snowflake"),
        shape_colors=(WHITE, (225, 238, 255)),
        drift=(0.12, 1),
        lights=((235, 50, 50), (60, 200, 90), GOLD, (80, 140, 255)),
    ),
)

THEMES_BY_NAME = {theme.name: theme for theme in THEMES}


def theme_for(today: date, themes: tuple[Theme, ...] = THEMES) -> Theme | None:
    """Today's theme, if any. When two overlap, the sooner holiday wins."""
    active = []
    for theme in themes:
        # Neighboring years: some themes cross January 1.
        for year in (today.year - 1, today.year, today.year + 1):
            day = theme.holiday(year)
            if day and 0 <= (day - today).days <= theme.days_before:
                active.append((day, theme))
    return min(active, key=lambda item: item[0])[1] if active else None


def next_dates(theme: Theme, today: date) -> tuple[date, date] | None:
    """First and last day of the theme's current or next run."""
    for year in range(today.year - 1, today.year + 3):
        day = theme.holiday(year)
        if day and day >= today:
            return day - timedelta(days=theme.days_before), day
    return None
