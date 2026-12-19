"""MicroPython MVC Controller for Raspberry Pi Pico 2 W.

Copy `shared/` and the files inside `pico/` onto the Pico filesystem root.
Set `DISPLAY_PROFILE` in `pico_config.py` to match your Waveshare panel.
"""

import gc
import time

import pico_config as cfg
from pico_spi import PicoSpiBus
from shared.canvas import MonoCanvas
from shared.displays import get_display_profile
from shared.epd_driver import SSD16xxDriver
from shared.epd_view import render_epd, render_offline
from wifi_fetch import connect_wifi, fetch_weather_state, sync_time_hkt


def _push(driver, canvas):
    driver.init()
    driver.display_canvas(canvas)
    driver.sleep()


def main():
    profile = get_display_profile(cfg.DISPLAY_PROFILE)
    bus = PicoSpiBus(
        spi_id=cfg.EPD_SPI_ID,
        sck=cfg.EPD_SCK_PIN,
        mosi=cfg.EPD_MOSI_PIN,
        cs=cfg.EPD_CS_PIN,
        dc=cfg.EPD_DC_PIN,
        rst=cfg.EPD_RST_PIN,
        busy=cfg.EPD_BUSY_PIN,
        baudrate=cfg.EPD_BAUDRATE,
    )
    driver = SSD16xxDriver(bus, profile, rotate_180=cfg.EPD_ROTATE_180)
    canvas = MonoCanvas(profile["width"], profile["height"])

    last_state = None
    last_ntp_sync = 0

    while True:
        gc.collect()
        if not connect_wifi(cfg.WIFI_SSID, cfg.WIFI_PASSWORD):
            render_offline(canvas, "NO WIFI")
            _push(driver, canvas)
            time.sleep(60)
            continue

        if last_ntp_sync == 0 or (time.time() - last_ntp_sync) > 21600:
            if sync_time_hkt():
                last_ntp_sync = time.time()

        try:
            state = fetch_weather_state(cfg)
            last_state = state
            render_epd(canvas, state)
        except Exception:  # noqa: BLE001 — keep doorway loop running
            if last_state is not None:
                last_state.is_stale = True
                render_epd(canvas, last_state)
            else:
                render_offline(canvas, "API ERROR")

        _push(driver, canvas)
        gc.collect()
        time.sleep(cfg.REFRESH_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
