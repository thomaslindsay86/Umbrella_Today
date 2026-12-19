"""MVC HDMI View: minimalist colour tkinter window responsive to any size.

Upper ~65% shows ONLY the front-and-centre umbrella or sun hat symbol (no text
headline), or stays completely blank when neither is needed. Lower ~35% shows
concise temperature, UV, AQHI, and sunset metrics.
"""

import tkinter as tk
from typing import Callable

from shared_ui_lib.core.palette import (
    ACCENT,
    BG,
    ERROR,
    FG,
    HEX_DARK_PALETTE,
    MUTED,
    OK,
    WARN,
)

from shared.model import WeatherState

BG_COLOR = HEX_DARK_PALETTE.resolve(BG)
DIVIDER_COLOR = "#334155"
TEXT_PRIMARY = HEX_DARK_PALETTE.resolve(FG)
TEXT_MUTED = HEX_DARK_PALETTE.resolve(MUTED)
UMBRELLA_COLOR = "#E0F2FE"
RAIN_ACCENT = HEX_DARK_PALETTE.resolve(ACCENT)
HAT_COLOR = "#FEF3C7"
SUN_ACCENT = HEX_DARK_PALETTE.resolve(WARN)


def _risk_color(level: str) -> str:
    lvl = str(level or "").upper()
    if lvl in ("EXT", "SER", "V.HI"):
        return HEX_DARK_PALETTE.resolve(ERROR)
    if lvl == "HI":
        return "#FB923C"
    if lvl == "MOD":
        return HEX_DARK_PALETTE.resolve(WARN)
    if lvl == "LOW":
        return HEX_DARK_PALETTE.resolve(OK)
    return TEXT_PRIMARY


