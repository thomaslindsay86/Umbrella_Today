"""MicroPython MVC Controller for Raspberry Pi Pico 2 W.

Deploy `/lib/shared_ui_lib/`, `shared/` (`model.py`, `icons.py`, `epd_view.py`),
and the files inside `pico/` onto the Pico filesystem root.
Set `DISPLAY_PROFILE` in `pico_config.py` to match your Waveshare panel.
"""

import gc
import time

from machine import Pin, SPI
from shared_ui_lib.core.scheduler import IntervalTimer
from shared_ui_lib.drivers.epd_ssd16xx import SSD16xxAdapter
from shared_ui_lib.drivers.mpy_framebuf import MpySpiBus, make_mpy_mono_fb
from shared_ui_lib.drivers.profiles import get_display_profile

import pico_config as cfg
from shared.epd_view import render_epd, render_offline
from wifi_fetch import connect_wifi, fetch_weather_state, sync_time_hkt


def main():
    profile = get_display_profile(cfg.DISPLAY_PROFILE)
    spi = SPI(
        cfg.EPD_SPI_ID,
        baudrate=cfg.EPD_BAUDRATE,
        polarity=0,
        phase=0,
        sck=Pin(cfg.EPD_SCK_PIN),
        mosi=Pin(cfg.EPD_MOSI_PIN),
    )
    bus = MpySpiBus(
        spi=spi,
        cs=Pin(cfg.EPD_CS_PIN, Pin.OUT, value=1),
        dc=Pin(cfg.EPD_DC_PIN, Pin.OUT, value=0),
        rst=Pin(cfg.EPD_RST_PIN, Pin.OUT, value=1),
        busy=Pin(cfg.EPD_BUSY_PIN, Pin.IN),
    )
    display = SSD16xxAdapter(
        bus,
        profile,
        rotation=180 if cfg.EPD_ROTATE_180 else 0,
        auto_sleep=True,
        fb_backend=make_mpy_mono_fb,
    )

    last_state = None
    ntp_timer = IntervalTimer(21600 * 1000, run_immediately=True)

    while True:
        gc.collect()
        if not connect_wifi(cfg.WIFI_SSID, cfg.WIFI_PASSWORD):
            render_offline(display, "NO WIFI")
            display.show()
            time.sleep(60)
            continue

        if ntp_timer.is_due():
            if sync_time_hkt():
                ntp_timer.mark()

        try:
            state = fetch_weather_state(cfg)
            last_state = state
            render_epd(display, state)
        except Exception:  # noqa: BLE001 — keep doorway loop running
            if last_state is not None:
                last_state.is_stale = True
                render_epd(display, last_state)
            else:
                render_offline(display, "API ERROR")

        display.show()
        gc.collect()
        time.sleep(cfg.REFRESH_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
