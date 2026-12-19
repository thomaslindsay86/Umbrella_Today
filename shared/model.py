"""MVC Model: WeatherState, HKO/EPD JSON parsers, and cue decision rules.

Runs unmodified on both CPython 3.10+ and MicroPython (RP2350):
uses only built-in types with no typing/dataclasses/datetime imports.
"""

DEFAULT_RULES = {
    "rainfall_district_mm": 2.0,
    "rainfall_hk_max_mm": 5.0,
    "umbrella_psr_levels": ("Medium High", "High"),
    "uv_sun_hat_min": 6,
}

# HKO weather icon codes:
# 50-54 = Sunny / Sunny Periods / Sunny Intervals (optionally brief showers)
# 62 = Light Rain, 63 = Rain, 64 = Heavy Rain, 65 = Thunderstorms
SUNNY_ICONS = (50, 51, 52, 53, 54)
HEAVY_RAIN_ICONS = (63, 64, 65)

WARNING_KEYWORDS = (
    "rainstorm",
    "thunderstorm",
    "tropical cyclone",
    "typhoon",
)

STEADY_RAIN_KEYWORDS = (
    "heavy rain",
    "squally showers",
    "thunderstorms",
    "occasional rain",
    "frequent showers",
    "rainy",
)


def _normalize_name(name):
    """Lowercase and strip spaces/hyphens for forgiving station matching."""
    if not name:
        return ""
    return str(name).lower().replace(" ", "").replace("-", "")


def _extract_hhmm(iso_text):
    """Extract 'HH:MM' from an ISO-8601 timestamp or plain time string."""
    if not iso_text:
        return "--:--"
    text = str(iso_text)
    if "T" in text:
        time_part = text.split("T", 1)[1]
        if len(time_part) >= 5:
            return time_part[:5]
    if len(text) >= 5 and ":" in text[:5]:
        return text[:5]
    return "--:--"


def _hhmm_to_minutes(hhmm):
    """Convert 'HH:MM' string to minutes since midnight, or None if invalid."""
    if not hhmm or ":" not in str(hhmm):
        return None
    parts = str(hhmm).strip().split(":")
    if len(parts) < 2:
        return None
    try:
        hour = int(parts[0])
        minute = int(parts[1])
    except ValueError:
        return None
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return hour * 60 + minute
    return None