class HdmiView:
    """Minimalist responsive colour View rendered on a tkinter Canvas."""

    def __init__(
        self,
        root: tk.Tk,
        width: int = 800,
        height: int = 480,
        fullscreen: bool = False,
        on_refresh: Callable[[], None] | None = None,
        on_quit: Callable[[], None] | None = None,
    ) -> None:
        self.root = root
        self.fullscreen = fullscreen
        self._state: WeatherState | None = None
        self._offline_message: str | None = None

        self.root.title("Umbrella Today")
        self.root.configure(bg=BG_COLOR)
        self.root.geometry(f"{width}x{height}")
        if self.fullscreen:
            self.root.attributes("-fullscreen", True)

        self.canvas = tk.Canvas(
            self.root,
            width=width,
            height=height,
            bg=BG_COLOR,
            highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<Configure>", lambda _e: self.redraw())
        self.root.bind("<F11>", self._toggle_fullscreen)
        self.root.bind("<Escape>", self._exit_fullscreen)
        if on_refresh:
            self.root.bind("r", lambda _e: on_refresh())
            self.root.bind("R", lambda _e: on_refresh())
        quit_fn = on_quit if on_quit else self.root.destroy
        self.root.bind("q", lambda _e: quit_fn())
        self.root.bind("Q", lambda _e: quit_fn())

    def _toggle_fullscreen(self, _event=None) -> None:
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def _exit_fullscreen(self, _event=None) -> None:
        if self.fullscreen:
            self.fullscreen = False
            self.root.attributes("-fullscreen", False)

    def render(self, state: WeatherState) -> None:
        """Store and paint the latest WeatherState."""
        self._state = state
        self._offline_message = None
        self.redraw()

    def render_offline(self, message: str = "OFFLINE") -> None:
        """Show a minimal centered offline message."""
        self._offline_message = message
        self.redraw()

    def _draw_umbrella(self, c: tk.Canvas, cx: float, cy: float, size: float, simple: bool) -> None:
        s = size / 220.0
        if not simple:
            for dx0, dy0, dx1, dy1 in ((-56, -110, -68, -86), (0, -118, -12, -94), (56, -108, 44, -84)):
                c.create_line(
                    cx + dx0 * s, cy + dy0 * s, cx + dx1 * s, cy + dy1 * s,
                    fill=RAIN_ACCENT, width=max(2, 6 * s), capstyle=tk.ROUND,
                )
        oy = cy + (8 * s if not simple else 0)
        c.create_line(cx, oy - 82 * s, cx, oy - 60 * s, fill=UMBRELLA_COLOR, width=max(2, 8 * s), capstyle=tk.ROUND)
        c.create_arc(
            cx - 98 * s, oy - 68 * s, cx + 98 * s, oy + 80 * s,
            start=0, extent=180, fill=UMBRELLA_COLOR, outline=UMBRELLA_COLOR, style=tk.CHORD,
        )
        for scx in (-64, 0, 64):
            r = 32 * s
            c.create_oval(cx + scx * s - r, oy + 24 * s - r, cx + scx * s + r, oy + 24 * s + r, fill=BG_COLOR, outline=BG_COLOR)
        c.create_line(cx, oy - 6 * s, cx, oy + 76 * s, fill=UMBRELLA_COLOR, width=max(3, 10 * s), capstyle=tk.ROUND)
        c.create_arc(
            cx - 32 * s, oy + 58 * s, cx, oy + 92 * s,
            start=180, extent=180, style=tk.ARC, outline=UMBRELLA_COLOR, width=max(3, 10 * s),
        )

    def _draw_sun_hat(self, c: tk.Canvas, cx: float, cy: float, size: float, simple: bool) -> None:
        s = size / 210.0
        if not simple:
            sx, sy = cx + 70 * s, cy - 64 * s
            sr = 19 * s
            c.create_oval(sx - sr, sy - sr, sx + sr, sy + sr, fill=SUN_ACCENT, outline=SUN_ACCENT)
            for dx0, dy0, dx1, dy1 in (
                (0, -33, 0, -25), (0, 25, 0, 33), (-33, 0, -25, 0), (25, 0, 33, 0),
                (-23, -23, -17, -17), (17, -17, 23, -23), (-23, 23, -17, 17), (17, 17, 23, 23),
            ):
                c.create_line(
                    sx + dx0 * s, sy + dy0 * s, sx + dx1 * s, sy + dy1 * s,
                    fill=SUN_ACCENT, width=max(2, 5 * s), capstyle=tk.ROUND,
                )
            hx, hy = cx - 12 * s, cy + 30 * s
        else:
            hx, hy = cx, cy + 22 * s

        c.create_oval(hx - 106 * s, hy - 29 * s, hx + 106 * s, hy + 29 * s, fill=HAT_COLOR, outline=HAT_COLOR)
        c.create_oval(hx - 70 * s, hy - 19 * s, hx + 70 * s, hy + 15 * s, fill=BG_COLOR, outline=BG_COLOR)
        c.create_arc(
            hx - 56 * s, hy - 62 * s, hx + 56 * s, hy + 58 * s,
            start=0, extent=180, fill=HAT_COLOR, outline=HAT_COLOR, style=tk.CHORD,
        )
        c.create_rectangle(hx - 55 * s, hy - 18 * s, hx + 55 * s, hy - 7 * s, fill="#B45309", outline="")
        c.create_oval(hx - 56 * s, hy - 11 * s, hx + 56 * s, hy + 7 * s, fill=HAT_COLOR, outline=HAT_COLOR)

    def redraw(self) -> None:
        """Repaint the full minimalist layout scaled to current window size."""
        c = self.canvas
        c.delete("all")
        w = max(128, c.winfo_width() or 800)
        h = max(128, c.winfo_height() or 480)

        if self._state is None:
            msg = self._offline_message or "CONNECTING..."
            c.create_text(w / 2, h / 2, text=msg, fill=TEXT_PRIMARY, font=("Segoe UI", max(14, int(min(w, h) * 0.06)), "bold"))
            return

        state = self._state
        hero_h = h * 0.65
        info_h = h - hero_h
        is_compact = (min(w, h) <= 220) or (info_h < 90)

        # Upper ~65%: front-and-centre symbol ONLY, or completely blank
        if state.cue in ("UMBRELLA", "SUN_HAT"):
            icon_size = min(w * 0.66, hero_h * 0.78, 300)
            if state.cue == "UMBRELLA":
                self._draw_umbrella(c, w / 2, hero_h / 2, icon_size, simple=is_compact)
            else:
                self._draw_sun_hat(c, w / 2, hero_h / 2, icon_size, simple=is_compact)

        # Subtle stale indicator only when offline
        if state.is_stale:
            c.create_text(w - 14, 14, text="STALE", anchor="ne", fill=SUN_ACCENT, font=("Segoe UI", 10, "bold"))

        # Hairline divider
        pad = max(12, w * 0.05)
        c.create_line(pad, hero_h, w - pad, hero_h, fill=DIVIDER_COLOR, width=1.5)

        # Lower ~35%: concise metrics strip
        unit = min(w / 800.0, info_h / 168.0)

        def fs(pt: int) -> int:
            return max(9, int(round(pt * max(0.55, unit))))

        cur_str = f"{state.temp_short(state.current_temp)}°"
        lh_str = f"{state.temp_short(state.low_temp)}° / {state.temp_short(state.high_temp)}°"
        uv_txt = f"{state.uv_short()} {state.uv_level()}".strip()
        aq_txt = f"{state.aqhi_short()} {state.aqhi_level()}".strip()
        sun_txt = state.sunset or "--:--"

        mid_y = hero_h + info_h / 2
        if w < h * 0.85:
            # Portrait layout (e.g. narrow resized window)
            c.create_text(w / 2, hero_h + info_h * 0.28, text=cur_str, fill=TEXT_PRIMARY, font=("Segoe UI", fs(42), "bold"))
            c.create_text(w / 2, hero_h + info_h * 0.50, text=lh_str, fill=TEXT_MUTED, font=("Segoe UI", fs(14)))
            c.create_text(pad, hero_h + info_h * 0.72, text=f"UV {uv_txt}", anchor="w", fill=_risk_color(state.uv_level()), font=("Segoe UI", fs(14), "bold"))
            c.create_text(w - pad, hero_h + info_h * 0.72, text=f"AQ {aq_txt}", anchor="e", fill=_risk_color(state.aqhi_level()), font=("Segoe UI", fs(14), "bold"))
            c.create_text(w / 2, hero_h + info_h * 0.90, text=f"Sunset {sun_txt}", fill=TEXT_PRIMARY, font=("Segoe UI", fs(14)))
            return

        # Landscape 4-column minimalist bar
        col_w = (w - 2 * pad) / 4
        c1_x = pad + col_w * 0.5
        c.create_text(c1_x, mid_y - info_h * 0.10, text=cur_str, fill=TEXT_PRIMARY, font=("Segoe UI", fs(46), "bold"))
        c.create_text(c1_x, mid_y + info_h * 0.25, text=lh_str, fill=TEXT_MUTED, font=("Segoe UI", fs(15)))

        cols = (
            ("UV", uv_txt, _risk_color(state.uv_level())),
            ("AQHI", aq_txt, _risk_color(state.aqhi_level())),
            ("SUNSET", sun_txt, TEXT_PRIMARY),
        )
        for idx, (label, val, color) in enumerate(cols):
            cx = pad + col_w * (idx + 1.5)
            c.create_text(cx, mid_y - info_h * 0.20, text=label, fill=TEXT_MUTED, font=("Segoe UI", fs(13), "bold"))
            c.create_text(cx, mid_y + info_h * 0.10, text=val, fill=color, font=("Segoe UI", fs(26), "bold"))
