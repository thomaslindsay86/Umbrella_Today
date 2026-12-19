"""MVC e-Paper View: minimalist top-2/3 cue + responsive lower-1/3 metrics.

Works cleanly on any DisplayAdapter (e-Paper, OLED, preview) and resolution:
- Large        (e.g. 4.26" 800x480)
- Medium Wide  (e.g. 4.2" 400x300, 3.7" 480x280)
- Medium Tall  (e.g. 3.7" 280x480)
- Compact Wide (e.g. 2.9" 296x128) — uses simplified icon
- Compact Tall (e.g. 2.9" 128x296) — uses simplified icon

Upper 2/3 shows ONLY the umbrella or sun hat symbol (no text headline), and
stays completely blank when neither is needed.
"""

from shared_ui_lib.assets.font_5x7 import FONT_5X7
from shared_ui_lib.core.layout import fit_scale
from shared_ui_lib.core.palette import BG, FG

from shared.icons import draw_sun_hat, draw_umbrella


def _draw_text(display, text, x, y, scale=1, color=FG, bold=False, spacing=1):
    display.draw_text(text, x, y, font=FONT_5X7, color=color, scale=scale, bold=bold, spacing=spacing)


def _draw_centered(display, text, cx, y, scale=1, color=FG, bold=False, spacing=1):
    w = FONT_5X7.measure(text, scale=scale, spacing=spacing, bold=bold)
    display.draw_text(text, int(cx) - w // 2, y, font=FONT_5X7, color=color, scale=scale, bold=bold, spacing=spacing)


def _draw_right(display, text, right_x, y, scale=1, color=FG, bold=False, spacing=1):
    w = FONT_5X7.measure(text, scale=scale, spacing=spacing, bold=bold)
    display.draw_text(text, int(right_x) - w, y, font=FONT_5X7, color=color, scale=scale, bold=bold, spacing=spacing)


def _uv_pair(state):
    """Return concise UV string like '7 HI' or '--'."""
    val = state.uv_short()
    lvl = state.uv_level()
    return ("%s %s" % (val, lvl)) if lvl else val


def _aqhi_pair(state):
    """Return concise AQHI string like '4 MOD' or '--'."""
    val = state.aqhi_short()
    lvl = state.aqhi_level()
    return ("%s %s" % (val, lvl)) if lvl else val


def _render_large(display, state, w, hero_h):
    """4-column minimalist bar for large panels (e.g. 800x480)."""
    info_h = display.height - hero_h
    mid_y = hero_h + info_h // 2
    pad = 36
    usable = w - 2 * pad
    col_w = usable // 4

    cur = "%s°" % state.temp_short(state.current_temp)
    lh = "%s°/%s°" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))
    uv_val = _uv_pair(state)
    aq_val = _aqhi_pair(state)
    sunset = state.sunset or "--:--"

    c1_x = pad + col_w // 2
    _draw_centered(display, cur, c1_x, mid_y - 42, scale=7, color=FG, bold=True)
    _draw_centered(display, lh, c1_x, mid_y + 20, scale=3, color=FG)

    metrics = (
        ("UV", uv_val),
        ("AQHI", aq_val),
        ("SUNSET", sunset),
    )
    for i, (label, value) in enumerate(metrics):
        cx = pad + col_w * (i + 1) + col_w // 2
        _draw_centered(display, label, cx, mid_y - 36, scale=2, color=FG)
        val_scale = 4
        if FONT_5X7.measure(value, scale=val_scale, bold=True) > (col_w - 16):
            val_scale = 3
        val_y = mid_y - 4 if val_scale == 4 else mid_y + 2
        _draw_centered(display, value, cx, val_y, scale=val_scale, color=FG, bold=True)


