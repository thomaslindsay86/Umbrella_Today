"""MVC e-Paper View: minimalist top-2/3 cue + responsive lower-1/3 metrics.

Works cleanly on every registered Waveshare display size AND arbitrary future
resolutions:
- Large       (e.g. 4.26" 800x480)
- Medium Wide (e.g. 4.2" 400x300, 3.7" 480x280)
- Medium Tall (e.g. 3.7" 280x480)
- Compact Wide (e.g. 2.9" 296x128) — uses simplified icon
- Compact Tall (e.g. 2.9" 128x296) — uses simplified icon

Upper 2/3 shows ONLY the umbrella or sun hat symbol (no text headline), and
stays completely blank when neither is needed.
"""

from shared.canvas import BLACK, WHITE
from shared.font import (
    draw_text,
    draw_text_centered,
    draw_text_right,
    measure_text,
)
from shared.icons import draw_sun_hat, draw_umbrella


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


def _render_large(canvas, state, w, hero_h):
    """4-column minimalist bar for large panels (e.g. 800x480)."""
    info_h = canvas.height - hero_h
    mid_y = hero_h + info_h // 2
    pad = 36
    usable = w - 2 * pad
    col_w = usable // 4

    cur = "%s°" % state.temp_short(state.current_temp)
    lh = "%s°/%s°" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))
    uv_val = _uv_pair(state)
    aq_val = _aqhi_pair(state)
    sunset = state.sunset or "--:--"

    # Col 1: temperature prominent on left, low/high neatly below
    c1_x = pad + col_w // 2
    draw_text_centered(canvas, cur, c1_x, mid_y - 42, scale=7, color=BLACK, bold=True)
    draw_text_centered(canvas, lh, c1_x, mid_y + 20, scale=3, color=BLACK)

    # Cols 2-4: label above bold value
    metrics = (
        ("UV", uv_val),
        ("AQHI", aq_val),
        ("SUNSET", sunset),
    )
    for i, (label, value) in enumerate(metrics):
        cx = pad + col_w * (i + 1) + col_w // 2
        draw_text_centered(canvas, label, cx, mid_y - 36, scale=2, color=BLACK)
        val_scale = 4
        if measure_text(value, scale=val_scale, bold=True) > (col_w - 16):
            val_scale = 3
        val_y = mid_y - 4 if val_scale == 4 else mid_y + 2
        draw_text_centered(canvas, value, cx, val_y, scale=val_scale, color=BLACK, bold=True)


