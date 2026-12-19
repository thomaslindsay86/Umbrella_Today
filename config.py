"""Configuration settings for the Umbrella Today doorway display.

Edit the display profile, station names, and thresholds below to match your
hardware and personal preference.
"""

# Default display profile key from shared/displays.py.
# Built-in options: "4in26", "4in2", "3in7", "3in7-land", "2in9", "2in9-land"
DEFAULT_DISPLAY = "4in26"

# Default runtime mode when running `python main.py` without flags.
# Options: "hdmi", "epd-preview", "pico-preview", "epd"
DEFAULT_MODE = "hdmi"

# Set True if the physical e-Paper panel is mounted upside-down.
EPD_ROTATE_180 = False

# Refresh interval (seconds). 900 s = 15 minutes.
REFRESH_INTERVAL_SECONDS = 900

# Timeout for each HTTP request (seconds).
HTTP_TIMEOUT_SECONDS = 15

# Hong Kong Observatory station for current temperature.
HKO_TEMP_STATION = "Hong Kong Observatory"

# Hong Kong Observatory district for past-hour rainfall.
HKO_RAIN_DISTRICT = "Yau Tsim Mong"

# Hong Kong EPD station for Air Quality Health Index (AQHI).
EPD_AQHI_STATION = "Central/Western"

# Set False to restrict API calls strictly to HKO only.
ENABLE_AQHI = True

# Free, no-key official Hong Kong government open data endpoints.
HKO_RHRREAD_URL = (
    "https://data.weather.gov.hk/weatherAPI/opendata/weather.php"
    "?dataType=rhrread&lang=en"
)
HKO_FND_URL = (
    "https://data.weather.gov.hk/weatherAPI/opendata/weather.php"
    "?dataType=fnd&lang=en"
)
HKO_FLW_URL = (
    "https://data.weather.gov.hk/weatherAPI/opendata/weather.php"
    "?dataType=flw&lang=en"
)
HKO_SRS_URL_TEMPLATE = (
    "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php"
    "?dataType=SRS&rformat=json&year={year}&month={month}&day={day}"
)
EPD_AQHI_URL = "https://dashboard.data.gov.hk/api/aqhi-individual?format=json"

# Decision thresholds passed to WeatherState.evaluate().
ADVICE_RULES = {
    "rainfall_district_mm": 2.0,
    "rainfall_hk_max_mm": 5.0,
    "umbrella_psr_levels": ("Medium High", "High"),
    "uv_sun_hat_min": 6,
}

# Raspberry Pi 3 B+ BCM GPIO pins for Waveshare e-Paper HATs (SPI0).
PI_RST_PIN = 17
PI_DC_PIN = 25
PI_CS_PIN = 8
PI_BUSY_PIN = 24
PI_PWR_PIN = 18
PI_SPI_BUS = 0
PI_SPI_DEVICE = 0
