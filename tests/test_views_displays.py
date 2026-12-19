"""Tests for multi-display e-Paper rendering, rotation, SSD16xx driver, and MicroPython portability."""

import ast
from pathlib import Path
import tempfile
import unittest

from shared.canvas import BLACK, WHITE, MonoCanvas
from shared.displays import DISPLAY_PROFILES, get_display_profile, list_display_profiles
from shared.epd_driver import SSD16xxDriver
from shared.epd_view import render_epd, render_offline
from shared.model import build_demo_state
from views.epd_preview_view import canvas_to_pgm_bytes, save_pgm

ROOT = Path(__file__).resolve().parent.parent


class _MockSpiBus:
    """Records SSD16xx commands and data payloads without hardware."""

    def __init__(self):
        self.commands = []
        self.data = {}
        self.last_cmd = None
        self.reset_count = 0

    def reset(self):
        self.reset_count += 1

    def send_command(self, cmd):
        self.commands.append(cmd)
        self.last_cmd = cmd

    def send_data(self, payload):
        self.data.setdefault(self.last_cmd, []).append(bytes(payload))

    def wait_busy(self):
        pass

    def sleep_ms(self, _ms):
        pass


class TestCanvasRotation(unittest.TestCase):
    def test_buffer_packing_and_rotations(self):
        c = MonoCanvas(16, 8)
        self.assertEqual(len(c.buffer), 16)
        c.pixel(0, 0, BLACK)
        self.assertEqual(c.buffer[0], 0x7F)
        self.assertEqual(c.rotated_buffer(0), c.buffer)
        self.assertEqual(c.rotated_buffer(180)[-1], 0xFE)

        # 90 deg CW: (0,0) in 16x8 moves to (7,0) in 8x16 -> byte 0 LSB cleared (0xFE)
        rot90 = c.rotated_buffer(90)
        self.assertEqual(len(rot90), 16)
        self.assertEqual(rot90[0], 0xFE)

        # 270 deg CW: (0,0) in 16x8 moves to (0,15) in 8x16 -> last byte MSB cleared (0x7F)
        rot270 = c.rotated_buffer(270)
        self.assertEqual(len(rot270), 16)
        self.assertEqual(rot270[-1], 0x7F)


class TestMultiDisplayViews(unittest.TestCase):
    def test_registry_has_expected_displays(self):
        keys = {k for k, _ in list_display_profiles()}
        self.assertTrue({"4in26", "4in2", "3in7", "3in7-land", "2in9", "2in9-land"}.issubset(keys))
        with self.assertRaises(ValueError):
            get_display_profile("unknown_panel")

    def test_all_profiles_render_cue_or_blank_upper_two_thirds(self):
        for key, prof in list_display_profiles():
            w, h = prof["width"], prof["height"]
            hero_h = int(h * 0.65)
            buffers = {}

            for scenario in ("umbrella", "sunhat", "clear"):
                canvas = MonoCanvas(w, h)
                state = build_demo_state(scenario)
                render_epd(canvas, state)
                buffers[scenario] = bytes(canvas.buffer)

                pgm = canvas_to_pgm_bytes(canvas)
                header = f"P5\n{w} {h}\n255\n".encode("ascii")
                self.assertTrue(pgm.startswith(header), f"{key} header mismatch")
                self.assertEqual(len(pgm), len(header) + w * h, f"{key} size mismatch")

                # Upper 2/3 MUST be 100% blank white when neither umbrella nor sun hat is needed
                hero_black = sum(
                    1 for y in range(hero_h) for x in range(w) if canvas.get_pixel(x, y) == BLACK
                )
                if scenario == "clear":
                    self.assertEqual(hero_black, 0, f"{key} clear state should have blank hero area")
                else:
                    self.assertGreater(hero_black, 100, f"{key} {scenario} should draw a bold symbol")

                # Lower 1/3 MUST contain the weather metrics
                info_black = sum(
                    1 for y in range(hero_h, h) for x in range(w) if canvas.get_pixel(x, y) == BLACK
                )
                self.assertGreater(info_black, 50, f"{key} lower third should render metrics")

            self.assertNotEqual(buffers["umbrella"], buffers["sunhat"], f"{key} icons must differ")
            self.assertNotEqual(buffers["umbrella"], buffers["clear"], f"{key} umbrella vs clear")

    def test_offline_and_save_pgm(self):
        canvas = MonoCanvas(296, 128)
        render_offline(canvas, "NO WIFI")
        self.assertTrue(any(b != 0xFF for b in canvas.buffer))
        with tempfile.TemporaryDirectory() as tmp:
            out = save_pgm(canvas, Path(tmp) / "test.pgm")
            self.assertTrue(out.read_bytes().startswith(b"P5\n296 128\n255\n"))

    def test_driver_matches_all_profiles(self):
        for key, prof in DISPLAY_PROFILES.items():
            bus = _MockSpiBus()
            driver = SSD16xxDriver(bus, prof)
            canvas = MonoCanvas(prof["width"], prof["height"])
            render_epd(canvas, build_demo_state("umbrella"))

            driver.init()
            driver.display_canvas(canvas)
            driver.sleep()

            self.assertEqual(bus.reset_count, 1, key)
            for cmd in (0x12, 0x01, 0x11, 0x44, 0x45, 0x4E, 0x4F, 0x24, 0x22, 0x20, 0x10):
                self.assertIn(cmd, bus.commands, f"{key} missing command {hex(cmd)}")

            # RAM payload length must match panel native resolution
            expected_bytes = (prof["native_w"] // 8) * prof["native_h"]
            self.assertEqual(len(bus.data[0x24][0]), expected_bytes, f"{key} wrong RAM size")

            # Verify X-address format (4 bytes for 16-bit SSD1677, 2 bytes for SSD1680/SSD1683)
            expected_x_len = 4 if prof["addr16_x"] else 2
            self.assertEqual(len(bus.data[0x44][0]), expected_x_len, f"{key} wrong 0x44 len")


class TestMicroPythonPortability(unittest.TestCase):
    def test_shared_and_pico_avoid_cpython_only_features(self):
        forbidden_imports = {"typing", "dataclasses", "pathlib", "datetime", "urllib"}
        for folder in (ROOT / "shared", ROOT / "pico"):
            for py_file in folder.glob("*.py"):
                tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertNotIn(alias.name.split(".")[0], forbidden_imports, py_file.name)
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        self.assertNotIn(node.module.split(".")[0], forbidden_imports, py_file.name)
                        self.assertFalse(
                            node.module == "__future__" and any(a.name == "annotations" for a in node.names),
                            py_file.name,
                        )
                    if folder.name == "shared" and isinstance(node, ast.FunctionDef):
                        anns = [a.annotation for a in node.args.args + node.args.kwonlyargs if a.annotation]
                        if node.returns:
                            anns.append(node.returns)
                        for ann in anns:
                            self.assertNotIsInstance(ann, ast.Subscript, f"{py_file.name}:{node.name}")
                            self.assertNotIsInstance(ann, ast.BinOp, f"{py_file.name}:{node.name}")


if __name__ == "__main__":
    unittest.main()
