# Umbrella Today

A minimalist doorway weather display showing **one thing front and centre**:

- An **Umbrella** symbol when rain heavy or prolonged enough for an umbrella is happening or likely.
- A **Sun Hat** symbol when no umbrella is needed, it is **daytime**, **sunny**, and **UV is high** (6+).
- **Blank** when neither is needed.

The **lower third** concisely displays current temperature, low/high, UV index, pollution level (HK EPD AQHI), and sunset time.

---

## Architecture: Simple MVC + `shared_pi_core`

Reusable networking (`http`, `wifi`, `ntp`), clocks, display buffers, 5×7 bitmap fonts, display profiles, SSD16xx e-Paper drivers, SPI bus adapters, color palettes, formatting, scheduling timers, and the Pico refresh loop all live in [`shared_pi_core`](../shared_pi_core/API_REFERENCE.md).

- **Model (`shared/model.py`)** — Holds `WeatherState`, parses HKO & HK EPD JSON, and evaluates whether `cue` is `"UMBRELLA"`, `"SUN_HAT"`, or `""` (blank). Uses `shared_pi_core.runtime.formatting.extract_hhmm`.
- **Views (`shared/epd_view.py`, `views/`)** — Draw a `WeatherState` onto any `shared_pi_core` `DisplayAdapter` (e-Paper, preview, or future OLED), or render the colour HDMI `tkinter` view using `shared_pi_core.ui.palette.HEX_DARK_PALETTE`.
- **Controller (`controller.py`, `pico/main.py`)** — Fetches weather data via `shared_pi_core.net` into a `WeatherState`, renders it, and schedules refreshes (`AppRunner` + `IntervalTimer` on Pico 2).

```text
Umbrella_Today/
├── main.py                # Thin CLI entry point (Windows & Pi 3 B+)
├── config.py              # Default display profile, stations, thresholds, Pi GPIO pins
├── controller.py          # MVC Controller (CPython)
├── requirements.txt       # Points to shared-pi-core @ v0.1.0
├── core/
│   └── weather_api.py     # HKO + EPD client using shared_pi_core.net.http
├── shared/                # App-specific modules shared across Windows, Pi 3 B+, and Pico 2 W
│   ├── model.py           # MVC Model: WeatherState + parsers + cue rules
│   ├── icons.py           # Scalable minimalist Umbrella & Sun Hat icons
│   └── epd_view.py        # Responsive MVC e-Paper View (top 2/3 cue, lower 1/3 info)
├── views/
│   ├── hdmi_view.py       # Minimalist colour tkinter HDMI View
│   ├── epd_preview_view.py# Pixel-accurate preview window + PGM export
│   └── pi_epd_view.py     # Raspberry Pi 3 B+ View via LinuxSpiBus + SSD16xxAdapter
├── pico/                  # MicroPython files for Pico 2 W (RP2350)
│   ├── main.py            # Pico MVC Controller using shared_pi_core AppRunner + create_display
│   ├── pico_config.py     # Wi-Fi, DISPLAY_PROFILE, SPI0 pins, thresholds
│   └── wifi_fetch.py      # HKO/EPD fetcher reusing shared_pi_core.net & Timestamp
└── tests/
    ├── test_model.py
    └── test_views_displays.py
```

---

## Setup (Windows & Raspberry Pi)

Install `shared_pi_core` once:
- **Windows (local dev):**
  ```powershell
  py -m pip install -e C:\Users\txl50\OneDrive\code\shared_pi_core
  ```
- **Raspberry Pi (pinned from GitHub):**
  ```bash
  pip install -r requirements.txt
  ```

---

## Supported e-Paper Displays

Profiles come from `shared_pi_core.displays.profiles`. Run `py main.py --list-displays` to list all profiles:

| Profile Key | Display | Resolution | Controller | Layout Tier |
| :--- | :--- | :--- | :--- | :--- |
| `4in26` | Waveshare 4.26" B&W HAT | 800×480 | SSD1677 | Large (4-column bar, detailed icon) |
| `4in2` | Waveshare 4.2" B&W V2 | 400×300 | SSD1683 | Medium wide (2-row strip, detailed icon) |
| `3in7` | Waveshare 3.7" B&W (Portrait) | 280×480 | SSD1677 | Medium tall (3-row stack, detailed icon) |
| `3in7-land` | Waveshare 3.7" B&W (Landscape) | 480×280 | SSD1677 | Medium wide (2-row strip, detailed icon) |
| `2in9` | Waveshare 2.9" B&W V2 (Portrait) | 128×296 | SSD1680 | Compact tall (simple silhouette icon) |
| `2in9-land` | Waveshare 2.9" B&W V2 (Landscape) | 296×128 | SSD1680 | Compact wide (simple silhouette icon) |

---

## Running on Windows (Testing & Previews)

```powershell
py main.py --mode hdmi
py main.py --mode hdmi --demo cycle
py main.py --mode epd-preview --display 4in26 --demo umbrella
py main.py --mode pico-preview --display 2in9 --demo umbrella
py main.py --mode pico-preview --display 4in2 --demo umbrella --once --save-preview out.pgm
```

**Shortcuts:** `F11` fullscreen, `Esc` exit fullscreen, `R` refresh, `S` save PGM (preview modes), `Q` quit.

---

## Running on Raspberry Pi 3 B+

Enable SPI once with `sudo raspi-config` → **Interface Options** → **SPI**.

```bash
python3 main.py --mode hdmi --fullscreen
python3 main.py --mode epd --display 4in26
```

Standard 40-pin HAT wiring (BCM GPIO): `MOSI=10`, `CLK=11`, `CS=8`, `DC=25`, `RST=17`, `BUSY=24`, `PWR=18`.

---

## Deploying to Raspberry Pi Pico 2 W (MicroPython)

1. Flash MicroPython for **Raspberry Pi Pico 2 W**.
2. Deploy the needed `shared_pi_core` modules into `/lib/shared_pi_core/`:
   - `__init__.py`
   - `runtime/` (`__init__.py`, `compat.py`, `formatting.py`, `scheduler.py`, `clock.py`)
   - `net/` (`__init__.py`, `http.py`, `wifi.py`)
   - `ui/` (`__init__.py`, `palette.py`, `layout.py`, `widgets.py`)
   - `assets/` (`__init__.py`, `font_5x7.py`)
   - `boards/` (`__init__.py`, `mpy_bus.py`)
   - `displays/` (`__init__.py`, `base.py`, `profiles.py`, `epd_ssd16xx.py`, `factory.py`)
   - `runner/` (`__init__.py`, `loop.py`)
3. Copy `shared/` (`__init__.py`, `model.py`, `icons.py`, `epd_view.py`) **and** the files inside `pico/` (`main.py`, `pico_config.py`, `wifi_fetch.py`) onto the Pico filesystem root.
4. Create `/secrets.py` on the Pico with `WIFI_SSID` and `WIFI_PASSWORD`.
5. Set `DISPLAY_PROFILE` in `pico_config.py` (`"4in26"`, `"4in2"`, `"3in7"`, `"3in7-land"`, `"2in9"`, or `"2in9-land"`).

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