def _to_float(value):
    """Safely convert numeric value to float, returning None on failure."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def _has_severe_warning(warnings):
    """Return True if any warning signals heavy rain, storms, or typhoon."""
    if not warnings:
        return False
    for warning in warnings:
        text = str(warning).lower()
        # Standby Signal No. 1 alone does not guarantee heavy rain.
        if (
            "standby signal, no. 1" in text
            and "rainstorm" not in text
            and "thunderstorm" not in text
        ):
            continue
        for keyword in WARNING_KEYWORDS:
            if keyword in text:
                return True
    return False


def _has_steady_rain_text(forecast_desc, forecast_weather):
    """Return True when forecast wording indicates heavy or prolonged rain."""
    combined = (str(forecast_desc) + " " + str(forecast_weather)).lower()
    if not combined.strip():
        return False
    for keyword in STEADY_RAIN_KEYWORDS:
        if keyword in combined:
            return True
    return False


class WeatherState:
    """Single source of truth for weather data and the doorway cue.

    `cue` is strictly one of:
        "UMBRELLA" -> rain heavy/prolonged enough for an umbrella
        "SUN_HAT"  -> daytime, sunny, high UV, and no umbrella needed
        ""         -> blank (neither umbrella nor sun hat needed)
    """

    def __init__(
        self,
        current_temp=None,
        low_temp=None,
        high_temp=None,
        sunset="--:--",
        sunrise="--:--",
        uv_index=None,
        uv_desc="",
        aqhi="--",
        aqhi_risk="N/A",
        rainfall_district_mm=0.0,
        rainfall_hk_max_mm=0.0,
        current_icon=None,
        forecast_icon=None,
        psr="",
        forecast_weather="",
        forecast_desc="",
        warnings=None,
        station_name="HKO",
        updated_at="--:--",
        is_daytime=True,
        is_stale=False,
        cue="",
    ):
        self.current_temp = current_temp
        self.low_temp = low_temp
        self.high_temp = high_temp
        self.sunset = sunset
        self.sunrise = sunrise
        self.uv_index = uv_index
        self.uv_desc = uv_desc
        self.aqhi = aqhi
        self.aqhi_risk = aqhi_risk
        self.rainfall_district_mm = rainfall_district_mm
        self.rainfall_hk_max_mm = rainfall_hk_max_mm
        self.current_icon = current_icon
        self.forecast_icon = forecast_icon
        self.psr = psr
        self.forecast_weather = forecast_weather
        self.forecast_desc = forecast_desc
        self.warnings = list(warnings) if warnings else []
        self.station_name = station_name
        self.updated_at = updated_at
        self.is_daytime = bool(is_daytime)
        self.is_stale = bool(is_stale)
        self.cue = cue

    def evaluate(self, rules=None):
        """Compute and store `self.cue` ('UMBRELLA', 'SUN_HAT', or '')."""
        cfg = dict(DEFAULT_RULES)
        if isinstance(rules, dict):
            for key in rules:
                cfg[key] = rules[key]

        rain_district = _to_float(self.rainfall_district_mm) or 0.0
        rain_hk_max = _to_float(self.rainfall_hk_max_mm) or 0.0
        psr = str(self.psr or "").strip()
        uv = _to_float(self.uv_index)

        # 1. Umbrella takes priority over sun protection.
        needs_umbrella = (
            _has_severe_warning(self.warnings)
            or rain_district >= float(cfg["rainfall_district_mm"])
            or rain_hk_max >= float(cfg["rainfall_hk_max_mm"])
            or self.current_icon in HEAVY_RAIN_ICONS
            or psr in cfg["umbrella_psr_levels"]
            or (
                psr == "Medium"
                and (
                    self.forecast_icon in HEAVY_RAIN_ICONS
                    or _has_steady_rain_text(self.forecast_desc, self.forecast_weather)
                )
            )
        )
        if needs_umbrella:
            self.cue = "UMBRELLA"
            return self.cue

        # 2. Sun hat only if daytime, sunny, and UV is high.
        uv_min = float(cfg["uv_sun_hat_min"])
        is_sunny = (self.current_icon in SUNNY_ICONS) or (
            self.current_icon is None and uv is not None and uv >= 8
        )
        if self.is_daytime and uv is not None and uv >= uv_min and is_sunny:
            self.cue = "SUN_HAT"
            return self.cue

        # 3. Neither needed -> leave symbol area blank.
        self.cue = ""
        return self.cue

    def temp_short(self, value=None):
        """Format temperature as integer string (e.g. '27') or '--'."""
        target = self.current_temp if value is None else value
        if target is None:
            return "--"
        try:
            return str(int(round(float(target))))
        except (ValueError, TypeError):
            return "--"

    def uv_short(self):
        """Return compact UV index number (e.g. '7') or '--'."""
        uv = _to_float(self.uv_index)
        if uv is None:
            return "--"
        return str(int(round(uv)))

    def uv_level(self):
        """Return short UV category ('LOW', 'MOD', 'HI', 'V.HI', 'EXT', or '')."""
        uv = _to_float(self.uv_index)
        if uv is None:
            return ""
        desc = str(self.uv_desc or "").upper()
        if "EXTR" in desc:
            return "EXT"
        if "VERY" in desc:
            return "V.HI"
        if "HIGH" in desc:
            return "HI"
        if "MOD" in desc:
            return "MOD"
        if "LOW" in desc:
            return "LOW"
        if uv <= 2:
            return "LOW"
        if uv <= 5:
            return "MOD"
        if uv <= 7:
            return "HI"
        if uv <= 10:
            return "V.HI"
        return "EXT"

    def aqhi_short(self):
        """Return compact AQHI reading (e.g. '4', '10+', or '--')."""
        text = str(self.aqhi).strip() if self.aqhi is not None else ""
        return text if text else "--"

    def aqhi_level(self):
        """Return short AQHI health risk ('LOW', 'MOD', 'HI', 'V.HI', 'SER', or '')."""
        risk = str(self.aqhi_risk or "").strip().upper()
        if not risk or risk in ("N/A", "OFF"):
            return ""
        if "SERIOUS" in risk:
            return "SER"
        if "VERY" in risk:
            return "V.HI"
        if "MODERATE" in risk:
            return "MOD"
        if "HIGH" in risk:
            return "HI"
        if "LOW" in risk:
            return "LOW"
        return risk[:4]


def parse_rhrread(data, temp_station, rain_district):
    """Parse HKO Current Weather Report (rhrread) JSON into a dict."""
    result = {
        "current_temp": None,
        "rainfall_district_mm": 0.0,
        "rainfall_hk_max_mm": 0.0,
        "uv_index": None,
        "uv_desc": "",
        "current_icon": None,
        "warnings": [],
        "updated_at": "--:--",
        "station_name": temp_station,
    }
    if not isinstance(data, dict):
        return result

    result["updated_at"] = _extract_hhmm(data.get("updateTime", ""))

    # Temperature: match configured station, else HKO or first available.
    temp_section = data.get("temperature")
    if isinstance(temp_section, dict):
        target = _normalize_name(temp_station)
        chosen = None
        fallback = None
        for item in temp_section.get("data", []):
            if not isinstance(item, dict):
                continue
            if fallback is None:
                fallback = item
            place = _normalize_name(item.get("place", ""))
            if place == target:
                chosen = item
                break
            if chosen is None and place == "hongkongobservatory":
                chosen = item
        chosen = chosen if chosen is not None else fallback
        if chosen is not None:
            result["current_temp"] = _to_float(chosen.get("value"))
            result["station_name"] = str(chosen.get("place", temp_station))

    # Rainfall: track preferred district and HK-wide maximum.
    rain_section = data.get("rainfall")
    if isinstance(rain_section, dict):
        target_rain = _normalize_name(rain_district)
        hk_max = 0.0
        district_mm = 0.0
        for item in rain_section.get("data", []):
            if not isinstance(item, dict):
                continue
            val = _to_float(item.get("max"))
            if val is None:
                val = _to_float(item.get("value"))
            if val is None:
                val = 0.0
            if val > hk_max:
                hk_max = val
            place = _normalize_name(item.get("place", ""))
            if target_rain and (target_rain in place or place in target_rain):
                if val > district_mm:
                    district_mm = val
        result["rainfall_district_mm"] = district_mm
        result["rainfall_hk_max_mm"] = hk_max

    # UV index: HKO sends "" (empty string) at night instead of a dict.
    uv_section = data.get("uvindex")
    if isinstance(uv_section, dict):
        uv_items = uv_section.get("data", [])
        if isinstance(uv_items, list) and len(uv_items) > 0 and isinstance(uv_items[0], dict):
            result["uv_index"] = _to_float(uv_items[0].get("value"))
            result["uv_desc"] = str(uv_items[0].get("desc", "")).strip()

    icons = data.get("icon")
    if isinstance(icons, list) and len(icons) > 0:
        try:
            result["current_icon"] = int(icons[0])
        except (ValueError, TypeError):
            result["current_icon"] = None

    raw_warnings = data.get("warningMessage")
    warnings = []
    if isinstance(raw_warnings, list):
        for entry in raw_warnings:
            text = str(entry).strip() if entry else ""
            if text:
                warnings.append(text)
    elif isinstance(raw_warnings, str) and raw_warnings.strip():
        warnings.append(raw_warnings.strip())
    result["warnings"] = warnings

    return result


def parse_fnd(data, today_yyyymmdd):
    """Parse HKO 9-day Weather Forecast (fnd) JSON for today's entry."""
    result = {
        "low_temp": None,
        "high_temp": None,
        "psr": "",
        "forecast_icon": None,
        "forecast_weather": "",
    }
    if not isinstance(data, dict):
        return result

    days = data.get("weatherForecast")
    if not isinstance(days, list) or len(days) == 0:
        return result

    chosen = days[0]
    for day in days:
        if isinstance(day, dict) and str(day.get("forecastDate", "")) == str(today_yyyymmdd):
            chosen = day
            break
    if not isinstance(chosen, dict):
        return result

    max_obj = chosen.get("forecastMaxtemp")
    if isinstance(max_obj, dict):
        result["high_temp"] = _to_float(max_obj.get("value"))

    min_obj = chosen.get("forecastMintemp")
    if isinstance(min_obj, dict):
        result["low_temp"] = _to_float(min_obj.get("value"))

    result["psr"] = str(chosen.get("PSR", "")).strip()
    result["forecast_weather"] = str(chosen.get("forecastWeather", "")).strip()

    raw_icon = chosen.get("ForecastIcon")
    if raw_icon is not None and raw_icon != "":
        try:
            result["forecast_icon"] = int(raw_icon)
        except (ValueError, TypeError):
            result["forecast_icon"] = None

    return result


