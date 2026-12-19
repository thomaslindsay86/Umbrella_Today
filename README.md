# Umbrella Today

A minimalist doorway weather display showing **one thing front and centre**:

- An **Umbrella** symbol when rain heavy or prolonged enough for an umbrella is happening or likely.
- A **Sun Hat** symbol when no umbrella is needed, it is **daytime**, **sunny**, and **UV is high** (6+).
- **Blank** when neither is needed.

The **lower third** concisely displays current temperature, low/high, UV index, pollution level (HK EPD AQHI), and sunset time.

---

## Architecture: Simple MVC

This project uses the **Model–View–Controller (MVC)** pattern so every piece has one clear job and stays easy to read and extend:

- **Model (`shared/model.py`)** — Holds `WeatherState`, parses HKO & HK EPD JSON, and evaluates whether `cue` is `"UMBRELLA"`, `"SUN_HAT"`, or `""` (blank).
- **Views (`shared/epd_view.py`, `views/`)** — Only draw a `WeatherState` onto a screen (e-Paper framebuffer, HDMI `tkinter` window, or desktop preview). Views contain zero weather/API logic.
- **Controller (`controller.py`, `pico/main.py`)** — Fetches weather data into a `WeatherState`, tells the active View to render it, and schedules the next refresh.

**Why this helps:** Adding a new screen size or controller only touches a View/profile—never the weather logic. And because `shared/` uses only plain Python types (no `typing`/`dataclasses`/`datetime`), **Windows**, **Raspberry Pi 3 B+**, and **Pico 2 W (MicroPython)** all share the exact same Model, Display Registry, SSD16xx Driver, and e-Paper View.

```text
Umbrella_Today/
├── main.py                # Thin CLI entry point (Windows & Pi 3 B+)
├── config.py              # Default display profile, stations, thresholds, Pi GPIO pins
├── controller.py          # MVC Controller (CPython)
├── core/
│   └── weather_api.py     # HKO (rhrread, fnd, flw, SRS) + EPD (aqhi) -> WeatherState
├── shared/                # Shared verbatim across Windows, Pi 3 B+, and Pico 2 W
│   ├── model.py           # MVC Model: WeatherState + parsers + cue rules
│   ├── displays.py        # Display profile registry (all Waveshare sizes)
│   ├── epd_driver.py      # Unified SSD1677/SSD1680/SSD1683 e-Paper driver
│   ├── canvas.py          # 1-bit MonoCanvas with 0/90/180/270 rotation
│   ├── font.py            # Built-in scalable 5x7 bitmap font
│   ├── icons.py           # Scalable minimalist Umbrella & Sun Hat icons
│   └── epd_view.py        # Responsive MVC e-Paper View (top 2/3 cue, lower 1/3 info)
├── views/
│   ├── hdmi_view.py       # Minimalist colour tkinter HDMI View
│   ├── epd_preview_view.py# Pixel-accurate preview window + PGM export
│   └── pi_epd_view.py     # Raspberry Pi 3 B+ SPI bus adapter + View
├── pico/                  # MicroPython files for Pico 2 W (RP2350)
│   ├── main.py            # Pico MVC Controller loop
│   ├── pico_config.py     # Wi-Fi, DISPLAY_PROFILE, SPI0 pins, thresholds
│   ├── pico_spi.py        # Thin MicroPython SPI0 bus adapter
│   └── wifi_fetch.py      # Wi-Fi + NTP (HKT) + memory-safe fetcher -> WeatherState
└── tests/
    ├── test_model.py
    └── test_views_displays.py
```

---

## Supported e-Paper Displays

Run `py main.py --list-displays` to list all profiles:

