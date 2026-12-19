"""CPython weather client returning the shared MVC WeatherState model.

Uses only the Python standard library (urllib, json, datetime).
All parsing and Umbrella / Sun Hat rules live in shared/model.py.
"""

from datetime import datetime, timedelta, timezone
import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import config
from shared.model import (
    WeatherState,
    is_daytime_hkt,
    parse_aqhi,
    parse_flw,
    parse_fnd,
    parse_rhrread,
    parse_srs,
)

logger = logging.getLogger(__name__)

_HKT = timezone(timedelta(hours=8))
_USER_AGENT = "UmbrellaToday/2.0 (Hong Kong doorway display)"

_srs_cache: dict[str, tuple[str, str]] = {}
_last_state: WeatherState | None = None


class WeatherFetchError(RuntimeError):
    """Raised when core HKO feeds fail and no cached WeatherState exists."""


def _fetch_json(url: str, timeout: int = config.HTTP_TIMEOUT_SECONDS):
    request = Request(url, headers={"User-Agent": _USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _get_sunrise_sunset(now: datetime) -> tuple[str, str]:
    date_key = now.strftime("%Y-%m-%d")
    if date_key in _srs_cache:
        return _srs_cache[date_key]

    url = config.HKO_SRS_URL_TEMPLATE.format(year=now.year, month=now.month, day=now.day)
    try:
        sunrise, sunset = parse_srs(_fetch_json(url))
        if sunset != "--:--":
            _srs_cache[date_key] = (sunrise, sunset)
        return (sunrise, sunset)
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        logger.warning("Could not fetch HKO SRS sunrise/sunset: %s", exc)
        return ("--:--", "--:--")


def _get_aqhi() -> tuple[str, str]:
    if not config.ENABLE_AQHI:
        return ("--", "OFF")
    try:
        return parse_aqhi(_fetch_json(config.EPD_AQHI_URL), config.EPD_AQHI_STATION)
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        logger.warning("Could not fetch EPD AQHI: %s", exc)
        return ("--", "N/A")


def fetch_weather_state() -> WeatherState:
    """Fetch live HKO + EPD feeds and return an evaluated WeatherState.

    If core HKO calls fail and an earlier state is cached, returns that state
    marked ``is_stale=True`` so the display stays informative.
    """
    global _last_state
    now = datetime.now(_HKT)
    today_yyyymmdd = now.strftime("%Y%m%d")

    try:
        rhrread_raw = _fetch_json(config.HKO_RHRREAD_URL)
        fnd_raw = _fetch_json(config.HKO_FND_URL)
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        if _last_state is not None:
            logger.warning("Using stale cached WeatherState after error: %s", exc)
            _last_state.is_stale = True
            return _last_state
        raise WeatherFetchError(f"Failed to fetch HKO weather data: {exc}") from exc

    forecast_desc = ""
    try:
        forecast_desc = parse_flw(_fetch_json(config.HKO_FLW_URL))
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        logger.warning("Could not fetch HKO FLW forecast: %s", exc)

    cur = parse_rhrread(rhrread_raw, config.HKO_TEMP_STATION, config.HKO_RAIN_DISTRICT)
    day = parse_fnd(fnd_raw, today_yyyymmdd)
    sunrise, sunset = _get_sunrise_sunset(now)
    aqhi, aqhi_risk = _get_aqhi()

    state = WeatherState(
        current_temp=cur["current_temp"],
        low_temp=day["low_temp"],
        high_temp=day["high_temp"],
        sunset=sunset,
        sunrise=sunrise,
        uv_index=cur["uv_index"],
        uv_desc=cur["uv_desc"],
        aqhi=aqhi,
        aqhi_risk=aqhi_risk,
        rainfall_district_mm=cur["rainfall_district_mm"],
        rainfall_hk_max_mm=cur["rainfall_hk_max_mm"],
        current_icon=cur["current_icon"],
        forecast_icon=day["forecast_icon"],
        psr=day["psr"],
        forecast_weather=day["forecast_weather"],
        forecast_desc=forecast_desc,
        warnings=cur["warnings"],
        station_name=cur["station_name"],
        updated_at=cur["updated_at"],
        is_daytime=is_daytime_hkt(now.hour, now.minute, sunrise, sunset),
        is_stale=False,
    )
    state.evaluate(config.ADVICE_RULES)
    _last_state = state
    return state
