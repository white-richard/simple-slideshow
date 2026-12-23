# simple-slideshow

A fullscreen photo slideshow with crossfades, captions and holiday themes.

## Setup

```bash
uv sync
cp .env.example .env   # then set your photo folder
uv run simple-slideshow.py
```

## Settings

In `.env`:

| Setting         | Value                                                  |
| --------------- | ------------------------------------------------------ |
| `PHOTOS_DIR`    | Photo folder (default `photos`)                        |
| `HOLIDAY_THEME` | `auto` (by date, default), `off`, or a name from below |
| `HOLIDAYS`      | Holidays to use, comma-separated (default all)         |
| `MONITOR`       | Monitor number (default `1`)                           |

To override them for one run:

```bash
uv run simple-slideshow.py ~/Pictures --theme christmas --seconds 15 --no-shuffle
```

To preview every holiday in `HOLIDAYS`, 5 seconds each:

```bash
uv run simple-slideshow.py --demo
```

`T` skips to the next one, `P` pauses, and the arrows change the photo.

Timing and caption settings are in `Config` in `simple-slideshow.py`.

## Controls

| Key           | Action            |
| ------------- | ----------------- |
| `→` / `Space` | Next slide        |
| `←`           | Previous slide    |
| `P`           | Pause / resume    |
| `F`           | Toggle fullscreen |
| `T`           | Next theme        |
| `Esc` / `Q`   | Quit              |

## Captions

Start a filename with `$` to caption it: `$golden_gate.jpg` shows "golden gate".

## Holidays

| Name               | Auto dates                     |
| ------------------ | ------------------------------ |
| `new-year`         | Dec 26 – Jan 1                 |
| `lunar-new-year`   | Week before                    |
| `mardi-gras`       | 4 days before                  |
| `valentines`       | Feb 8 – 14                     |
| `st-patricks`      | Mar 11 – 17                    |
| `easter`           | Week before                    |
| `mothers-day`      | 2 days before                  |
| `memorial-day`     | 3 days before                  |
| `juneteenth`       | Jun 17 – 19                    |
| `fathers-day`      | 2 days before                  |
| `independence-day` | Jun 28 – Jul 4                 |
| `labor-day`        | 3 days before                  |
| `halloween`        | Oct 1 – 31                     |
| `diwali`           | Week before                    |
| `veterans-day`     | Nov 9 – 11                     |
| `thanksgiving`     | Week before                    |
| `hanukkah`         | First evening through last day |
| `christmas`        | Dec 1 – 25                     |

Each runs through the holiday itself. If two overlap, the one that ends sooner shows. Add or edit themes in `themes.py`.

## Ubuntu

To stop update popups, run this, then log out and in:

```bash
mkdir -p ~/.config/autostart
cp /etc/xdg/autostart/update-notifier.desktop ~/.config/autostart/
echo "Hidden=true" >> ~/.config/autostart/update-notifier.desktop
```

If the slideshow closes by itself, check `slideshow.log`.

## Tests

```bash
uv run pytest
```

## Font

[IBM Plex Sans](https://github.com/IBM/plex), SIL Open Font License 1.1.
