"""Raspberry Pi 3 B+ SPI adapter and e-Paper View for Waveshare B&W displays."""

import logging
import time

import config
from shared.canvas import MonoCanvas
from shared.epd_driver import SSD16xxDriver
from shared.epd_view import render_epd, render_offline
from shared.model import WeatherState

logger = logging.getLogger(__name__)
_SPI_CHUNK_SIZE = 4096


class PiSpiBus:
    """Thin RPi.GPIO + spidev bus adapter used by shared.epd_driver.SSD16xxDriver."""

    def __init__(self) -> None:
        try:
            import RPi.GPIO as GPIO  # type: ignore[import-not-found]
            import spidev  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Pi e-Paper mode requires 'spidev' and 'RPi.GPIO' on a Raspberry Pi. "
                "Use '--mode epd-preview' on Windows."
            ) from exc

        self._gpio = GPIO
        self._spi = spidev.SpiDev()
        self._rst = config.PI_RST_PIN
        self._dc = config.PI_DC_PIN
        self._cs = config.PI_CS_PIN
        self._busy = config.PI_BUSY_PIN
        self._pwr = config.PI_PWR_PIN

        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        for pin in (self._rst, self._dc, self._cs, self._pwr):
            GPIO.setup(pin, GPIO.OUT)
        GPIO.setup(self._busy, GPIO.IN)

        GPIO.output(self._pwr, 1)
        self._spi.open(config.PI_SPI_BUS, config.PI_SPI_DEVICE)
        self._spi.max_speed_hz = 4_000_000
        self._spi.mode = 0

    def reset(self) -> None:
        self._gpio.output(self._pwr, 1)
        self._gpio.output(self._rst, 1)
        time.sleep(0.02)
        self._gpio.output(self._rst, 0)
        time.sleep(0.004)
        self._gpio.output(self._rst, 1)
        time.sleep(0.02)

    def send_command(self, cmd: int) -> None:
        self._gpio.output(self._dc, 0)
        self._gpio.output(self._cs, 0)
        self._spi.writebytes([cmd])
        self._gpio.output(self._cs, 1)

    def send_data(self, data) -> None:
        self._gpio.output(self._dc, 1)
        self._gpio.output(self._cs, 0)
        if isinstance(data, int):
            self._spi.writebytes([data])
        else:
            raw = bytes(data) if not isinstance(data, (bytes, bytearray)) else data
            for offset in range(0, len(raw), _SPI_CHUNK_SIZE):
                self._spi.writebytes2(raw[offset : offset + _SPI_CHUNK_SIZE])
        self._gpio.output(self._cs, 1)

    def wait_busy(self, timeout_s: float = 15.0) -> None:
        deadline = time.monotonic() + timeout_s
        while self._gpio.input(self._busy) == 1:
            if time.monotonic() > deadline:
                logger.warning("Timed out waiting for e-Paper BUSY pin.")
                break
            time.sleep(0.01)

    def sleep_ms(self, ms: int) -> None:
        time.sleep(ms / 1000.0)

    def close(self) -> None:
        try:
            self._spi.close()
        finally:
            self._gpio.output(self._pwr, 0)
            self._gpio.cleanup()


class PiEpdView:
    """MVC View that pushes rendered MonoCanvas frames to any Waveshare B&W HAT."""

    def __init__(self, profile: dict, rotate_180: bool = False) -> None:
        self._bus = PiSpiBus()
        self._driver = SSD16xxDriver(self._bus, profile, rotate_180=rotate_180)
        self.canvas = MonoCanvas(profile["width"], profile["height"])

    def _push(self) -> None:
        self._driver.init()
        self._driver.display_canvas(self.canvas)
        self._driver.sleep()

    def render(self, state: WeatherState) -> None:
        render_epd(self.canvas, state)
        self._push()

    def render_offline(self, message: str = "OFFLINE") -> None:
        render_offline(self.canvas, message)
        self._push()

    def close(self) -> None:
        self._bus.close()
