import unittest
from unittest.mock import AsyncMock, patch

import weather_broker


class WeatherBrokerTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_location_is_rejected_without_provider_call(self):
        with patch.object(weather_broker, "_request_json", new=AsyncMock()) as request:
            result = await weather_broker.resolve_location("  ")

        self.assertEqual(result["error"]["code"], "invalid_input")
        request.assert_not_awaited()

    async def test_duplicate_place_matches_return_candidates(self):
        candidates = [
            {
                "name": "Portland",
                "admin1": "Oregon",
                "country": "United States",
                "latitude": 45.5,
                "longitude": -122.6,
            },
            {
                "name": "Portland",
                "admin1": "Maine",
                "country": "United States",
                "latitude": 43.6,
                "longitude": -70.2,
            },
        ]
        with patch.object(
            weather_broker,
            "_request_json",
            new=AsyncMock(return_value={"ok": True, "data": {"results": candidates}}),
        ):
            result = await weather_broker.resolve_location("Portland")

        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["code"], "ambiguous_location")
        self.assertEqual(len(result["error"]["candidates"]), 2)

    async def test_exact_place_name_is_preferred_over_similarly_named_places(self):
        candidates = [
            {
                "name": "Wellington",
                "admin1": "Wellington Region",
                "country": "New Zealand",
                "latitude": -41.28664,
                "longitude": 174.77557,
            },
            {
                "name": "Wellington Rock",
                "admin1": "Auckland",
                "country": "New Zealand",
                "latitude": -36.57819,
                "longitude": 174.82019,
            },
            {
                "name": "Wellington Central",
                "admin1": "Wellington Region",
                "country": "New Zealand",
                "latitude": -41.28755,
                "longitude": 174.77522,
            },
        ]
        with patch.object(
            weather_broker,
            "_request_json",
            new=AsyncMock(return_value={"ok": True, "data": {"results": candidates}}),
        ):
            result = await weather_broker.resolve_location("Wellington, New Zealand")

        self.assertTrue(result["ok"])
        self.assertEqual(result["location"]["name"], "Wellington")

    async def test_usa_alias_matches_united_states_candidate(self):
        candidates = [
            {
                "name": "Portland",
                "admin1": "Oregon",
                "country": "United States",
                "country_code": "US",
                "latitude": 45.52345,
                "longitude": -122.67621,
            },
            {
                "name": "Portland Heights",
                "admin1": "Oregon",
                "country": "United States",
                "country_code": "US",
                "latitude": 45.50567,
                "longitude": -122.70315,
            },
        ]
        with patch.object(
            weather_broker,
            "_request_json",
            new=AsyncMock(return_value={"ok": True, "data": {"results": candidates}}),
        ):
            result = await weather_broker.resolve_location("Portland, Oregon, USA")

        self.assertTrue(result["ok"])
        self.assertEqual(result["location"]["name"], "Portland")

    async def test_primary_capital_is_selected_over_minor_same_name_place(self):
        candidates = [
            {
                "name": "Berlin",
                "admin1": "State of Berlin",
                "country": "Germany",
                "country_code": "DE",
                "population": 3_426_354,
                "feature_code": "PPLC",
                "latitude": 52.52437,
                "longitude": 13.41053,
            },
            {
                "name": "Berlin",
                "admin1": "Schleswig-Holstein",
                "country": "Germany",
                "country_code": "DE",
                "feature_code": "PPL",
                "latitude": 54.03518,
                "longitude": 10.44908,
            },
        ]
        with patch.object(
            weather_broker,
            "_request_json",
            new=AsyncMock(return_value={"ok": True, "data": {"results": candidates}}),
        ):
            result = await weather_broker.resolve_location("Berlin, Germany")

        self.assertTrue(result["ok"])
        self.assertEqual(result["location"]["name"], "Berlin")
        self.assertEqual(result["location"]["admin1"], "State of Berlin")
        self.assertEqual(result["location"]["country"], "Germany")

    async def test_population_dominance_selects_only_with_tenfold_difference(self):
        candidates = [
            {
                "name": "Springfield",
                "admin1": "Region A",
                "country": "Exampleland",
                "population": 500_000,
                "latitude": 10,
                "longitude": 10,
            },
            {
                "name": "Springfield",
                "admin1": "Region B",
                "country": "Exampleland",
                "population": 40_000,
                "latitude": 20,
                "longitude": 20,
            },
        ]
        with patch.object(
            weather_broker,
            "_request_json",
            new=AsyncMock(return_value={"ok": True, "data": {"results": candidates}}),
        ):
            result = await weather_broker.resolve_location("Springfield")

        self.assertTrue(result["ok"])
        self.assertEqual(result["location"]["admin1"], "Region A")

    async def test_comparable_populations_remain_ambiguous(self):
        candidates = [
            {
                "name": "Springfield",
                "admin1": "Region A",
                "country": "Exampleland",
                "population": 500_000,
                "latitude": 10,
                "longitude": 10,
            },
            {
                "name": "Springfield",
                "admin1": "Region B",
                "country": "Exampleland",
                "population": 60_000,
                "latitude": 20,
                "longitude": 20,
            },
        ]
        with patch.object(
            weather_broker,
            "_request_json",
            new=AsyncMock(return_value={"ok": True, "data": {"results": candidates}}),
        ):
            result = await weather_broker.resolve_location("Springfield")

        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["code"], "ambiguous_location")
        self.assertEqual(len(result["error"]["candidates"]), 2)

    async def test_current_weather_converts_temperature_and_keeps_place(self):
        location = {
            "name": "Chicago",
            "admin1": "Illinois",
            "country": "United States",
            "latitude": 41.88,
            "longitude": -87.63,
            "timezone": "America/Chicago",
        }
        with (
            patch.object(
                weather_broker,
                "resolve_location",
                new=AsyncMock(return_value={"ok": True, "location": location}),
            ),
            patch.object(
                weather_broker,
                "_request_json",
                new=AsyncMock(
                    return_value={
                        "ok": True,
                        "data": {
                            "current": {
                                "time": "2026-12-08T09:00",
                                "temperature_2m": 8.0,
                                "relative_humidity_2m": 75,
                                "weather_code": 61,
                                "wind_speed_10m": 13.0,
                            }
                        },
                    }
                ),
            ),
        ):
            result = await weather_broker.get_current_weather("Chicago")

        self.assertTrue(result["ok"])
        self.assertEqual(result["location"]["name"], "Chicago")
        self.assertEqual(result["temperature_f"], 46.4)
        self.assertEqual(result["conditions"], "Slight rain")

    async def test_forecast_returns_each_requested_day_and_unit_conversion(self):
        location = {
            "name": "Chicago",
            "latitude": 41.88,
            "longitude": -87.63,
            "timezone": "America/Chicago",
        }
        daily = {
            "time": ["2026-12-08", "2026-12-09"],
            "temperature_2m_max": [10, 12],
            "temperature_2m_min": [2, 4],
            "precipitation_probability_max": [40, 55],
            "weather_code": [2, 61],
        }
        with (
            patch.object(
                weather_broker,
                "resolve_location",
                new=AsyncMock(return_value={"ok": True, "location": location}),
            ),
            patch.object(
                weather_broker,
                "_request_json",
                new=AsyncMock(return_value={"ok": True, "data": {"daily": daily}}),
            ),
        ):
            result = await weather_broker.get_forecast("Chicago", 2)

        self.assertTrue(result["ok"])
        self.assertEqual(len(result["forecast"]), 2)
        self.assertEqual(result["forecast"][0]["high_f"], 50.0)
        self.assertEqual(result["forecast"][1]["precipitation_probability_percent"], 55)

    async def test_forecast_rejects_out_of_range_days_without_lookup(self):
        with patch.object(weather_broker, "resolve_location", new=AsyncMock()) as resolve:
            result = await weather_broker.get_forecast("Chicago", 8)

        self.assertEqual(result["error"]["code"], "invalid_input")
        resolve.assert_not_awaited()

    async def test_forecast_rejects_short_provider_response(self):
        location = {
            "name": "Chicago",
            "latitude": 41.88,
            "longitude": -87.63,
            "timezone": "America/Chicago",
        }
        short_daily = {
            "time": ["2026-12-08"],
            "temperature_2m_max": [10],
            "temperature_2m_min": [2],
            "precipitation_probability_max": [40],
            "weather_code": [2],
        }
        with (
            patch.object(
                weather_broker,
                "resolve_location",
                new=AsyncMock(return_value={"ok": True, "location": location}),
            ),
            patch.object(
                weather_broker,
                "_request_json",
                new=AsyncMock(return_value={"ok": True, "data": {"daily": short_daily}}),
            ),
        ):
            result = await weather_broker.get_forecast("Chicago", 2)

        self.assertEqual(result["error"]["code"], "invalid_provider_response")

    async def test_recommendation_applies_strict_umbrella_and_jacket_rules(self):
        forecast_result = {
            "ok": True,
            "location": {"name": "Chicago", "country": "United States"},
            "forecast": [
                {
                    "date": "2026-12-09",
                    "high_c": 23.0,
                    "high_f": 73.4,
                    "low_c": 14.9,
                    "low_f": 58.8,
                    "precipitation_probability_percent": 40.1,
                    "conditions": "Rain",
                }
            ],
        }
        with patch.object(
            weather_broker,
            "get_forecast",
            new=AsyncMock(return_value=forecast_result),
        ) as get_forecast:
            result = await weather_broker.get_travel_recommendation(
                "Chicago", "2026-12-09"
            )

        self.assertTrue(result["ok"])
        self.assertTrue(result["umbrella_recommended"])
        self.assertTrue(result["jacket_recommended"])
        self.assertEqual(result["evidence"]["umbrella_threshold_percent"], 40)
        self.assertEqual(result["evidence"]["high_temperature_c"], 23.0)
        self.assertEqual(result["evidence"]["low_temperature_c"], 14.9)
        self.assertEqual(result["evidence"]["jacket_threshold_f"], 59.0)
        self.assertEqual(result["evidence"]["jacket_max_high_f"], 73.4)
        get_forecast.assert_awaited_once_with("Chicago", 7)

    async def test_recommendation_does_not_cross_inclusive_thresholds(self):
        forecast_result = {
            "ok": True,
            "location": {"name": "Chicago"},
            "forecast": [
                {
                    "date": "2026-12-09",
                    "high_c": 23.0,
                    "high_f": 73.4,
                    "low_c": 14.9,
                    "low_f": 58.8,
                    "precipitation_probability_percent": 40.0,
                    "conditions": "Cloudy",
                }
            ],
        }
        with patch.object(
            weather_broker,
            "get_forecast",
            new=AsyncMock(return_value=forecast_result),
        ):
            result = await weather_broker.get_travel_recommendation(
                "Chicago", "2026-12-09"
            )

        self.assertFalse(result["umbrella_recommended"])
        self.assertTrue(result["jacket_recommended"])

    async def test_recommendation_rejects_jacket_when_high_exceeds_limit(self):
        forecast_result = {
            "ok": True,
            "location": {"name": "Chicago"},
            "forecast": [
                {
                    "date": "2026-12-09",
                    "high_c": 23.1,
                    "high_f": 73.6,
                    "low_c": 14.9,
                    "low_f": 58.8,
                    "precipitation_probability_percent": 20,
                    "conditions": "Clear sky",
                }
            ],
        }
        with patch.object(
            weather_broker,
            "get_forecast",
            new=AsyncMock(return_value=forecast_result),
        ):
            result = await weather_broker.get_travel_recommendation(
                "Chicago", "2026-12-09"
            )

        self.assertFalse(result["umbrella_recommended"])
        self.assertFalse(result["jacket_recommended"])
        self.assertEqual(result["evidence"]["high_temperature_c"], 23.1)

    async def test_recommendation_rejects_low_at_jacket_threshold(self):
        forecast_result = {
            "ok": True,
            "location": {"name": "Chicago"},
            "forecast": [
                {
                    "date": "2026-12-09",
                    "high_c": 20.0,
                    "high_f": 68.0,
                    "low_c": 15.0,
                    "low_f": 59.0,
                    "precipitation_probability_percent": 41,
                    "conditions": "Cloudy",
                }
            ],
        }
        with patch.object(
            weather_broker,
            "get_forecast",
            new=AsyncMock(return_value=forecast_result),
        ):
            result = await weather_broker.get_travel_recommendation(
                "Chicago", "2026-12-09"
            )

        self.assertTrue(result["umbrella_recommended"])
        self.assertFalse(result["jacket_recommended"])

    async def test_recommendation_rejects_invalid_date_before_forecast_lookup(self):
        with patch.object(weather_broker, "get_forecast", new=AsyncMock()) as forecast:
            for value in ("2026-02-30", "2026-2-3"):
                with self.subTest(date=value):
                    result = await weather_broker.get_travel_recommendation(
                        "Chicago", value
                    )
                    self.assertEqual(result["error"]["code"], "invalid_input")
        forecast.assert_not_awaited()

    async def test_recommendation_rejects_date_outside_available_forecast(self):
        forecast_result = {
            "ok": True,
            "location": {"name": "Chicago"},
            "forecast": [
                {
                    "date": f"2026-12-{day:02d}",
                    "high_c": 10.0,
                    "high_f": 50.0,
                    "low_c": 2.0,
                    "low_f": 35.6,
                    "precipitation_probability_percent": 50,
                    "conditions": "Rain",
                }
                for day in range(8, 15)
            ],
        }
        with patch.object(
            weather_broker,
            "get_forecast",
            new=AsyncMock(return_value=forecast_result),
        ):
            result = await weather_broker.get_travel_recommendation(
                "Chicago", "2026-12-15"
            )

        self.assertEqual(result["error"]["code"], "date_out_of_range")
        self.assertIn("2026-12-08 through 2026-12-14", result["error"]["message"])

    async def test_recommendation_propagates_forecast_failures(self):
        ambiguous = {
            "ok": False,
            "error": {
                "code": "ambiguous_location",
                "message": "Specify a region or country.",
                "retryable": False,
                "candidates": [],
            },
        }
        with patch.object(
            weather_broker,
            "get_forecast",
            new=AsyncMock(return_value=ambiguous),
        ):
            result = await weather_broker.get_travel_recommendation(
                "Portland", "2026-12-09"
            )

        self.assertEqual(result, ambiguous)


if __name__ == "__main__":
    unittest.main()