def _render_medium_wide(display, state, w, hero_h):
    """Clean 2-row strip for 400x300 (4.2") and 480x280 (3.7" landscape)."""
    info_h = display.height - hero_h
    pad = max(14, w // 24)
    row1_y = hero_h + max(8, (info_h // 2 - 28) // 2 + 4)
    row2_y = hero_h + info_h // 2 + max(6, (info_h // 2 - 18) // 2)

    cur = "%s°" % state.temp_short(state.current_temp)
    lh = "%s/%s°" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))
    _draw_text(display, cur, pad, row1_y, scale=4, color=FG, bold=True)
    cur_w = FONT_5X7.measure(cur, scale=4, bold=True)
    _draw_text(display, lh, pad + cur_w + 10, row1_y + 12, scale=2, color=FG)

    _draw_right(display, "SET %s" % (state.sunset or "--:--"), w - pad, row1_y + 10, scale=2, color=FG, bold=True)

    _draw_text(display, "UV %s" % _uv_pair(state), pad, row2_y, scale=2, color=FG, bold=True)
    _draw_right(display, "AQ %s" % _aqhi_pair(state), w - pad, row2_y, scale=2, color=FG, bold=True)


def _render_medium_tall(display, state, w, hero_h):
    """Clean 3-row stack for portrait panels like 280x480 (3.7" portrait)."""
    info_h = display.height - hero_h
    pad = max(12, w // 18)
    row1_y = hero_h + max(10, info_h // 10)
    row2_y = hero_h + info_h // 2 + 2
    row3_y = hero_h + (info_h * 3) // 4 + 6

    cur = "%s°" % state.temp_short(state.current_temp)
    lh = "%s°/%s°" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))
    _draw_centered(display, cur, w // 2, row1_y, scale=6, color=FG, bold=True)
    _draw_centered(display, lh, w // 2, row1_y + 48, scale=2, color=FG)

    _draw_text(display, "UV %s" % _uv_pair(state), pad, row2_y, scale=2, color=FG, bold=True)
    _draw_right(display, "AQ %s" % _aqhi_pair(state), w - pad, row2_y, scale=2, color=FG, bold=True)
    _draw_centered(display, "SET %s" % (state.sunset or "--:--"), w // 2, row3_y, scale=2, color=FG, bold=True)


def _render_compact_tall(display, state, w, hero_h):
    """Ultra-clean stack for narrow portrait panels like 128x296 (2.9" portrait)."""
    info_h = display.height - hero_h
    pad = 6
    row1_y = hero_h + max(6, info_h // 12)
    row2_y = hero_h + info_h // 2 - 4
    row3_y = hero_h + (info_h * 3) // 4 + 2

    cur = "%s°" % state.temp_short(state.current_temp)
    lh = "%s/%s" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))
    _draw_text(display, cur, pad, row1_y, scale=3, color=FG, bold=True)
    _draw_right(display, lh, w - pad, row1_y + 7, scale=1, color=FG)

    _draw_text(display, "UV %s" % state.uv_short(), pad, row2_y, scale=2, color=FG)
    _draw_right(display, "AQ%s" % state.aqhi_short(), w - pad, row2_y, scale=2, color=FG)
    _draw_centered(display, state.sunset or "--:--", w // 2, row3_y, scale=2, color=FG, bold=True)


def _render_compact_wide(display, state, w, hero_h):
    """Single compact band for short wide panels like 296x128 (2.9" landscape)."""
    info_h = display.height - hero_h
    y_main = hero_h + max(5, (info_h - 22) // 2 - 2)
    y_sub = y_main + 18
    col_w = w // 4

    cols = (
        ("%s°" % state.temp_short(state.current_temp), "%s/%s" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))),
        (state.uv_short(), "UV"),
        (state.aqhi_short(), "AQHI"),
        (state.sunset or "--:--", "SET"),
    )
    for i, (main_txt, sub_txt) in enumerate(cols):
        cx = col_w * i + col_w // 2
        m_scale = 2
        if FONT_5X7.measure(main_txt, scale=m_scale, bold=True) > (col_w - 4):
            m_scale = 1
        _draw_centered(display, main_txt, cx, y_main, scale=m_scale, color=FG, bold=True)
        _draw_centered(display, sub_txt, cx, y_sub, scale=1, color=FG)


def render_epd(display, state):
    """Render WeatherState onto any DisplayAdapter (top 2/3 symbol, lower 1/3 info)."""
    w = display.width
    h = display.height
    display.clear(BG)

    hero_h = int(h * 0.65)
    info_h = h - hero_h
    is_compact = (min(w, h) <= 160) or (info_h < 76)

    if state.cue in ("UMBRELLA", "SUN_HAT"):
        max_icon = int(min(w * 0.68, hero_h * 0.78))
        icon_size = max(48, min(260, max_icon))
        cx = w // 2
        cy = hero_h // 2 + (2 if not is_compact else 0)
        if state.cue == "UMBRELLA":
            draw_umbrella(display, cx, cy, size=icon_size, fg=FG, bg=BG, simple=is_compact)
        else:
            draw_sun_hat(display, cx, cy, size=icon_size, fg=FG, bg=BG, simple=is_compact)

    if state.is_stale:
        tag = "!" if w < 200 else "STALE"
        _draw_right(display, tag, w - 8, 6, scale=1 if w < 240 else 2, color=FG, bold=True)

    margin = max(6, w // 28)
    display.draw_rect(margin, hero_h, w - 2 * margin, 2 if h >= 240 else 1, color=FG, fill=True)

    if w >= 600 and info_h >= 120:
        _render_large(display, state, w, hero_h)
    elif w < 200:
        _render_compact_tall(display, state, w, hero_h)
    elif info_h < 80:
        _render_compact_wide(display, state, w, hero_h)
    elif w < 380 and h >= 360:
        _render_medium_tall(display, state, w, hero_h)
    else:
        _render_medium_wide(display, state, w, hero_h)


def render_offline(display, message="OFFLINE"):
    """Render a minimal centered offline message sized for any display."""
    w = display.width
    h = display.height
    display.clear(BG)
    text = str(message).upper()[:18]
    scale = fit_scale(
        text,
        w - 20,
        lambda t, sc: FONT_5X7.measure(t, scale=sc, bold=True),
        max_scale=4,
        min_scale=1,
    )
    _draw_centered(display, text, w // 2, h // 2 - FONT_5X7.line_height(scale) // 2, scale=scale, color=FG, bold=True)
