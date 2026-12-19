"""Unified SSD1677 / SSD1680 / SSD1683 e-Paper driver (MicroPython & CPython).

Separates controller commands from platform SPI code: pass any small `bus`
object implementing reset(), send_command(cmd), send_data(data), wait_busy(),
and sleep_ms(ms).
"""


class SSD16xxDriver:
    """Profile-driven e-Paper driver supporting all registered B&W displays."""

    def __init__(self, bus, profile, rotate_180=False):
        self.bus = bus
        self.profile = profile
        self.rotate_180 = bool(rotate_180)
        self.native_w = int(profile["native_w"])
        self.native_h = int(profile["native_h"])

    def _set_window(self, x_start, y_start, x_end, y_end):
        if self.profile.get("addr16_x"):
            # SSD1677 expects 16-bit pixel X coordinates (low byte, high byte).
            self.bus.send_command(0x44)
            self.bus.send_data((
                x_start & 0xFF,
                (x_start >> 8) & 0x03,
                x_end & 0xFF,
                (x_end >> 8) & 0x03,
            ))
        else:
            # SSD1680 / SSD1683 expect byte-aligned X addresses (x // 8).
            self.bus.send_command(0x44)
            self.bus.send_data((x_start >> 3, x_end >> 3))

        self.bus.send_command(0x45)
        self.bus.send_data((
            y_start & 0xFF,
            (y_start >> 8) & 0x03,
            y_end & 0xFF,
            (y_end >> 8) & 0x03,
        ))

    def _set_cursor(self, x_start, y_start):
        if self.profile.get("addr16_x"):
            self.bus.send_command(0x4E)
            self.bus.send_data((x_start & 0xFF, (x_start >> 8) & 0x03))
        else:
            self.bus.send_command(0x4E)
            self.bus.send_data((x_start >> 3,))

        self.bus.send_command(0x4F)
        self.bus.send_data((y_start & 0xFF, (y_start >> 8) & 0x03))

    def init(self):
        """Wake and configure the panel using settings from `self.profile`."""
        self.bus.reset()
        self.bus.wait_busy()

        self.bus.send_command(0x12)  # Software reset
        self.bus.wait_busy()

        self.bus.send_command(0x18)  # Internal temperature sensor
        self.bus.send_data((0x80,))

        soft_start = self.profile.get("soft_start")
        if soft_start:
            self.bus.send_command(0x0C)  # Booster soft start
            self.bus.send_data(soft_start)

        self.bus.send_command(0x01)  # Driver output control (gate count)
        self.bus.send_data(self.profile["driver_out"])

        self.bus.send_command(0x3C)  # Border waveform
        self.bus.send_data((self.profile["border"],))

        y_dec = bool(self.profile.get("y_dec", False))
        self.bus.send_command(0x11)  # Data entry mode: 0x01 (Y-) or 0x03 (Y+)
        self.bus.send_data((0x01 if y_dec else 0x03,))

        if y_dec:
            self._set_window(0, self.native_h - 1, self.native_w - 1, 0)
            self._set_cursor(0, self.native_h - 1)
        else:
            self._set_window(0, 0, self.native_w - 1, self.native_h - 1)
            self._set_cursor(0, 0)
        self.bus.wait_busy()

    def display_canvas(self, canvas):
        """Rotate canvas to panel orientation, upload RAM, and trigger refresh."""
        total_rot = (int(self.profile.get("hw_rotation", 0)) + (180 if self.rotate_180 else 0)) % 360
        raw_buf = canvas.rotated_buffer(total_rot)

        self.bus.send_command(0x24)  # Write black/white RAM
        self.bus.send_data(raw_buf)

        self.bus.send_command(0x22)  # Display update control
        self.bus.send_data((self.profile.get("update_seq", 0xF7),))
        self.bus.send_command(0x20)  # Master activation
        self.bus.wait_busy()

    def sleep(self):
        """Safely power down high voltages and enter deep sleep."""
        self.bus.send_command(0x22)
        self.bus.send_data((0x83,))
        self.bus.send_command(0x20)
        self.bus.wait_busy()

        self.bus.send_command(0x10)  # Deep sleep mode
        self.bus.send_data((0x01,))
        self.bus.sleep_ms(200)
