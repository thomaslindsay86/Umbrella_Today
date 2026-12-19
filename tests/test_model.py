"""Unit tests for the shared MVC Model (shared/model.py)."""

import unittest

from shared.model import (
    WeatherState,
    build_demo_state,
    is_daytime_hkt,
    parse_aqhi,
    parse_flw,
    parse_fnd,
    parse_rhrread,
    parse_srs,
)


class TestParsers(unittest.TestCase):
    def test_parse_rhrread_nighttime_empty_uv_and_warning(self):
        payload = {
            "updateTime": "2026-12-19T19:00:00+08:00",
            "temperature": {
                "data": [
                    {"place": "King's Park", "value": 18, "unit": "C"},
                    {"place": "Hong Kong Observatory", "value": 19, "unit": "C"},
                ]
            },
            "rainfall": {
                "data": [
                    {"place": "Yau Tsim Mong", "max": 0, "unit": "mm"},
                    {"place": "Tai Po", "max": 1, "unit": "mm"},
                ]
            },
            "uvindex": "",
            "warningMessage": "",
            "icon": [60],
        }
        parsed = parse_rhrread(payload, "Hong Kong Observatory", "Yau Tsim Mong")
        self.assertEqual(parsed["current_temp"], 19.0)
        self.assertEqual(parsed["rainfall_district_mm"], 0.0)
        self.assertEqual(parsed["rainfall_hk_max_mm"], 1.0)
        self.assertIsNone(parsed["uv_index"])
        self.assertEqual(parsed["warnings"], [])
        self.assertEqual(parsed["current_icon"], 60)
        self.assertEqual(parsed["updated_at"], "19:00")

    def test_parse_rhrread_with_uv_and_warnings(self):
        payload = {
            "updateTime": "2026-07-10T13:00:00+08:00",
            "temperature": {"data": [{"place": "Sha Tin", "value": 32, "unit": "C"}]},
            "rainfall": {"data": [{"place": "Sha Tin", "max": 3.5, "unit": "mm"}]},
            "uvindex": {"data": [{"place": "King's Park", "value": 9, "desc": "Very High"}]},
            "warningMessage": ["Amber Rainstorm Warning Signal", ""],
            "icon": [64],
        }
        parsed = parse_rhrread(payload, "Sha Tin", "Sha Tin")
        self.assertEqual(parsed["current_temp"], 32.0)
        self.assertEqual(parsed["rainfall_district_mm"], 3.5)
        self.assertEqual(parsed["uv_index"], 9.0)
        self.assertEqual(parsed["warnings"], ["Amber Rainstorm Warning Signal"])

    def test_parse_fnd_matches_today(self):
        payload = {
            "weatherForecast": [
                {
                    "forecastDate": "20261218",
                    "forecastMaxtemp": {"value": 20},
                    "forecastMintemp": {"value": 15},
                    "PSR": "Low",
                    "ForecastIcon": 50,
                },
                {
                    "forecastDate": "20261219",
                    "forecastMaxtemp": {"value": 24},
                    "forecastMintemp": {"value": 18},
                    "PSR": "Medium High",
                    "ForecastIcon": 63,
                    "forecastWeather": "Cloudy with occasional rain.",
                },
            ]
        }
        parsed = parse_fnd(payload, "20261219")
        self.assertEqual(parsed["high_temp"], 24.0)
        self.assertEqual(parsed["low_temp"], 18.0)
        self.assertEqual(parsed["psr"], "Medium High")
        self.assertEqual(parsed["forecast_icon"], 63)

    def test_parse_flw_srs_aqhi(self):
        self.assertEqual(parse_flw({"forecastDesc": " Heavy rain. "}), "Heavy rain.")
        srs = {"fields": ["Year", "Month", "Day", "RISE", "SET"], "data": [["2026", "12", "19", "06:58", "17:43"]]}
        self.assertEqual(parse_srs(srs), ("06:58", "17:43"))
        aqhi = [{"station": "Central / Western", "aqhi": "10+", "health_risk": "Serious"}]
        self.assertEqual(parse_aqhi(aqhi, "Central/Western"), ("10+", "Serious"))
        self.assertEqual(parse_aqhi([], "Central/Western"), ("--", "N/A"))

    def test_is_daytime_hkt(self):
        self.assertTrue(is_daytime_hkt(12, 0, "06:58", "17:43"))
        self.assertFalse(is_daytime_hkt(18, 0, "06:58", "17:43"))
        self.assertTrue(is_daytime_hkt(10, 0, "--:--", "--:--"))
        self.assertFalse(is_daytime_hkt(21, 0, "--:--", "--:--"))


class TestWeatherStateCue(unittest.TestCase):
    def _state(self, **overrides):
        defaults = dict(
            current_icon=50,
            forecast_icon=50,
            psr="Low",
            uv_index=3,
            is_daytime=True,
        )
        defaults.update(overrides)
        st = WeatherState(**defaults)
        st.evaluate()
        return st

    def test_umbrella_triggers(self):
        self.assertEqual(self._state(warnings=["Amber Rainstorm Warning Signal"]).cue, "UMBRELLA")
        self.assertEqual(self._state(rainfall_district_mm=2.0).cue, "UMBRELLA")
        self.assertEqual(self._state(rainfall_hk_max_mm=5.5).cue, "UMBRELLA")
        for icon in (63, 64, 65):
            self.assertEqual(self._state(current_icon=icon).cue, "UMBRELLA")
        for psr in ("Medium High", "High"):
            self.assertEqual(self._state(psr=psr).cue, "UMBRELLA")
        self.assertEqual(self._state(psr="Medium", forecast_desc="Occasional rain.").cue, "UMBRELLA")

    def test_blank_when_neither_needed(self):
        # Standby Signal No. 1 alone does not force umbrella
        self.assertEqual(self._state(warnings=["Standby Signal, No. 1"]).cue, "")
        # Light drizzle alone does not force umbrella
        self.assertEqual(
            self._state(current_icon=62, rainfall_district_mm=0.5, psr="Low", forecast_desc="Light rain patches.").cue,
            "",
        )
        # Nighttime, cloudy, or low UV do not trigger sun hat
        self.assertEqual(self._state(current_icon=50, uv_index=8, is_daytime=False).cue, "")
        self.assertEqual(self._state(current_icon=60, uv_index=8, is_daytime=True).cue, "")
        self.assertEqual(self._state(current_icon=50, uv_index=4, is_daytime=True).cue, "")

    def test_sun_hat_and_umbrella_priority(self):
        self.assertEqual(self._state(current_icon=50, uv_index=6, is_daytime=True).cue, "SUN_HAT")
        # Umbrella takes precedence over Sun Hat
        self.assertEqual(self._state(current_icon=53, uv_index=9, psr="High", is_daytime=True).cue, "UMBRELLA")

    def test_demo_states_and_short_helpers(self):
        self.assertEqual(build_demo_state("umbrella").cue, "UMBRELLA")
        self.assertEqual(build_demo_state("sunhat").cue, "SUN_HAT")
        self.assertEqual(build_demo_state("clear").cue, "")
        hat = build_demo_state("sunhat")
        self.assertEqual(hat.uv_short(), "8")
        self.assertEqual(hat.uv_level(), "V.HI")
        self.assertEqual(hat.aqhi_short(), "5")
        self.assertEqual(hat.aqhi_level(), "MOD")


if __name__ == "__main__":
    unittest.main()
