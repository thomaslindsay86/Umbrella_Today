"""Configuration for Raspberry Pi Pico 2 W (MicroPython / RP2350).

Set DISPLAY_PROFILE to match the connected Waveshare B&W e-Paper display:
"4in26", "4in2", "3in7", "3in7-land", "2in9", or "2in9-land".
"""

DISPLAY_PROFILE = "4in26"
EPD_ROTATE_180 = False

# Wi-Fi credentials (override safely by placing secrets.py on the Pico flash)
WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
try:
    from secrets import WIFI_PASSWORD, WIFI_SSID  # type: ignore
except ImportError:
    pass

# SPI0 pin mapping for Pico 2 W
EPD_SPI_ID = 0
EPD_SCK_PIN = 2
EPD_MOSI_PIN = 3
EPD_BUSY_PIN = 4
EPD_CS_PIN = 5
EPD_DC_PIN = 6
EPD_RST_PIN = 7
EPD_BAUDRATE = 4_000_000

# Refresh interval in seconds (900 s = 15 minutes)
REFRESH_INTERVAL_SECONDS = 900

# Hong Kong station preferences
HKO_TEMP_STATION = "Hong Kong Observatory"
HKO_RAIN_DISTRICT = "Yau Tsim Mong"
EPD_AQHI_STATION = "Central/Western"
ENABLE_AQHI = True

# Official free Hong Kong government open data endpoints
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

# Decision thresholds matching config.py on Windows / Pi 3 B+
ADVICE_RULES = {
    "rainfall_district_mm": 2.0,
    "rainfall_hk_max_mm": 5.0,
    "umbrella_psr_levels": ("Medium High", "High"),
    "uv_sun_hat_min": 6,
}
