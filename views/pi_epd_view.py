"""Raspberry Pi 3 B+ SPI adapter and e-Paper View using shared_ui_lib."""

from shared_ui_lib.drivers.cpython_pi_bus import LinuxSpiBus, RpiGpioPin
from shared_ui_lib.drivers.epd_ssd16xx import SSD16xxAdapter

import config
from shared.epd_view import render_epd, render_offline
from shared.model import WeatherState


class PiEpdView:
    """MVC View that pushes rendered frames to any Waveshare B&W HAT via shared_ui_lib."""

    def __init__(self, profile: dict, rotate_180: bool = False) -> None:
        try:
            import RPi.GPIO as GPIO  # type: ignore[import-not-found]
            import spidev  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Pi e-Paper mode requires 'spidev' and 'RPi.GPIO' on a Raspberry Pi. "
                "Use '--mode epd-preview' on Windows."
            ) from exc

        self._gpio = GPIO
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)

        spi = spidev.SpiDev()
        spi.open(config.PI_SPI_BUS, config.PI_SPI_DEVICE)
        spi.max_speed_hz = 4_000_000
        spi.mode = 0

        self._bus = LinuxSpiBus(
            spi=spi,
            rst_pin=RpiGpioPin(GPIO, config.PI_RST_PIN, True, 1),
            dc_pin=RpiGpioPin(GPIO, config.PI_DC_PIN, True, 0),
            cs_pin=RpiGpioPin(GPIO, config.PI_CS_PIN, True, 1),
            busy_pin=RpiGpioPin(GPIO, config.PI_BUSY_PIN, False),
            pwr_pin=RpiGpioPin(GPIO, config.PI_PWR_PIN, True, 1),
        )
        self.display = SSD16xxAdapter(
            self._bus,
            profile,
            rotation=180 if rotate_180 else 0,
            auto_sleep=True,
        )
        self.canvas = self.display

    def render(self, state: WeatherState) -> None:
        render_epd(self.display, state)
        self.display.show()

    def render_offline(self, message: str = "OFFLINE") -> None:
        render_offline(self.display, message)
        self.display.show()

    def close(self) -> None:
        try:
            self.display.close()
        finally:
            self._gpio.cleanup()
