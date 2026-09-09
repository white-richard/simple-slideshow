# simple-slideshow

A fullscreen photo slideshow that displays images from a directory, automatically advancing on a timer with smooth crossfade transitions.

## Installation

```bash
uv sync
```

## Usage

Place images in the `photos/` directory, then run:

```bash
python simple-slideshow.py
```

## Captions

A caption badge is shown at the bottom of an image when its filename begins with `$`. The `$` is stripped from the displayed text.

| Filename           | Caption shown  |
| ------------------ | -------------- |
| `$golden_gate.jpg` | `golden gate`  |
| `sunset.jpg`       | _(no caption)_ |

Long captions are fitted automatically: the font shrinks from `caption_font_size`
down to `caption_min_font_size`, and the text wraps onto up to `caption_max_lines`
lines. A caption too long even for that is truncated with an ellipsis, so it is
never clipped by the edge of the bar.

## Controls

| Key           | Action            |
| ------------- | ----------------- |
| `→` / `Space` | Next slide        |
| `←`           | Previous slide    |
| `P`           | Pause / resume    |
| `F`           | Toggle fullscreen |
| `Esc` / `Q`   | Quit              |

## Configuration

Settings can be changed by editing the `Config` dataclass at the top of `simple-slideshow.py`:

## Fonts

IBM Plex Sans by IBM — licensed under the SIL Open Font License 1.1.
https://github.com/IBM/plex
