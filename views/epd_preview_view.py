"""MVC Preview View: pixel-accurate e-Paper / Pico 2 framebuffer preview."""

from pathlib import Path
import tkinter as tk
from typing import Callable

from shared.canvas import MonoCanvas
from shared.epd_view import render_epd, render_offline
from shared.model import WeatherState

_INK_BYTE = 0x18
_PAPER_BYTE = 0xF5


def _build_pgm_lut(ink: int = _INK_BYTE, paper: int = _PAPER_BYTE) -> list[bytes]:
    table: list[bytes] = []
    for byte_val in range(256):
        pixels = bytearray(8)
        for bit in range(8):
            pixels[bit] = paper if (byte_val & (0x80 >> bit)) else ink
        table.append(bytes(pixels))
    return table


_PGM_LUT = _build_pgm_lut()


def canvas_to_pgm_bytes(canvas: MonoCanvas, rotate_180: bool = False) -> bytes:
    """Convert MonoCanvas 1-bit buffer into binary PGM (P5) bytes."""
    buf = canvas.rotated_buffer(180) if rotate_180 else canvas.buffer
    header = f"P5\n{canvas.width} {canvas.height}\n255\n".encode("ascii")
    body = b"".join(_PGM_LUT[b] for b in buf)
    return header + body


def save_pgm(canvas: MonoCanvas, path: str | Path, rotate_180: bool = False) -> Path:
    """Write the native-resolution framebuffer to disk as a binary PGM file."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(canvas_to_pgm_bytes(canvas, rotate_180=rotate_180))
    return out_path


class EpdPreviewView:
    """Tkinter View displaying the exact MonoCanvas buffer for any display profile."""

    def __init__(
        self,
        root: tk.Tk | None,
        profile: dict,
        target_label: str = "e-Paper",
        rotate_180: bool = False,
        zoom: int = 0,
        save_path: str | None = None,
        on_refresh: Callable[[], None] | None = None,
        on_quit: Callable[[], None] | None = None,
    ) -> None:
        self.root = root
        self.profile = profile
        self.rotate_180 = bool(rotate_180)
        self.save_path = save_path
        self.canvas = MonoCanvas(profile["width"], profile["height"])

        # Auto-zoom small panels (e.g. 2.9") so they are easy to inspect on Windows.
        if zoom and zoom >= 1:
            self.zoom = int(zoom)
        else:
            self.zoom = 2 if max(profile["width"], profile["height"]) <= 320 else 1

        self._photo: tk.PhotoImage | None = None
        if self.root is None:
            return

        title = f"Umbrella Today — {target_label}: {profile['name']}"
        self.root.title(title)
        self.root.configure(bg="#262626")
        self.root.resizable(False, False)

        self._img_label = tk.Label(self.root, bg="#262626", borderwidth=0)
        self._img_label.pack(padx=12, pady=(12, 6))

        self._status = tk.StringVar(value="R = Refresh | S = Save PGM | Q = Quit")
        tk.Label(
            self.root, textvariable=self._status, bg="#262626", fg="#D1D5DB", font=("Segoe UI", 9)
        ).pack(pady=(0, 8))

        if on_refresh:
            self.root.bind("r", lambda _e: on_refresh())
            self.root.bind("R", lambda _e: on_refresh())
        self.root.bind("s", lambda _e: self._on_save())
        self.root.bind("S", lambda _e: self._on_save())
        quit_fn = on_quit if on_quit else self.root.destroy
        self.root.bind("q", lambda _e: quit_fn())
        self.root.bind("Q", lambda _e: quit_fn())

    def _refresh_window(self) -> None:
        if self.save_path:
            save_pgm(self.canvas, self.save_path, rotate_180=self.rotate_180)
        if self.root is None:
            return
        photo = tk.PhotoImage(data=canvas_to_pgm_bytes(self.canvas, rotate_180=self.rotate_180))
        if self.zoom > 1:
            photo = photo.zoom(self.zoom, self.zoom)
        self._photo = photo
        self._img_label.configure(image=photo)

    def _on_save(self) -> None:
        dest = self.save_path or f"preview_{self.profile['width']}x{self.profile['height']}.pgm"
        saved = save_pgm(self.canvas, dest, rotate_180=self.rotate_180)
        if self.root is not None:
            self._status.set(f"Saved {saved}  |  R = Refresh | S = Save PGM | Q = Quit")

    def render(self, state: WeatherState) -> None:
        """Render WeatherState onto MonoCanvas and update preview / saved PGM."""
        render_epd(self.canvas, state)
        self._refresh_window()
        if self.root is not None:
            note = " (STALE)" if state.is_stale else ""
            self._status.set(f"Updated {state.updated_at} HKT{note}  |  R = Refresh | S = Save PGM | Q = Quit")

    def render_offline(self, message: str = "OFFLINE") -> None:
        """Render minimal centered offline message."""
        render_offline(self.canvas, message)
        self._refresh_window()
        if self.root is not None:
            self._status.set(f"{message}  |  R = Retry | Q = Quit")
