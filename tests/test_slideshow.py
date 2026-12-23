import importlib.util
import os
from pathlib import Path

import pytest
from PIL import Image

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame

from themes import THEMES

# The script's name has a hyphen, so it can't be imported normally.
_spec = importlib.util.spec_from_file_location(
    "simple_slideshow", Path(__file__).parent.parent / "simple-slideshow.py"
)
app = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(app)

COLORS = {"a": (200, 0, 0), "b": (0, 200, 0), "c": (0, 0, 200)}


@pytest.fixture
def photos(tmp_path):
    for name, color in COLORS.items():
        Image.new("RGB", (160, 90), color).save(tmp_path / f"{name}.png")
    return tmp_path


@pytest.fixture
def start(monkeypatch):
    monkeypatch.setattr(app, "WINDOWED_SIZE", (320, 180))
    shows = []

    def _start(directory, **options):
        options = {"theme": "off", "shuffle": False} | options
        show = app.Slideshow(app.Config(photos_dir=directory, **options))
        shows.append(show)
        return show

    yield _start
    for show in shows:
        show._worker.shutdown()
    pygame.quit()


def shown(show):
    """Name of the photo on screen, judged by its pixels rather than the index."""
    center = show.current.get_rect().center
    pixel = show.current.get_at(center)[:3]
    return min(COLORS, key=lambda n: sum(abs(a - b) for a, b in zip(COLORS[n], pixel, strict=True)))


def test_navigation_wraps_and_shows_the_right_photo(photos, start):
    show = start(photos)
    seen = [shown(show)]
    for step in (1, 1, 1, -1, -1, 1, -1, -1):
        show._go(step)
        seen.append(shown(show))
    assert "".join(seen) == "abcacbcba"


@pytest.mark.parametrize("bad", ["0", "aa", "bb", "d"])
@pytest.mark.parametrize("step, expected", [(1, "abcab"), (-1, "acbac")])
def test_corrupt_photo_is_skipped(photos, start, bad, step, expected):
    (photos / f"{bad}.png").write_text("not an image")
    show = start(photos)
    seen = [shown(show)]
    for _ in range(4):
        show._go(step)
        seen.append(shown(show))
    assert "".join(seen) == expected


def test_all_corrupt_stops_cleanly(tmp_path, start):
    (tmp_path / "x.jpg").write_text("not an image")
    show = start(tmp_path)
    assert not show.running
    show.run()


def test_sideways_phone_photo_is_rotated(tmp_path):
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (200, 100), "white").save(tmp_path / "x.jpg", exif=exif)
    slide = app.render_slide(tmp_path / "x.jpg", (400, 200), None, app.Config())
    # Upright, the photo is 100 wide, so x=100 is dimmed background.
    assert slide.getpixel((200, 100))[0] > 250
    assert slide.getpixel((100, 100))[0] < 200


def test_caption_needs_dollar_prefix():
    assert app.caption_from_path(Path("$golden_gate.jpg")) == "golden gate"
    assert app.caption_from_path(Path("sunset.jpg")) is None


def test_hidden_files_are_ignored(photos):
    (photos / "._a.png").write_text("macOS metadata")
    assert [p.stem for p in app.scan_photos(photos)] == ["a", "b", "c"]


def test_windowed_mode_rerenders_slide(photos, start):
    show = start(photos)
    show._toggle_fullscreen()
    show._update(0)
    assert show.current.get_size() == show.screen.get_size() == (320, 180)


@pytest.mark.parametrize("deleted, running", [("a", True), ("abc", False)])
def test_resize_after_photos_are_deleted(photos, start, deleted, running):
    show = start(photos)
    show._preload.result()
    for name in deleted:
        (photos / f"{name}.png").unlink()
    show._toggle_fullscreen()
    show._update(0)
    show._draw()
    assert show.running is running


def test_photos_folder_dropping_out_does_not_close_the_app(photos, start):
    show = start(photos)
    show._preload.result()
    away = photos.with_name("away")
    photos.rename(away)
    for _ in range(3):  # The first step may still use the preloaded photo
        show._go(+1)
    assert show.running
    before = shown(show)
    away.rename(photos)
    seen = [before]
    for _ in range(3):
        show._go(+1)
        seen.append(shown(show))
    assert "".join(seen) == "bcab"


