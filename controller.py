"""MVC Controller (CPython): wires weather fetcher -> WeatherState -> View."""

import logging
import threading
import time
import tkinter as tk
from typing import Callable

from shared.model import WeatherState, build_demo_state

logger = logging.getLogger(__name__)
DEMO_SEQUENCE = ("umbrella", "sunhat", "clear")


class AppController:
    """Coordinates periodic or demo WeatherState updates for any View."""

    def __init__(
        self,
        view,
        fetch_fn: Callable[[], WeatherState] | None = None,
        demo: str | None = None,
        refresh_seconds: int = 900,
    ) -> None:
        self.view = view
        self.fetch_fn = fetch_fn
        self.demo = demo
        self.refresh_seconds = max(5, int(refresh_seconds))
        self._demo_index = 0
        self._fetching = False
        self._after_id: str | None = None

    def _next_demo_state(self) -> WeatherState:
        if self.demo == "cycle":
            name = DEMO_SEQUENCE[self._demo_index % len(DEMO_SEQUENCE)]
            self._demo_index += 1
            return build_demo_state(name)
        return build_demo_state(self.demo or "clear")

    def run_tk(self, root: tk.Tk) -> None:
        """Drive a tkinter-based View (HDMI or e-Paper preview) asynchronously."""
        self._root = root
        self._tk_tick()
        root.mainloop()

    def trigger_tk_refresh(self) -> None:
        """Cancel any scheduled tick and refresh immediately in tkinter mode."""
        if self._after_id is not None:
            self._root.after_cancel(self._after_id)
            self._after_id = None
        self._tk_tick()

    def _tk_tick(self) -> None:
        if self.demo == "cycle":
            self.view.render(self._next_demo_state())
            self._after_id = self._root.after(4500, self._tk_tick)
            return

        if self.demo in DEMO_SEQUENCE:
            self.view.render(build_demo_state(self.demo))
            return

        if self.fetch_fn is None or self._fetching:
            return

        self._fetching = True

        def worker() -> None:
            try:
                state = self.fetch_fn()
                self._root.after(0, self._on_tk_ok, state)
            except Exception as exc:  # noqa: BLE001 — keep doorway UI alive
                logger.warning("Weather update failed: %s", exc)
                self._root.after(0, self._on_tk_err)

        threading.Thread(target=worker, daemon=True).start()

    def _on_tk_ok(self, state: WeatherState) -> None:
        self._fetching = False
        self.view.render(state)
        self._after_id = self._root.after(self.refresh_seconds * 1000, self._tk_tick)

    def _on_tk_err(self) -> None:
        self._fetching = False
        self.view.render_offline("NO NETWORK")
        self._after_id = self._root.after(60_000, self._tk_tick)

    def run_once(self) -> None:
        """Render a single update synchronously (used for --once exports)."""
        if self.demo:
            self.view.render(self._next_demo_state())
            return
        if self.fetch_fn is None:
            self.view.render(build_demo_state("clear"))
            return
        try:
            self.view.render(self.fetch_fn())
        except Exception as exc:  # noqa: BLE001
            logger.warning("Single update failed: %s", exc)
            self.view.render_offline("NO NETWORK")

    def run_loop(self, once: bool = False) -> None:
        """Drive a headless hardware View (Raspberry Pi e-Paper) synchronously."""
        try:
            while True:
                self.run_once()
                if once or self.demo in DEMO_SEQUENCE:
                    break
                time.sleep(max(30, self.refresh_seconds))
        except KeyboardInterrupt:
            logger.info("Stopped by user.")
        finally:
            if hasattr(self.view, "close"):
                self.view.close()
