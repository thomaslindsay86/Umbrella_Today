"""Wi-Fi, NTP (HKT), and memory-safe HKO/EPD fetcher returning WeatherState."""

import gc
import time

import network
import ntptime

try:
    import requests
except ImportError:
    import urequests as requests

from shared.model import (
    WeatherState,
    is_daytime_hkt,
    parse_aqhi,
    parse_flw,
    parse_fnd,
    parse_rhrread,
    parse_srs,
)

_srs_cache = {}
_HKT_OFFSET_SECONDS = 8 * 3600


def connect_wifi(ssid, password, timeout_s=20):
    """Connect Pico 2 W to Wi-Fi and return True if connected."""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if wlan.isconnected():
        return True
    wlan.connect(ssid, password)
    start = time.time()
    while not wlan.isconnected():
        if (time.time() - start) > timeout_s:
            return False
        time.sleep_ms(250)
    return True


def sync_time_hkt():
    """Synchronize the Pico RTC via NTP (UTC); returns True on success."""
    try:
        ntptime.settime()
        return True
    except OSError:
        return False


def now_hkt_tuple():
    """Return localtime tuple shifted to Hong Kong Time (UTC+8)."""
    return time.localtime(time.time() + _HKT_OFFSET_SECONDS)


def _fetch_json(url):
    resp = None
    try:
        resp = requests.get(url)
        return resp.json()
    finally:
        if resp is not None:
            resp.close()
        gc.collect()


def fetch_weather_state(cfg):
    """Fetch HKO + EPD feeds sequentially and return an evaluated WeatherState."""
    now = now_hkt_tuple()
    year, month, day, hour, minute = now[0], now[1], now[2], now[3], now[4]
    date_key = "%04d-%02d-%02d" % (year, month, day)
    today_yyyymmdd = "%04d%02d%02d" % (year, month, day)

    raw = _fetch_json(cfg.HKO_RHRREAD_URL)
    cur = parse_rhrread(raw, cfg.HKO_TEMP_STATION, cfg.HKO_RAIN_DISTRICT)
    del raw
    gc.collect()

    raw = _fetch_json(cfg.HKO_FND_URL)
    fnd = parse_fnd(raw, today_yyyymmdd)
    del raw
    gc.collect()

    forecast_desc = ""
    try:
        raw = _fetch_json(cfg.HKO_FLW_URL)
        forecast_desc = parse_flw(raw)
        del raw
        gc.collect()
    except OSError:
        pass

    if date_key in _srs_cache:
        sunrise, sunset = _srs_cache[date_key]
    else:
        sunrise, sunset = ("--:--", "--:--")
        try:
            url = cfg.HKO_SRS_URL_TEMPLATE.format(year=year, month=month, day=day)
            raw = _fetch_json(url)
            sunrise, sunset = parse_srs(raw)
            del raw
            gc.collect()
            if sunset != "--:--":
                _srs_cache.clear()
                _srs_cache[date_key] = (sunrise, sunset)
        except OSError:
            pass

    aqhi, aqhi_risk = ("--", "OFF")
    if cfg.ENABLE_AQHI:
        aqhi, aqhi_risk = ("--", "N/A")
        try:
            raw = _fetch_json(cfg.EPD_AQHI_URL)
            aqhi, aqhi_risk = parse_aqhi(raw, cfg.EPD_AQHI_STATION)
            del raw
            gc.collect()
        except OSError:
            pass

    state = WeatherState(
        current_temp=cur["current_temp"],
        low_temp=fnd["low_temp"],
        high_temp=fnd["high_temp"],
        sunset=sunset,
        sunrise=sunrise,
        uv_index=cur["uv_index"],
        uv_desc=cur["uv_desc"],
        aqhi=aqhi,
        aqhi_risk=aqhi_risk,
        rainfall_district_mm=cur["rainfall_district_mm"],
        rainfall_hk_max_mm=cur["rainfall_hk_max_mm"],
        current_icon=cur["current_icon"],
        forecast_icon=fnd["forecast_icon"],
        psr=fnd["psr"],
        forecast_weather=fnd["forecast_weather"],
        forecast_desc=forecast_desc,
        warnings=cur["warnings"],
        station_name=cur["station_name"],
        updated_at=cur["updated_at"],
        is_daytime=is_daytime_hkt(hour, minute, sunrise, sunset),
        is_stale=False,
    )
    state.evaluate(cfg.ADVICE_RULES)
    return state