| Profile Key | Display | Resolution | Controller | Layout Tier |
| :--- | :--- | :--- | :--- | :--- |
| `4in26` | Waveshare 4.26" B&W HAT | 800×480 | SSD1677 | Large (4-column bar, detailed icon) |
| `4in2` | Waveshare 4.2" B&W V2 | 400×300 | SSD1683 | Medium wide (2-row strip, detailed icon) |
| `3in7` | Waveshare 3.7" B&W (Portrait) | 280×480 | SSD1677 | Medium tall (3-row stack, detailed icon) |
| `3in7-land` | Waveshare 3.7" B&W (Landscape) | 480×280 | SSD1677 | Medium wide (2-row strip, detailed icon) |
| `2in9` | Waveshare 2.9" B&W V2 (Portrait) | 128×296 | SSD1680 | Compact tall (simple silhouette icon) |
| `2in9-land` | Waveshare 2.9" B&W V2 (Landscape) | 296×128 | SSD1680 | Compact wide (simple silhouette icon) |

**Adding a future display:** Add one entry to `DISPLAY_PROFILES` in [shared/displays.py](shared/displays.py) with its width, height, controller settings, and rotation. The renderer automatically picks the best layout tier for any width/height.

---

## Running on Windows (Testing & Previews)

No `pip` packages needed—uses Python's built-in standard library and `tkinter`.

```powershell
# Live minimalist HDMI window
py main.py --mode hdmi

# Cycle Umbrella -> Sun Hat -> Blank offline demos
py main.py --mode hdmi --demo cycle

# Preview any e-Paper size (small 2.9" panels auto-zoom 2x for readability)
py main.py --mode epd-preview --display 4in26 --demo umbrella
py main.py --mode epd-preview --display 4in2 --demo sunhat
py main.py --mode epd-preview --display 3in7 --demo clear
py main.py --mode pico-preview --display 2in9 --demo umbrella
py main.py --mode pico-preview --display 2in9-land --demo sunhat

# Export native 1:1 PGM image headlessly
py main.py --mode pico-preview --display 4in2 --demo umbrella --once --save-preview out.pgm
```

**Shortcuts:** `F11` fullscreen, `Esc` exit fullscreen, `R` refresh, `S` save PGM (preview modes), `Q` quit.

---

## Running on Raspberry Pi 3 B+

Enable SPI once with `sudo raspi-config` → **Interface Options** → **SPI**.

```bash
python3 main.py --mode hdmi --fullscreen
python3 main.py --mode epd --display 4in26
python3 main.py --mode epd --display 4in2
python3 main.py --mode epd --display 3in7
python3 main.py --mode epd --display 2in9
```

Standard 40-pin HAT wiring (BCM GPIO): `MOSI=10`, `CLK=11`, `CS=8`, `DC=25`, `RST=17`, `BUSY=24`, `PWR=18`.

---

## Deploying to Raspberry Pi Pico 2 W (MicroPython)

1. Flash MicroPython for **Raspberry Pi Pico 2 W**.
2. Copy the `shared/` folder **and** the files inside `pico/` onto the Pico filesystem root (`main.py`, `pico_config.py`, `pico_spi.py`, `wifi_fetch.py`).
3. Create `/secrets.py` on the Pico with `WIFI_SSID` and `WIFI_PASSWORD`.
4. Set `DISPLAY_PROFILE` in `pico_config.py` (e.g. `"4in26"`, `"4in2"`, `"3in7"`, `"3in7-land"`, `"2in9"`, or `"2in9-land"`).

Default SPI0 wiring: `SCK=GP2`, `MOSI=GP3`, `BUSY=GP4`, `CS=GP5`, `DC=GP6`, `RST=GP7`, `VCC=3V3`, `GND=GND`.

---

## Free APIs Used (No Keys)

- **Hong Kong Observatory (HKO):** `rhrread`, `fnd`, `flw`, `SRS` (cached daily)
- **Hong Kong EPD (`data.gov.hk`):** `aqhi-individual` (set `ENABLE_AQHI = False` for HKO-only)

---

## Running Tests

```powershell
py -m unittest discover -s tests -v
```