def parse_flw(data):
    """Parse HKO Local Weather Forecast (flw) JSON and return forecastDesc."""
    if not isinstance(data, dict):
        return ""
    return str(data.get("forecastDesc", "")).strip()


def parse_srs(data):
    """Parse HKO Sunrise/Sunset (SRS) JSON and return (sunrise, sunset) HH:MM."""
    if not isinstance(data, dict):
        return ("--:--", "--:--")

    fields = data.get("fields")
    rows = data.get("data")
    if not isinstance(fields, list) or not isinstance(rows, list) or len(rows) == 0:
        return ("--:--", "--:--")

    rise_idx = None
    set_idx = None
    for idx, col in enumerate(fields):
        label = str(col).lower()
        if "rise" in label and rise_idx is None:
            rise_idx = idx
        elif "set" in label and set_idx is None:
            set_idx = idx

    row = rows[0]
    if not isinstance(row, list):
        return ("--:--", "--:--")

    sunrise = _extract_hhmm(row[rise_idx]) if (rise_idx is not None and rise_idx < len(row)) else "--:--"
    sunset = _extract_hhmm(row[set_idx]) if (set_idx is not None and set_idx < len(row)) else "--:--"
    return (sunrise, sunset)


def parse_aqhi(data, station_name):
    """Parse HK EPD aqhi-individual JSON array into (aqhi_str, health_risk_str)."""
    if not isinstance(data, list) or len(data) == 0:
        return ("--", "N/A")

    target = _normalize_name(station_name)
    chosen = None
    fallback = None
    for item in data:
        if not isinstance(item, dict):
            continue
        if fallback is None:
            fallback = item
        name = _normalize_name(item.get("station", item.get("stationName", "")))
        if target and name == target:
            chosen = item
            break

    chosen = chosen if chosen is not None else fallback
    if chosen is None:
        return ("--", "N/A")

    aqhi_raw = chosen.get("aqhi", "--")
    aqhi_str = str(aqhi_raw).strip() if (aqhi_raw is not None and str(aqhi_raw).strip()) else "--"
    risk_raw = chosen.get("health_risk", chosen.get("healthRisk", chosen.get("risk", "N/A")))
    risk_str = str(risk_raw).strip() if risk_raw else "N/A"
    return (aqhi_str, risk_str)


