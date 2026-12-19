"""1-bit monochrome framebuffer matching SSD16xx e-Paper panels.

Bit convention:
- MSB-first: pixel x=0 is bit 7 (0x80) of byte 0.
- WHITE = 1 (0xFF fills screen with white paper).
- BLACK = 0 (0x00 fills screen with black ink).

On MicroPython, uses built-in `framebuf.FrameBuffer` (MONO_HMSB) for C speed.
On CPython, uses pure Python with the exact same byte layout so Windows
previews match Raspberry Pi and Pico 2 W output bit-for-bit.
"""

WHITE = 1
BLACK = 0

try:
    import framebuf as _framebuf
except ImportError:
    _framebuf = None

_REV_BYTE = bytes(int("{:08b}".format(i)[::-1], 2) for i in range(256))


class MonoCanvas:
    """1-bit drawing surface supporting arbitrary width x height."""

    def __init__(self, width=800, height=480):
        self.width = int(width)
        self.height = int(height)
        self.stride = (self.width + 7) // 8
        self.buffer = bytearray(self.stride * self.height)
        self._fb = None
        if _framebuf is not None:
            self._fb = _framebuf.FrameBuffer(
                self.buffer, self.width, self.height, _framebuf.MONO_HMSB
            )
        self.clear(WHITE)

    def clear(self, color=WHITE):
        """Fill the entire canvas with WHITE (1) or BLACK (0)."""
        fill_byte = 0xFF if color else 0x00
        if self._fb is not None:
            self._fb.fill(1 if color else 0)
            return
        self.buffer[:] = bytes([fill_byte]) * len(self.buffer)

    def pixel(self, x, y, color=BLACK):
        """Set a single pixel at (x, y), safely clipping out-of-bounds."""
        x = int(x)
        y = int(y)
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return
        if self._fb is not None:
            self._fb.pixel(x, y, 1 if color else 0)
            return
        idx = y * self.stride + (x >> 3)
        mask = 0x80 >> (x & 7)
        if color:
            self.buffer[idx] |= mask
        else:
            self.buffer[idx] &= (~mask) & 0xFF

    def get_pixel(self, x, y):
        """Read a single pixel (0 or 1), returning WHITE if out of bounds."""
        x = int(x)
        y = int(y)
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return WHITE
        idx = y * self.stride + (x >> 3)
        return 1 if (self.buffer[idx] & (0x80 >> (x & 7))) else 0

    def hline(self, x, y, w, color=BLACK):
        """Draw a fast horizontal line from (x, y) with width w."""
        x = int(x)
        y = int(y)
        w = int(w)
        if y < 0 or y >= self.height or w <= 0:
            return
        x1 = x + w
        if x < 0:
            x = 0
        if x1 > self.width:
            x1 = self.width
        w = x1 - x
        if w <= 0:
            return
        if self._fb is not None:
            self._fb.hline(x, y, w, 1 if color else 0)
            return

        buf = self.buffer
        row_base = y * self.stride
        start_byte = x >> 3
        end_x = x1 - 1
        end_byte = end_x >> 3
        start_bit = x & 7
        end_bit = end_x & 7

        if start_byte == end_byte:
            mask = (0xFF >> start_bit) & (0xFF << (7 - end_bit)) & 0xFF
            idx = row_base + start_byte
            if color:
                buf[idx] |= mask
            else:
                buf[idx] &= (~mask) & 0xFF
            return

        first_mask = 0xFF >> start_bit
        last_mask = (0xFF << (7 - end_bit)) & 0xFF
        idx_first = row_base + start_byte
        idx_last = row_base + end_byte
        if color:
            buf[idx_first] |= first_mask
            buf[idx_last] |= last_mask
        else:
            buf[idx_first] &= (~first_mask) & 0xFF
            buf[idx_last] &= (~last_mask) & 0xFF

        mid_start = idx_first + 1
        if mid_start < idx_last:
            fill_byte = 0xFF if color else 0x00
            buf[mid_start:idx_last] = bytes([fill_byte]) * (idx_last - mid_start)

    def vline(self, x, y, h, color=BLACK):
        """Draw a vertical line from (x, y) with height h."""
        x = int(x)
        y = int(y)
        h = int(h)
        if x < 0 or x >= self.width or h <= 0:
            return
        y1 = y + h
        if y < 0:
            y = 0
        if y1 > self.height:
            y1 = self.height
        if y1 <= y:
            return
        if self._fb is not None:
            self._fb.vline(x, y, y1 - y, 1 if color else 0)
            return
        mask = 0x80 >> (x & 7)
        inv_mask = (~mask) & 0xFF
        buf = self.buffer
        stride = self.stride
        idx = y * stride + (x >> 3)
        if color:
            for _ in range(y1 - y):
                buf[idx] |= mask
                idx += stride
        else:
            for _ in range(y1 - y):
                buf[idx] &= inv_mask
                idx += stride

    def fill_rect(self, x, y, w, h, color=BLACK):
        """Draw a filled rectangle."""
        x0 = max(0, int(x))
        y0 = max(0, int(y))
        x1 = min(self.width, int(x) + int(w))
        y1 = min(self.height, int(y) + int(h))
        if x1 <= x0 or y1 <= y0:
            return
        if self._fb is not None:
            self._fb.fill_rect(x0, y0, x1 - x0, y1 - y0, 1 if color else 0)
            return
        rw = x1 - x0
        for row in range(y0, y1):
            self.hline(x0, row, rw, color)

    def rect_thick(self, x, y, w, h, color=BLACK, thickness=2):
        """Draw a rectangle outline with the given pixel thickness."""
        t = max(1, int(thickness))
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def line(self, x0, y0, x1, y1, color=BLACK):
        """Draw a 1px line using Bresenham's algorithm."""
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        if self._fb is not None:
            self._fb.line(x0, y0, x1, y1, 1 if color else 0)
            return
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def line_thick(self, x0, y0, x1, y1, color=BLACK, thickness=2):
        """Draw a thick line by stamping filled circles along the segment."""
        t = int(thickness)
        if t <= 1:
            self.line(x0, y0, x1, y1, color)
            return
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        r = max(1, t // 2)
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.circle(x0, y0, r, color, fill=True)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color=BLACK, fill=False):
        """Draw a circle centered at (cx, cy) with radius r."""
        cx, cy, r = int(cx), int(cy), int(r)
        if r <= 0:
            self.pixel(cx, cy, color)
            return
        dx = r
        dy = 0
        err = 1 - dx
        while dx >= dy:
            if fill:
                self.hline(cx - dx, cy + dy, 2 * dx + 1, color)
                self.hline(cx - dx, cy - dy, 2 * dx + 1, color)
                self.hline(cx - dy, cy + dx, 2 * dy + 1, color)
                self.hline(cx - dy, cy - dx, 2 * dy + 1, color)
            else:
                self.pixel(cx + dx, cy + dy, color)
                self.pixel(cx - dx, cy + dy, color)
                self.pixel(cx + dx, cy - dy, color)
                self.pixel(cx - dx, cy - dy, color)
                self.pixel(cx + dy, cy + dx, color)
                self.pixel(cx - dy, cy + dx, color)
                self.pixel(cx + dy, cy - dx, color)
                self.pixel(cx - dy, cy - dx, color)
            dy += 1
            if err < 0:
                err += 2 * dy + 1
            else:
                dx -= 1
                err += 2 * (dy - dx + 1)

    def ellipse(self, cx, cy, rx, ry, color=BLACK, fill=False):
        """Draw an ellipse centered at (cx, cy) with radii (rx, ry)."""
        cx, cy, rx, ry = int(cx), int(cy), int(rx), int(ry)
        if rx <= 0 or ry <= 0:
            return
        rx2 = rx * rx
        ry2 = float(ry * ry)
        for dy in range(-ry, ry + 1):
            rem = 1.0 - (dy * dy) / ry2
            if rem < 0:
                continue
            dx = int((rx2 * rem) ** 0.5)
            if fill:
                self.hline(cx - dx, cy + dy, 2 * dx + 1, color)
            else:
                self.pixel(cx - dx, cy + dy, color)
                self.pixel(cx + dx, cy + dy, color)

    def rotated_buffer(self, degrees=0):
        """Return buffer rotated clockwise by 0, 90, 180, or 270 degrees."""
        deg = int(degrees) % 360
        if deg == 0:
            return self.buffer
        if deg == 180:
            src = self.buffer
            total = len(src)
            out = bytearray(total)
            rev = _REV_BYTE
            for i in range(total):
                out[total - 1 - i] = rev[src[i]]
            return out

        w, h = self.width, self.height
        dst = MonoCanvas(h, w)
        if deg == 90:
            for y in range(h):
                nx = h - 1 - y
                for x in range(w):
                    if self.get_pixel(x, y) == BLACK:
                        dst.pixel(nx, x, BLACK)
            return dst.buffer
        if deg == 270:
            for y in range(h):
                for x in range(w):
                    if self.get_pixel(x, y) == BLACK:
                        dst.pixel(y, w - 1 - x, BLACK)
            return dst.buffer
        raise ValueError("Unsupported rotation angle: %s" % degrees)