@pytest.mark.parametrize("shuffle", [True, False])
def test_folder_changes_are_picked_up(photos, start, shuffle):
    (photos / "c.png").rename(photos / "hidden.txt")
    (photos / "bad.png").write_text("not an image")
    show = start(photos, shuffle=shuffle, rotation_seconds=0)
    show.config.transition_duration = 0
    for _ in range(4):
        show._update(0)
    assert {p.stem for p in show.paths} == {"a", "b"}

    (photos / "hidden.txt").rename(photos / "c.png")
    (photos / "a.png").unlink()
    seen = []
    for _ in range(5):
        show._update(0)
        seen.append(shown(show))
    assert set(seen[1:]) == {"b", "c"}
    assert {p.stem for p in show.paths} == {"b", "c"}  # The bad file isn't retried


def test_photos_dir_setting(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text('PHOTOS_DIR="~/One Drive/Pics"\n')
    monkeypatch.setattr(app, "APP_DIR", tmp_path)
    monkeypatch.setenv("PHOTOS_DIR", "placeholder")  # So monkeypatch restores it afterwards
    monkeypatch.delenv("PHOTOS_DIR")
    monkeypatch.setattr("sys.argv", ["slideshow"])
    assert app.parse_args().photos_dir == Path.home() / "One Drive/Pics"
    monkeypatch.setattr("sys.argv", ["slideshow", "/elsewhere"])
    assert app.parse_args().photos_dir == Path("/elsewhere")


@pytest.mark.parametrize(
    "env, args, expected",
    [
        (None, [], "auto"),
        ("off", [], "off"),
        ("Christmas", [], "christmas"),
        ("off", ["--theme", "diwali"], "diwali"),
        ("xmas", [], None),
    ],
)
def test_theme_setting(monkeypatch, tmp_path, env, args, expected):
    monkeypatch.setattr(app, "APP_DIR", tmp_path)
    monkeypatch.delenv("HOLIDAY_THEME", raising=False)
    if env:
        monkeypatch.setenv("HOLIDAY_THEME", env)
    monkeypatch.setattr("sys.argv", ["slideshow", *args])
    if expected:
        assert app.parse_args().theme == expected
    else:
        with pytest.raises(SystemExit):
            app.parse_args()


def test_holidays_setting(photos, start):
    assert app.parse_holidays("") == THEMES
    enabled = app.parse_holidays("Christmas, halloween,")
    assert [t.name for t in enabled] == ["halloween", "christmas"]
    with pytest.raises(ValueError, match="xmas"):
        app.parse_holidays("xmas")

    show = start(photos, holidays=enabled, theme="diwali")  # A fixed theme needn't be listed
    seen = []
    for _ in range(4):
        show._cycle_theme()
        seen.append(show.theme and show.theme.name)
    assert seen == ["halloween", "christmas", None, "halloween"]


def test_demo_steps_through_selected_holidays(photos, start):
    enabled = app.parse_holidays("halloween,christmas")
    show = start(photos, demo=True, holidays=enabled, theme="auto", rotation_seconds=0)
    show.config.transition_duration = 0
    seen = [show.theme.name]
    for _ in range(3):
        show._update(0)
        show._draw()
        seen.append(show.theme.name)
    assert seen == ["halloween", "christmas", "halloween", "christmas"]
    assert shown(show) == "a"  # The photo stays put


def test_monitor_setting(photos, start, monkeypatch, tmp_path):
    monkeypatch.setattr(app, "APP_DIR", tmp_path)
    monkeypatch.setenv("MONITOR", "2")
    monkeypatch.setattr("sys.argv", ["slideshow"])
    assert app.parse_args().monitor == 2
    assert start(photos, monitor=9).monitor == 0  # Unplugged: fall back to the first


def test_every_theme_draws(photos, start):
    show = start(photos)
    for theme in (*THEMES, None):
        show._cycle_theme()
        assert show.theme is theme
        for _ in range(30):
            show._update(0.1)
            show._draw()