def is_daytime_hkt(hour, minute, sunrise_hhmm, sunset_hhmm):
    """Return True if current HKT time falls between sunrise and sunset."""
    now_mins = int(hour) * 60 + int(minute)
    rise_mins = _hhmm_to_minutes(sunrise_hhmm)
    set_mins = _hhmm_to_minutes(sunset_hhmm)
    if rise_mins is None:
        rise_mins = 6 * 60
    if set_mins is None:
        set_mins = 18 * 60 + 30
    return rise_mins <= now_mins < set_mins


def build_demo_state(scenario):
    """Return an offline sample WeatherState for 'umbrella', 'sunhat', or 'clear'."""
    key = str(scenario).lower().strip()
    if key == "umbrella":
        state = WeatherState(
            current_temp=24,
            low_temp=22,
            high_temp=27,
            sunset="18:42",
            sunrise="06:12",
            uv_index=3,
            uv_desc="Moderate",
            aqhi="3",
            aqhi_risk="Low",
            rainfall_district_mm=4.5,
            rainfall_hk_max_mm=12.0,
            current_icon=63,
            psr="High",
            station_name="Hong Kong Observatory",
            updated_at="08:30",
            is_daytime=True,
        )
    elif key == "sunhat":
        state = WeatherState(
            current_temp=31,
            low_temp=27,
            high_temp=33,
            sunset="19:08",
            sunrise="05:40",
            uv_index=8,
            uv_desc="Very High",
            aqhi="5",
            aqhi_risk="Moderate",
            rainfall_district_mm=0.0,
            rainfall_hk_max_mm=0.0,
            current_icon=50,
            psr="Low",
            station_name="Hong Kong Observatory",
            updated_at="12:15",
            is_daytime=True,
        )
    else:
        state = WeatherState(
            current_temp=19,
            low_temp=16,
            high_temp=22,
            sunset="17:43",
            sunrise="06:58",
            uv_index=None,
            uv_desc="",
            aqhi="4",
            aqhi_risk="Moderate",
            rainfall_district_mm=0.0,
            rainfall_hk_max_mm=0.0,
            current_icon=60,
            psr="Low",
            station_name="Hong Kong Observatory",
            updated_at="19:30",
            is_daytime=False,
        )
    state.evaluate()
    return state
