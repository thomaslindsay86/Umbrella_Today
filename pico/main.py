"""MicroPython MVC Controller for Raspberry Pi Pico 2 W using shared_pi_core.

Deploy `/lib/shared_pi_core/` (including `net/`), `shared/` (`model.py`,
`icons.py`, `epd_view.py`), and `pico/` onto the Pico filesystem root.
Set `DISPLAY_PROFILE` in `pico_config.py` to match your Waveshare panel.
"""

from shared_pi_core.displays.factory import create_display
from shared_pi_core.runner.loop import AppRunner
from shared_pi_core.runtime.scheduler import IntervalTimer

import pico_config as cfg
from shared.epd_view import render_epd, render_offline
from wifi_fetch import connect_wifi, fetch_weather_state, sync_time_hkt


def main():
    display = create_display(
        "epd_ssd16xx",
        profile=cfg.DISPLAY_PROFILE,
        rotation=180 if cfg.EPD_ROTATE_180 else 0,
        auto_sleep=True,
        spi_id=cfg.EPD_SPI_ID,
        baudrate=cfg.EPD_BAUDRATE,
        pin_sck=cfg.EPD_SCK_PIN,
        pin_mosi=cfg.EPD_MOSI_PIN,
        pin_cs=cfg.EPD_CS_PIN,
        pin_dc=cfg.EPD_DC_PIN,
        pin_rst=cfg.EPD_RST_PIN,
        pin_busy=cfg.EPD_BUSY_PIN,
    )

    ntp_timer = IntervalTimer(21600 * 1000, run_immediately=True)

    def _prepare_network():
        if not connect_wifi(cfg.WIFI_SSID, cfg.WIFI_PASSWORD):
            return False
        if ntp_timer.is_due() and sync_time_hkt():
            ntp_timer.mark()
        return True

    runner = AppRunner(
        display=display,
        fetch_fn=lambda: fetch_weather_state(cfg),
        render_fn=render_epd,
        offline_fn=render_offline,
        before_fetch=_prepare_network,
        refresh_ms=cfg.REFRESH_INTERVAL_SECONDS * 1000,
        error_retry_ms=60000,
    )
    runner.run_forever()


if __name__ == "__main__":
    main()
