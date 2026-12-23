from datetime import date

import pytest

from themes import THEMES, THEMES_BY_NAME, easter, next_dates, theme_for


@pytest.mark.parametrize(
    "day",
    [date(2000, 4, 23), date(2008, 3, 23), date(2024, 3, 31), date(2025, 4, 20), date(2038, 4, 25)],
)
def test_easter(day):
    assert easter(day.year) == day


@pytest.mark.parametrize(
    "name, day",
    [
        ("mardi-gras", date(2026, 2, 17)),
        ("mothers-day", date(2026, 5, 10)),
        ("memorial-day", date(2026, 5, 25)),
        ("memorial-day", date(2027, 5, 31)),
        ("fathers-day", date(2026, 6, 21)),
        ("labor-day", date(2026, 9, 7)),
        ("thanksgiving", date(2025, 11, 27)),
        ("thanksgiving", date(2029, 11, 22)),
    ],
)
def test_moving_holidays(name, day):
    assert THEMES_BY_NAME[name].holiday(day.year) == day


@pytest.mark.parametrize(
    "day, expected",
    [
        (date(2026, 11, 30), None),
        (date(2026, 9, 30), None),
        (date(2026, 10, 1), "halloween"),
        (date(2026, 11, 1), "diwali"),
        (date(2027, 6, 28), "independence-day"),
        (date(2026, 12, 1), "christmas"),
        (date(2026, 12, 25), "christmas"),
        (date(2026, 12, 26), "new-year"),
        (date(2027, 1, 1), "new-year"),
        (date(2027, 1, 2), None),
        (date(2027, 2, 14), "valentines"),
        (date(2027, 3, 28), "easter"),
        (date(2027, 7, 4), "independence-day"),
        (date(2027, 10, 31), "halloween"),
        (date(2027, 11, 25), "thanksgiving"),
        (date(2026, 12, 4), "hanukkah"),
        (date(2026, 12, 12), "hanukkah"),
        (date(2026, 12, 13), "christmas"),
        (date(2027, 12, 25), "christmas"),
        (date(2036, 1, 2), "hanukkah"),
        (date(2027, 2, 6), "lunar-new-year"),
        (date(2027, 10, 29), "diwali"),
        (date(2026, 11, 11), "veterans-day"),
        (date(2040, 11, 11), "veterans-day"),
        # Easter is Mar 23 in 2008, so its week overlaps St. Patrick's Day.
        (date(2008, 3, 17), "st-patricks"),
        (date(2008, 3, 18), "easter"),
    ],
)
def test_theme_for(day, expected):
    theme = theme_for(day)
    assert (theme.name if theme else None) == expected


def test_disabled_holiday_gives_way():
    enabled = tuple(t for t in THEMES if t.name != "hanukkah")
    assert theme_for(date(2026, 12, 8)).name == "hanukkah"
    assert theme_for(date(2026, 12, 8), enabled).name == "christmas"


def test_next_dates():
    christmas = THEMES_BY_NAME["christmas"]
    assert next_dates(christmas, date(2026, 12, 25)) == (date(2026, 12, 1), date(2026, 12, 25))
    assert next_dates(christmas, date(2026, 12, 26)) == (date(2027, 12, 1), date(2027, 12, 25))
    assert next_dates(THEMES_BY_NAME["diwali"], date(2040, 1, 1)) is None
