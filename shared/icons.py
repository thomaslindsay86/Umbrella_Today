"""Scalable minimalist Umbrella and Sun Hat icons for e-Paper displays.

Supports any icon size (~60px to ~260px) so one icon implementation works
cleanly on 2.9", 3.7", 4.2", 4.26", and future display panels.
"""

from shared.canvas import BLACK, WHITE


def draw_umbrella(canvas, cx, cy, size, fg=BLACK, bg=WHITE, simple=False):
    """Draw a bold minimalist open umbrella centered at (cx, cy).

    Args:
        canvas: MonoCanvas target.
        cx, cy: Center coordinates.
        size: Approximate total icon height in pixels.
        fg, bg: Foreground and background colors.
        simple: When True (compact 2.9" screens), omit rain streaks.
    """
    cx = int(cx)
    cy = int(cy)
    s = float(size) / 220.0
    if s < 0.25:
        s = 0.25

    def sc(val):
        return int(round(val * s))

    thick_rain = max(2, sc(6))
    thick_shaft = max(3, sc(10))

    # Optional subtle diagonal rain streaks on medium/large screens
    if not simple:
        drops = (
            (-56, -110, -68, -86),
            (0, -118, -12, -94),
            (56, -108, 44, -84),
        )
        for dx0, dy0, dx1, dy1 in drops:
            canvas.line_thick(
                cx + sc(dx0), cy + sc(dy0), cx + sc(dx1), cy + sc(dy1), fg, thickness=thick_rain
            )

    # Shift slightly up when simple so the silhouette sits dead-centre
    y_off = sc(8) if not simple else 0
    cy = cy + y_off

    # Top ferrule tip
    canvas.line_thick(cx, cy - sc(82), cx, cy - sc(60), fg, thickness=max(3, sc(8)))

    # Semicircular canopy dome
    rx = max(22, sc(98))
    ry = max(18, sc(74))
    rim_y = cy + sc(6)
    ry2 = float(ry * ry)
    rx2 = rx * rx
    for dy in range(-ry, 1):
        rem = 1.0 - (dy * dy) / ry2
        if rem < 0:
            continue
        dx = int((rx2 * rem) ** 0.5)
        canvas.hline(cx - dx, rim_y + dy, 2 * dx + 1, fg)

    # Three crisp scalloped arch cutouts along the bottom rim
    scallop_r = max(7, sc(32))
    scallop_dx = max(14, sc(64))
    for offset in (-scallop_dx, 0, scallop_dx):
        canvas.circle(cx + offset, rim_y + sc(18), scallop_r, bg, fill=True)

    # Thick vertical shaft
    shaft_top = rim_y - sc(16)
    shaft_bottom = cy + sc(76)
    half_sw = max(1, thick_shaft // 2)
    canvas.fill_rect(cx - half_sw, shaft_top, thick_shaft, shaft_bottom - shaft_top, fg)

    # Bold J-handle hook at bottom
    hook_r = max(6, sc(18))
    hook_inner = max(2, hook_r - thick_shaft + max(1, sc(1)))
    hook_cx = cx - hook_r + half_sw
    hook_cy = shaft_bottom
    r2_out = hook_r * hook_r
    r2_in = hook_inner * hook_inner
    for dy in range(0, hook_r + 1):
        for dx in range(-hook_r, hook_r + 1):
            d2 = dx * dx + dy * dy
            if r2_in <= d2 <= r2_out:
                canvas.pixel(hook_cx + dx, hook_cy + dy, fg)
    canvas.circle(hook_cx - (hook_r + hook_inner) // 2, hook_cy, max(2, half_sw), fg, fill=True)


def draw_sun_hat(canvas, cx, cy, size, fg=BLACK, bg=WHITE, simple=False):
    """Draw a bold minimalist wide-brim sun hat centered at (cx, cy).

    Args:
        canvas: MonoCanvas target.
        cx, cy: Center coordinates.
        size: Approximate total icon height in pixels.
        fg, bg: Foreground and background colors.
        simple: When True (compact 2.9" screens), omit the floating sun.
    """
    cx = int(cx)
    cy = int(cy)
    s = float(size) / 210.0
    if s < 0.25:
        s = 0.25

    def sc(val):
        return int(round(val * s))

    if not simple:
        sun_x = cx + sc(70)
        sun_y = cy - sc(64)
        sun_r = max(6, sc(19))
        canvas.circle(sun_x, sun_y, sun_r, fg, fill=True)
        ray_t = max(2, sc(5))
        rays = (
            (0, -33, 0, -25),
            (0, 25, 0, 33),
            (-33, 0, -25, 0),
            (25, 0, 33, 0),
            (-23, -23, -17, -17),
            (17, -17, 23, -23),
            (-23, 23, -17, 17),
            (17, 17, 23, 23),
        )
        for dx0, dy0, dx1, dy1 in rays:
            canvas.line_thick(
                sun_x + sc(dx0), sun_y + sc(dy0), sun_x + sc(dx1), sun_y + sc(dy1), fg, thickness=ray_t
            )
        hx = cx - sc(12)
        hy = cy + sc(30)
    else:
        hx = cx
        hy = cy + sc(22)

    # Wide sweeping brim
    brim_rx = max(24, sc(106))
    brim_ry = max(8, sc(29))
    canvas.ellipse(hx, hy, brim_rx, brim_ry, fg, fill=True)
    # Inner brim cutout so crown separates clearly
    canvas.ellipse(hx, hy - sc(2), max(16, sc(70)), max(5, sc(17)), bg, fill=True)

    # Tall rounded dome crown
    crown_rx = max(14, sc(56))
    crown_ry = max(14, sc(60))
    crown_base = hy - sc(2)
    ry2 = float(crown_ry * crown_ry)
    rx2 = crown_rx * crown_rx
    for dy in range(-crown_ry, 1):
        rem = 1.0 - (dy * dy) / ry2
        if rem < 0:
            continue
        dx = int((rx2 * rem) ** 0.5)
        canvas.hline(hx - dx, crown_base + dy, 2 * dx + 1, fg)

    # Clean contrasting ribbon band across crown base
    band_h = max(3, sc(11))
    canvas.fill_rect(hx - crown_rx + 1, crown_base - sc(18), 2 * crown_rx - 2, band_h, bg)
    # Close crown bottom cleanly against the brim cutout
    canvas.ellipse(hx, crown_base, crown_rx, max(3, sc(9)), fg, fill=True)
