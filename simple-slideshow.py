"""Fullscreen photo slideshow with crossfades, captions and holiday themes."""

import argparse
import faulthandler
import logging
import math
import os
import random
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from logging.handlers import RotatingFileHandler
from pathlib import Path

import pygame
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from decorations import Decorations
from themes import THEMES, THEMES_BY_NAME, Theme, next_dates, theme_for

APP_DIR = Path(__file__).resolve().parent
LOG_FILE = APP_DIR / "slideshow.log"
log = logging.getLogger("slideshow")

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
WINDOWED_SIZE = (1280, 720)
THEME_CHOICES = ("auto", "off", *THEMES_BY_NAME)

# Missing, corrupt or oversized images
IMAGE_ERRORS = (OSError, SyntaxError, ValueError, Image.DecompressionBombError)


@dataclass
class Config:
    photos_dir: Path = Path("photos")
    theme: str = "auto"  # "auto", "off" or a holiday name
    holidays: tuple[Theme, ...] = THEMES  # Used by auto and the T key
    monitor: int = 1  # 1 is the first monitor
    demo: bool = False  # Step through the holidays
    rotation_seconds: float = 10
    shuffle: bool = True
    transition_duration: float = 0.8
    caption_font_size: int = 64  # Shrinks to fit long captions
    caption_min_font_size: int = 28
    caption_max_lines: int = 3
    caption_side_padding: int = 60
    background_blur_radius: int = 30


def find_photos(directory: Path) -> list[Path]:
    """Return the supported images in directory, or [] if it can't be read."""
    try:
        return sorted(
            p
            for p in directory.iterdir()
            if p.suffix.lower() in SUPPORTED_EXTENSIONS and not p.name.startswith(".")
        )
    except OSError:
        return []


def scan_photos(directory: Path) -> list[Path]:
    """Return a sorted list of the supported images in directory."""
    if not directory.is_dir():
        raise SystemExit(f"Photos directory not found: {directory} (set PHOTOS_DIR in .env)")
    paths = find_photos(directory)
    if not paths:
        raise SystemExit(f"No supported images found in {directory}")
    return paths


def caption_from_path(path: Path) -> str | None:
    """Return the caption for a photo, or None unless its filename starts with '$'."""
    if not path.name.startswith("$"):
        return None
    return path.stem.lstrip("$").replace("_", " ").replace("-", " ")


