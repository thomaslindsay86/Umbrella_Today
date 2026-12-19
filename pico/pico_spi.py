"""Thin MicroPython SPI0 bus adapter for shared.epd_driver.SSD16xxDriver."""

import time

from machine import Pin, SPI


class PicoSpiBus:
    """Implements the 5-method e-Paper bus interface on Pico 2 W (RP2350)."""

    def __init__(self, spi_id, sck, mosi, cs, dc, rst, busy, baudrate=4_000_000):
        self._cs = Pin(cs, Pin.OUT, value=1)
        self._dc = Pin(dc, Pin.OUT, value=0)
        self._rst = Pin(rst, Pin.OUT, value=1)
        self._busy = Pin(busy, Pin.IN)
        self._spi = SPI(
            spi_id,
            baudrate=baudrate,
            polarity=0,
            phase=0,
            sck=Pin(sck),
            mosi=Pin(mosi),
        )

    def reset(self):
        self._rst.value(1)
        time.sleep_ms(20)
        self._rst.value(0)
        time.sleep_ms(4)
        self._rst.value(1)
        time.sleep_ms(20)

    def send_command(self, cmd):
        self._dc.value(0)
        self._cs.value(0)
        self._spi.write(bytearray((cmd,)))
        self._cs.value(1)

    def send_data(self, data):
        self._dc.value(1)
        self._cs.value(0)
        if isinstance(data, int):
            self._spi.write(bytearray((data,)))
        elif isinstance(data, (bytes, bytearray, memoryview)):
            self._spi.write(data)
        else:
            self._spi.write(bytearray(data))
        self._cs.value(1)

    def wait_busy(self, timeout_ms=15000):
        start = time.ticks_ms()
        while self._busy.value() == 1:
            if time.ticks_diff(time.ticks_ms(), start) > timeout_ms:
                break
            time.sleep_ms(20)

    def sleep_ms(self, ms):
        time.sleep_ms(ms)