def _render_medium_wide(canvas, state, w, hero_h):
    """Clean 2-row strip for 400x300 (4.2") and 480x280 (3.7" landscape)."""
    info_h = canvas.height - hero_h
    pad = max(14, w // 24)
    row1_y = hero_h + max(8, (info_h // 2 - 28) // 2 + 4)
    row2_y = hero_h + info_h // 2 + max(6, (info_h // 2 - 18) // 2)

    cur = "%s°" % state.temp_short(state.current_temp)
    lh = "%s/%s°" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))
    draw_text(canvas, cur, pad, row1_y, scale=4, color=BLACK, bold=True)
    cur_w = measure_text(cur, scale=4, bold=True)
    draw_text(canvas, lh, pad + cur_w + 10, row1_y + 12, scale=2, color=BLACK)

    draw_text_right(canvas, "SET %s" % (state.sunset or "--:--"), w - pad, row1_y + 10, scale=2, color=BLACK, bold=True)

    draw_text(canvas, "UV %s" % _uv_pair(state), pad, row2_y, scale=2, color=BLACK, bold=True)
    draw_text_right(canvas, "AQ %s" % _aqhi_pair(state), w - pad, row2_y, scale=2, color=BLACK, bold=True)


def _render_medium_tall(canvas, state, w, hero_h):
    """Clean 3-row stack for portrait panels like 280x480 (3.7" portrait)."""
    info_h = canvas.height - hero_h
    pad = max(12, w // 18)
    row1_y = hero_h + max(10, info_h // 10)
    row2_y = hero_h + info_h // 2 + 2
    row3_y = hero_h + (info_h * 3) // 4 + 6

    cur = "%s°" % state.temp_short(state.current_temp)
    lh = "%s°/%s°" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))
    draw_text_centered(canvas, cur, w // 2, row1_y, scale=6, color=BLACK, bold=True)
    draw_text_centered(canvas, lh, w // 2, row1_y + 48, scale=2, color=BLACK)

    draw_text(canvas, "UV %s" % _uv_pair(state), pad, row2_y, scale=2, color=BLACK, bold=True)
    draw_text_right(canvas, "AQ %s" % _aqhi_pair(state), w - pad, row2_y, scale=2, color=BLACK, bold=True)
    draw_text_centered(canvas, "SET %s" % (state.sunset or "--:--"), w // 2, row3_y, scale=2, color=BLACK, bold=True)


def _render_compact_tall(canvas, state, w, hero_h):
    """Ultra-clean stack for narrow portrait panels like 128x296 (2.9" portrait)."""
    info_h = canvas.height - hero_h
    pad = 6
    row1_y = hero_h + max(6, info_h // 12)
    row2_y = hero_h + info_h // 2 - 4
    row3_y = hero_h + (info_h * 3) // 4 + 2

    cur = "%s°" % state.temp_short(state.current_temp)
    lh = "%s/%s" % (state.temp_short(state.low_temp), state.temp_short(state.high_temp))
    draw_text(canvas, cur, pad, row1_y, scale=3, color=BLACK, bold=True)
    draw_text_right(canvas, lh, w - pad, row1_y + 7, scale=1, color=BLACK)

    draw_text(canvas, "UV %s" % state.uv_short(), pad, row2_y, scale=2, color=BLACK)
    draw_text_right(canvas, "AQ%s" % state.aqhi_short(), w - pad, row2_y, scale=2, color=BLACK)
    draw_text_centered(canvas, state.sunset or "--:--", w // 2, row3_y, scale=2, color=BLACK, bold=True)


def _render_compact_wide(canvas, state, w, hero_h):
    """Single compact band for short wide panels like 296x128 (2.9" landscape)."""
    info_h = canvas.height - hero_h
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
        if measure_text(main_txt, scale=m_scale, bold=True) > (col_w - 4):
            m_scale = 1
        draw_text_centered(canvas, main_txt, cx, y_main, scale=m_scale, color=BLACK, bold=True)
        draw_text_centered(canvas, sub_txt, cx, y_sub, scale=1, color=BLACK)


def render_epd(canvas, state):
    """Render WeatherState onto any MonoCanvas (top 2/3 symbol, lower 1/3 info)."""
    w = canvas.width
    h = canvas.height
    canvas.clear(WHITE)

    # Upper ~65% reserved purely for the front-and-centre symbol (or blank).
    hero_h = int(h * 0.65)
    info_h = h - hero_h
    is_compact = (min(w, h) <= 160) or (info_h < 76)

    # Draw ONLY Umbrella or Sun Hat; leave completely blank otherwise.
    if state.cue in ("UMBRELLA", "SUN_HAT"):
        max_icon = int(min(w * 0.68, hero_h * 0.78))
        icon_size = max(48, min(260, max_icon))
        cx = w // 2
        cy = hero_h // 2 + (2 if not is_compact else 0)
        if state.cue == "UMBRELLA":
            draw_umbrella(canvas, cx, cy, size=icon_size, fg=BLACK, bg=WHITE, simple=is_compact)
        else:
            draw_sun_hat(canvas, cx, cy, size=icon_size, fg=BLACK, bg=WHITE, simple=is_compact)

    # Subtle stale indicator in top-right corner only when offline/stale
    if state.is_stale:
        tag = "!" if w < 200 else "STALE"
        draw_text_right(canvas, tag, w - 8, 6, scale=1 if w < 240 else 2, color=BLACK, bold=True)

    # Thin minimalist divider separating cue zone from lower-third metrics
    margin = max(6, w // 28)
    canvas.fill_rect(margin, hero_h, w - 2 * margin, 2 if h >= 240 else 1, BLACK)

    # Select lower-third layout suited to current screen geometry
    if w >= 600 and info_h >= 120:
        _render_large(canvas, state, w, hero_h)
    elif w < 200:
        _render_compact_tall(canvas, state, w, hero_h)
    elif info_h < 80:
        _render_compact_wide(canvas, state, w, hero_h)
    elif w < 380 and h >= 360:
        _render_medium_tall(canvas, state, w, hero_h)
    else:
        _render_medium_wide(canvas, state, w, hero_h)


def render_offline(canvas, message="OFFLINE"):
    """Render a minimal centered offline message sized for any display."""
    w = canvas.width
    h = canvas.height
    canvas.clear(WHITE)
    text = str(message).upper()[:18]
    scale = 4
    while scale > 1 and measure_text(text, scale=scale, bold=True) > (w - 20):
        scale -= 1
    draw_text_centered(canvas, text, w // 2, h // 2 - (7 * scale) // 2, scale=scale, color=BLACK, bold=True)