def fit_image(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Scale img to fit target dimensions, preserving aspect ratio."""
    scale = min(target_w / img.width, target_h / img.height)
    size = (max(int(img.width * scale), 1), max(int(img.height * scale), 1))
    return img.resize(size, Image.LANCZOS)


def build_background(
    img: Image.Image, screen_w: int, screen_h: int, blur_radius: int, theme: Theme | None
) -> Image.Image:
    """Create a blurred, darkened version of img stretched to screen size."""
    # Blur a quarter-size copy: same look, much faster
    small = (max(screen_w // 4, 1), max(screen_h // 4, 1))
    bg = img.convert("RGB").resize(small, Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(radius=blur_radius / 4))
    if theme:
        bg = Image.blend(bg, Image.new("RGB", small, theme.tint), alpha=0.35)
    bg = Image.blend(bg, Image.new("RGB", small), alpha=0.45)
    return bg.resize((screen_w, screen_h), Image.BICUBIC).convert("RGBA")


def load_caption_font(font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load the caption font at font_size, falling back through candidates."""
    font_candidates = [
        str(APP_DIR / "fonts" / "IBMPlexSans-Regular.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for candidate in font_candidates:
        try:
            return ImageFont.truetype(candidate, font_size)
        except OSError:
            continue
    return ImageFont.load_default()


def line_height(draw: ImageDraw.ImageDraw, font) -> int:
    """Baseline-to-baseline distance for font, so every line gets equal spacing."""
    try:
        ascent, descent = font.getmetrics()
        return ascent + descent
    except AttributeError:  # bitmap fallback font has no metrics
        return draw.textbbox((0, 0), "Ag", font=font)[3]


def wrap_words(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str] | None:
    """Wrap text on word boundaries; None if any single word is wider than max_width."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        if draw.textlength(word, font=font) > max_width:
            return None
        candidate = f"{current} {word}" if current else word
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def wrap_anywhere(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    """Wrap text, breaking mid-word when a word is too wide to fit on its own line."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}" if current else word
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
            continue
        if current:
            lines.append(current)
            current = ""
        for char in word:
            if draw.textlength(current + char, font=font) <= max_width:
                current += char
            else:
                if current:
                    lines.append(current)
                current = char
    if current:
        lines.append(current)
    return lines or [""]


def ellipsize(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> str:
    """Trim text until it plus a trailing ellipsis fits within max_width."""
    suffix = "..."
    while text and draw.textlength(text + suffix, font=font) > max_width:
        text = text[:-1]
    return text.rstrip() + suffix


def layout_caption(
    draw: ImageDraw.ImageDraw, text: str, max_width: int, config: Config
) -> tuple[object, list[str]]:
    """Pick the largest font size at which text fits within max_width and the line budget."""
    min_size = min(config.caption_min_font_size, config.caption_font_size)
    for size in range(config.caption_font_size, min_size - 1, -2):
        font = load_caption_font(size)
        lines = wrap_words(draw, text, font, max_width)
        if lines is not None and len(lines) <= config.caption_max_lines:
            return font, lines

    # Still too long: break mid-word and truncate
    font = load_caption_font(min_size)
    lines = wrap_anywhere(draw, text, font, max_width)
    if len(lines) > config.caption_max_lines:
        lines = lines[: config.caption_max_lines]
        lines[-1] = ellipsize(draw, lines[-1], font, max_width)
    return font, lines


def build_caption(text: str, screen_w: int, config: Config, theme: Theme | None) -> Image.Image:
    """Render text as a full-width translucent bar."""
    pad_y = 18
    max_width = max(screen_w - config.caption_side_padding * 2, 1)

    measure = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    font, lines = layout_caption(measure, text, max_width, config)
    leading = line_height(measure, font)

    bar_h = leading * len(lines) + pad_y * 2
    bar = Image.new("RGBA", (screen_w, bar_h), theme.bar_color if theme else (40, 28, 16, 160))
    draw = ImageDraw.Draw(bar)

    if theme:
        draw.rectangle((0, 0, screen_w, 2), fill=(*theme.accent, 255))
    else:
        draw.rectangle((0, 0, screen_w, 0), fill=(255, 255, 255, 30))

    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_x = (screen_w - (bbox[2] - bbox[0])) // 2 - bbox[0]
        text_y = pad_y + i * leading
        draw.text((text_x + 1, text_y + 1), line, font=font, fill=(0, 0, 0, 90))  # shadow
        draw.text((text_x, text_y), line, font=font, fill=(255, 255, 255, 245))

    return bar


def build_demo_label(theme: Theme, holidays: tuple[Theme, ...]) -> Image.Image:
    """Render a badge such as '13/18  halloween  (Oct 1 - Oct 31, 2027)'."""
    text = f"{holidays.index(theme) + 1}/{len(holidays)}  {theme.name}"
    dates = next_dates(theme, date.today())
    if dates:
        first, last = dates
        text += f"  ({first:%b} {first.day} - {last:%b} {last.day}, {last.year})"
    font = load_caption_font(30)
    left, top, right, bottom = font.getbbox(text)
    label = Image.new("RGBA", (int(right - left) + 32, int(bottom - top) + 24), (0, 0, 0, 190))
    ImageDraw.Draw(label).text((16 - left, 12 - top), text, font=font, fill="white")
    return label


def render_slide(
    path: Path, size: tuple[int, int], theme: Theme | None, config: Config
) -> Image.Image:
    """Compose background, photo and caption into one screen-sized image."""
    screen_w, screen_h = size
    with Image.open(path) as source:
        photo = ImageOps.exif_transpose(source).convert("RGBA")

    slide = build_background(photo, screen_w, screen_h, config.background_blur_radius, theme)
    fitted = fit_image(photo, screen_w, screen_h)
    slide.alpha_composite(fitted, ((screen_w - fitted.width) // 2, (screen_h - fitted.height) // 2))
    caption = caption_from_path(path)
    if caption:
        bar = build_caption(caption, screen_w, config, theme)
        slide.alpha_composite(bar, (0, max(screen_h - bar.height, 0)))
    return slide.convert("RGB")


class Slideshow:
    def __init__(self, config: Config | None = None):
        self.config = config or Config()
        self.paths = scan_photos(self.config.photos_dir)
        self.known = set(self.paths)
        if self.config.shuffle:
            random.shuffle(self.paths)

        # Stay up when a popup takes the focus
        os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")
        pygame.init()
        pygame.display.set_caption("Slideshow")
        monitors = pygame.display.get_desktop_sizes()
        self.monitor = self.config.monitor - 1
        if self.monitor not in range(len(monitors)):
            log.warning("Monitor %d not found; using 1", self.config.monitor)
            self.monitor = 0
        self.fullscreen_size = monitors[self.monitor]
        self.fullscreen = False
        self._toggle_fullscreen()
        self.clock = pygame.time.Clock()

        self.auto_theme = self.config.theme == "auto" and not self.config.demo
        if self.config.demo:
            self.theme = self.config.holidays[0]
        elif self.auto_theme:
            self.theme = theme_for(date.today(), self.config.holidays)
        else:
            self.theme = THEMES_BY_NAME.get(self.config.theme)
        self.demo_label: pygame.Surface | None = None
        self.decorations: Decorations | None = None

        self.running = True
        self.paused = False
        self.index = -1
        self.current: pygame.Surface | None = None
        self.previous: pygame.Surface | None = None  # Set during a crossfade
        self.transition_start = 0.0
        self.slide_start = 0.0

        # The next slide renders in the background; the key says which one it is
        self._worker = ThreadPoolExecutor(max_workers=1)
        self._preload_key: tuple | None = None
        self._preload: Future[Image.Image] | None = None

        self._rebuild_decorations()
        self._go(+1)

    def run(self):
        try:
            while self.running:
                animating = self.previous is not None or self.decorations is not None
                dt = self.clock.tick(60 if animating else 20) / 1000
                self._handle_events()
                self._update(dt)
                self._draw()
        finally:
            self._worker.shutdown(wait=False, cancel_futures=True)
            pygame.quit()

    # Slides

    def _slide_key(self, path: Path) -> tuple:
        return path, self.screen.get_size(), self.theme

    def _load(self, path: Path) -> pygame.Surface | None:
        """Return the slide for path, using the preloaded one if it matches."""
        key = self._slide_key(path)
        try:
            if self._preload and self._preload_key == key:
                preload, self._preload, self._preload_key = self._preload, None, None
                image = preload.result()
            else:
                image = render_slide(*key, self.config)
        except IMAGE_ERRORS as error:
            log.warning("Could not load image, skipping: %s (%s)", path, error)
            return None
        return pygame.image.fromstring(image.tobytes(), image.size, "RGB").convert()

    def _preload_next(self):
        key = self._slide_key(self.paths[(self.index + 1) % len(self.paths)])
        if key != self._preload_key:
            if self._preload:
                self._preload.cancel()
            self._preload_key = key
            self._preload = self._worker.submit(render_slide, *key, self.config)

    def _go(self, step: int):
        """Crossfade to the next (+1) or previous (-1) photo, dropping any that won't load."""
        if self.current and len(self.paths) == 1:
            self.slide_start = time.monotonic()
            return

        before = self.index, list(self.paths)
        while self.paths:
            target = (self.index + step) % len(self.paths)
            slide = self._load(self.paths[target])
            if slide:
                break
            self.paths.pop(target)
            if target < self.index or (target == self.index and step > 0):
                self.index -= 1
        else:
            if self.current is None:
                log.error("None of the photos could be loaded")
                self.running = False
            else:  # Folder dropped out? Keep this photo up and retry
                log.warning("No photos can be loaded right now; will try again")
                self.index, self.paths = before
                self.slide_start = time.monotonic()
            return

        self.index = target
        self.previous, self.current = self.current, slide
        self.transition_start = self.slide_start = time.monotonic()
        self._preload_next()

    def _rescan(self):
        """Pick up photos added to or removed from the folder. New ones show next."""
        found = set(find_photos(self.config.photos_dir))
        if not found or found == self.known:
            return
        current = self.paths[self.index]
        new = sorted(found - self.known)
        self.known = found
        self.paths = [p for p in self.paths if p in found or p == current]
        self.index = self.paths.index(current)
        self.paths[self.index + 1 : self.index + 1] = new
        if not self.config.shuffle:
            self.paths.sort()
            self.index = self.paths.index(current)
        log.info("Photo folder changed: %d new, %d in total", len(new), len(found))

    def _refresh(self):
        """Re-render everything on screen after the theme or window size changes."""
        self.previous = None
        self._rebuild_decorations()
        self.current = self._load(self.paths[self.index])
        if self.current:
            self._preload_next()
        else:  # File is gone
            self._go(+1)

    # Themes

    def _rebuild_decorations(self):
        size = self.screen.get_size()
        self.decorations = Decorations(self.theme, *size) if self.theme else None
        if self.config.demo:
            label = build_demo_label(self.theme, self.config.holidays)
            self.demo_label = pygame.image.fromstring(label.tobytes(), label.size, "RGBA")

    def _set_theme(self, theme: Theme | None):
        if theme != self.theme:
            self.theme = theme
            self._refresh()

    def _cycle_theme(self):
        self.auto_theme = False
        choices = [*self.config.holidays]
        if not self.config.demo:
            choices.insert(0, None)
        position = choices.index(self.theme) if self.theme in choices else 0
        self._set_theme(choices[(position + 1) % len(choices)])

    # Main loop

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                log.info("Closing: the system asked the window to close")
                self.running = False
            elif event.type == pygame.WINDOWFOCUSLOST:
                log.info("Another window took the focus")
            elif event.type == pygame.WINDOWMINIMIZED:
                log.info("The window was minimized")
            elif event.type == pygame.KEYDOWN:
                self._handle_key(event.key)

    def _handle_key(self, key: int):
        if key in (pygame.K_ESCAPE, pygame.K_q):
            log.info("Closing: %s was pressed", pygame.key.name(key))
            self.running = False
        elif key in (pygame.K_RIGHT, pygame.K_SPACE):
            self._go(+1)
        elif key == pygame.K_LEFT:
            self._go(-1)
        elif key == pygame.K_p:
            self.paused = not self.paused
            self.slide_start = time.monotonic()
        elif key == pygame.K_f:
            self._toggle_fullscreen()
        elif key == pygame.K_t:
            self._cycle_theme()
            self.slide_start = time.monotonic()

    def _toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode(
                self.fullscreen_size, pygame.FULLSCREEN, display=self.monitor
            )
        else:
            self.screen = pygame.display.set_mode(
                WINDOWED_SIZE, pygame.RESIZABLE, display=self.monitor
            )
        pygame.mouse.set_visible(not self.fullscreen)

    def _update(self, dt: float):
        if not self.running:
            return

        self.screen = pygame.display.get_surface()
        if self.current.get_size() != self.screen.get_size():
            self._refresh()
            if not self.running:
                return

        now = time.monotonic()
        if self.previous and now - self.transition_start >= self.config.transition_duration:
            self.previous = None
        if (
            not self.paused
            and now - self.slide_start
            >= self.config.rotation_seconds + self.config.transition_duration
        ):
            if self.config.demo:  # Same photo, next theme
                self._cycle_theme()
                self.slide_start = time.monotonic()
            else:
                if self.auto_theme:
                    self._set_theme(theme_for(date.today(), self.config.holidays))
                self._rescan()
                self._go(+1)

        if self.decorations:
            self.decorations.update(min(dt, 0.1))

    def _draw(self):
        if not self.running:
            return
        if self.previous:
            elapsed = time.monotonic() - self.transition_start
            progress = min(elapsed / self.config.transition_duration, 1)
            eased = (1 - math.cos(progress * math.pi)) / 2
            self.screen.blit(self.previous, (0, 0))
            self.current.set_alpha(int(255 * eased))
        else:
            self.current.set_alpha(None)
        self.screen.blit(self.current, (0, 0))

        if self.decorations:
            self.decorations.draw(self.screen)
        if self.demo_label:
            x = (self.screen.get_width() - self.demo_label.get_width()) // 2
            self.screen.blit(self.demo_label, (x, self.screen.get_height() // 10))
        pygame.display.flip()


def parse_holidays(text: str) -> tuple[Theme, ...]:
    """Parse a comma-separated list of holiday names; empty means all."""
    names = {name.strip().lower() for name in text.split(",")} - {""}
    unknown = names - THEMES_BY_NAME.keys()
    if unknown:
        raise ValueError(
            f"unknown holiday in HOLIDAYS: {', '.join(sorted(unknown))}; "
            f"choose from {', '.join(THEMES_BY_NAME)}"
        )
    return tuple(theme for theme in THEMES if theme.name in names) or THEMES


def parse_args() -> Config:
    load_dotenv(APP_DIR / ".env")
    defaults = Config()
    if os.environ.get("PHOTOS_DIR"):
        defaults.photos_dir = Path(os.environ["PHOTOS_DIR"]).expanduser()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "photos_dir",
        nargs="?",
        type=Path,
        default=defaults.photos_dir,
        help="folder of images; overrides PHOTOS_DIR in .env (default: %(default)s)",
    )
    parser.add_argument(
        "--theme",
        metavar="NAME",
        default=os.environ.get("HOLIDAY_THEME") or defaults.theme,
        help=f"{', '.join(THEME_CHOICES)} (default: %(default)s)",
    )
    parser.add_argument(
        "--seconds",
        type=float,
        help=f"time per photo (default: {defaults.rotation_seconds}), or per theme in a demo (5)",
    )
    parser.add_argument(
        "--monitor",
        type=int,
        default=os.environ.get("MONITOR") or defaults.monitor,
        help="monitor number (default: %(default)s)",
    )
    parser.add_argument("--demo", action="store_true", help="step through the holidays in HOLIDAYS")
    parser.add_argument("--no-shuffle", action="store_true", help="show photos in name order")
    args = parser.parse_args()
    theme = args.theme.strip().lower()
    if theme not in THEME_CHOICES:
        parser.error(f"unknown theme {theme!r}; choose from {', '.join(THEME_CHOICES)}")
    try:
        holidays = parse_holidays(os.environ.get("HOLIDAYS", ""))
    except ValueError as error:
        parser.error(str(error))
    seconds = args.seconds
    if seconds is None:
        seconds = 5 if args.demo else defaults.rotation_seconds
    return Config(
        photos_dir=args.photos_dir,
        theme=theme,
        holidays=holidays,
        monitor=args.monitor,
        demo=args.demo,
        rotation_seconds=seconds,
        shuffle=not args.no_shuffle,
    )


def main():
    config = parse_args()
    log_file = RotatingFileHandler(LOG_FILE, maxBytes=500_000, backupCount=1, encoding="utf-8")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), log_file],
    )
    faulthandler.enable(log_file.stream)  # Log native crashes too
    log.info("Starting with photos from %s", config.photos_dir)
    try:
        Slideshow(config).run()
    except SystemExit as error:
        log.error("%s", error)
        raise SystemExit(1) from None
    except Exception:
        log.exception("Crashed")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
