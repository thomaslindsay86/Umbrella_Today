"""CLI entry point for Umbrella Today (Windows & Raspberry Pi 3 B+).

Examples:
    py main.py                                          # Live minimalist HDMI window
    py main.py --mode hdmi --demo cycle                 # Cycle Umbrella / Sun Hat / Blank
    py main.py --mode epd-preview --display 4in2        # Preview 4.2" (400x300)
    py main.py --mode pico-preview --display 2in9       # Preview 2.9" (128x296)
    py main.py --list-displays                          # Show all display profiles
    python3 main.py --mode epd --display 3in7           # Drive Waveshare 3.7" HAT on Pi
"""

import argparse
import logging
import tkinter as tk

import config
from controller import AppController
from core.weather_api import fetch_weather_state
from shared_pi_core.displays.profiles import DISPLAY_PROFILES, get_display_profile, list_display_profiles
from views.epd_preview_view import EpdPreviewView
from views.hdmi_view import HdmiView
from views.pi_epd_view import PiEpdView


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Minimalist doorway weather cue display (Umbrella / Sun Hat / Blank)."
    )
    parser.add_argument(
        "--mode",
        choices=("hdmi", "epd-preview", "pico-preview", "epd"),
        default=config.DEFAULT_MODE,
        help="Display mode (default: %(default)s).",
    )
    parser.add_argument(
        "--display",
        choices=tuple(sorted(DISPLAY_PROFILES.keys())),
        default=config.DEFAULT_DISPLAY,
        help="Target e-Paper display profile (default: %(default)s).",
    )
    parser.add_argument(
        "--list-displays",
        action="store_true",
        help="List all built-in e-Paper display profiles and exit.",
    )
    parser.add_argument(
        "--fullscreen",
        action="store_true",
        help="Open HDMI mode in fullscreen (F11 / Esc to toggle).",
    )
    parser.add_argument(
        "--demo",
        choices=("umbrella", "sunhat", "clear", "cycle"),
        default=None,
        help="Show offline sample weather instead of calling live APIs.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Render once and exit (useful for cron or headless PGM exports).",
    )
    parser.add_argument(
        "--save-preview",
        default=None,
        help="Write the native e-Paper framebuffer as a binary PGM image.",
    )
    parser.add_argument(
        "--zoom",
        type=int,
        default=0,
        help="Integer zoom factor for preview window (0 = auto).",
    )
    parser.add_argument(
        "--refresh",
        type=int,
        default=config.REFRESH_INTERVAL_SECONDS,
        help="Refresh interval in seconds (default: %(default)s).",
    )
    return parser.parse_args()


def main() -> None:
    """Parse flags, assemble Model/View/Controller, and start the app."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    args = _parse_args()

    if args.list_displays:
        for key, prof in list_display_profiles():
            print(f"{key:10s}  {prof['name']}  [{prof['controller'].upper()}]")
        return

    profile = get_display_profile(args.display)

    if args.mode == "epd":
        view = PiEpdView(profile, rotate_180=config.EPD_ROTATE_180)
        AppController(view, fetch_fn=fetch_weather_state, demo=args.demo, refresh_seconds=args.refresh).run_loop(once=args.once)
        return

    if args.mode in ("epd-preview", "pico-preview") or (args.mode == "hdmi" and args.save_preview and args.once):
        label = "Pico 2 Framebuffer" if args.mode == "pico-preview" else "Pi e-Paper"
        if args.once:
            view = EpdPreviewView(
                root=None,
                profile=profile,
                target_label=label,
                rotate_180=config.EPD_ROTATE_180,
                save_path=args.save_preview,
            )
            AppController(view, fetch_fn=fetch_weather_state, demo=args.demo, refresh_seconds=args.refresh).run_once()
            if args.save_preview:
                print(f"Saved preview: {args.save_preview}")
            return

        root = tk.Tk()
        ctrl = AppController(view=None, fetch_fn=fetch_weather_state, demo=args.demo, refresh_seconds=args.refresh)
        view = EpdPreviewView(
            root=root,
            profile=profile,
            target_label=label,
            rotate_180=config.EPD_ROTATE_180,
            zoom=args.zoom,
            save_path=args.save_preview,
            on_refresh=ctrl.trigger_tk_refresh,
            on_quit=root.destroy,
        )
        ctrl.view = view
        ctrl.run_tk(root)
        return

    # HDMI colour tkinter view (respects --display aspect size when opened windowed)
    root = tk.Tk()
    ctrl = AppController(view=None, fetch_fn=fetch_weather_state, demo=args.demo, refresh_seconds=args.refresh)
    view = HdmiView(
        root=root,
        width=profile["width"],
        height=profile["height"],
        fullscreen=args.fullscreen,
        on_refresh=ctrl.trigger_tk_refresh,
        on_quit=root.destroy,
    )
    ctrl.view = view
    ctrl.run_tk(root)


if __name__ == "__main__":
    main()
