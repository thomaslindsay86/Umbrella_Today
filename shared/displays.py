"""Registry of supported e-Paper display profiles (MicroPython-compatible).

To add a new B&W Waveshare / SSD16xx display in the future, simply add one
new entry to DISPLAY_PROFILES below — the renderer, preview window, Pi HAT
driver, and Pico 2 W driver all pick it up automatically.
"""

DISPLAY_PROFILES = {
    "4in26": {
        "name": 'Waveshare 4.26" B&W (800x480)',
        "width": 800,
        "height": 480,
        "native_w": 800,
        "native_h": 480,
        "hw_rotation": 0,
        "controller": "ssd1677",
        "addr16_x": True,
        "y_dec": True,
        "driver_out": (0xDF, 0x01, 0x02),
        "soft_start": (0xAE, 0xC7, 0xC3, 0xC0, 0x40),
        "border": 0x01,
        "update_seq": 0xF7,
    },
    "4in2": {
        "name": 'Waveshare 4.2" B&W V2 (400x300)',
        "width": 400,
        "height": 300,
        "native_w": 400,
        "native_h": 300,
        "hw_rotation": 0,
        "controller": "ssd1683",
        "addr16_x": False,
        "y_dec": False,
        "driver_out": (0x2B, 0x01, 0x00),
        "soft_start": None,
        "border": 0x01,
        "update_seq": 0xF7,
    },
    "3in7": {
        "name": 'Waveshare 3.7" B&W Portrait (280x480)',
        "width": 280,
        "height": 480,
        "native_w": 280,
        "native_h": 480,
        "hw_rotation": 0,
        "controller": "ssd1677",
        "addr16_x": True,
        "y_dec": False,
        "driver_out": (0xDF, 0x01, 0x00),
        "soft_start": (0xAE, 0xC7, 0xC3, 0xC0, 0x40),
        "border": 0x05,
        "update_seq": 0xF7,
    },
    "3in7-land": {
        "name": 'Waveshare 3.7" B&W Landscape (480x280)',
        "width": 480,
        "height": 280,
        "native_w": 280,
        "native_h": 480,
        "hw_rotation": 90,
        "controller": "ssd1677",
        "addr16_x": True,
        "y_dec": False,
        "driver_out": (0xDF, 0x01, 0x00),
        "soft_start": (0xAE, 0xC7, 0xC3, 0xC0, 0x40),
        "border": 0x05,
        "update_seq": 0xF7,
    },
    "2in9": {
        "name": 'Waveshare 2.9" B&W V2 Portrait (128x296)',
        "width": 128,
        "height": 296,
        "native_w": 128,
        "native_h": 296,
        "hw_rotation": 0,
        "controller": "ssd1680",
        "addr16_x": False,
        "y_dec": False,
        "driver_out": (0x27, 0x01, 0x00),
        "soft_start": None,
        "border": 0x05,
        "update_seq": 0xF7,
    },
    "2in9-land": {
        "name": 'Waveshare 2.9" B&W V2 Landscape (296x128)',
        "width": 296,
        "height": 128,
        "native_w": 128,
        "native_h": 296,
        "hw_rotation": 90,
        "controller": "ssd1680",
        "addr16_x": False,
        "y_dec": False,
        "driver_out": (0x27, 0x01, 0x00),
        "soft_start": None,
        "border": 0x05,
        "update_seq": 0xF7,
    },
}


def get_display_profile(name):
    """Return the profile dict for `name`, or raise ValueError if unknown."""
    key = str(name).strip().lower()
    if key in DISPLAY_PROFILES:
        return DISPLAY_PROFILES[key]
    valid = ", ".join(sorted(DISPLAY_PROFILES.keys()))
    raise ValueError("Unknown display profile '%s'. Valid options: %s" % (name, valid))


def list_display_profiles():
    """Return sorted list of (key, profile_dict) pairs."""
    return [(key, DISPLAY_PROFILES[key]) for key in sorted(DISPLAY_PROFILES.keys())]
