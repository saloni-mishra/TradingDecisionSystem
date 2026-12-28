import unittest

import pandas as pd

from compare_factors import (
    calculate_ema_crossover,
    calculate_macd,
    calculate_rsi,
    calculate_training_factors,
    filter_training_data,
    max_drawdown_pct,
    performance_stats,
    replace_factor,
    run_comparisons,
)


class CompareFactorsTests(unittest.TestCase):
    def test_training_filter_excludes_cutoff_and_later_rows_before_factors(self):
        dates = pd.to_datetime([
            "2025-11-28",
            "2025-12-01",
            "2026-01-02",
        ])
        data = pd.DataFrame({"Date": dates, "Close": [100, 1000, 10000]})

        filtered = filter_training_data(data)

        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered["Close"].tolist(), [100])

    def test_future_rows_cannot_change_training_factors(self):
        dates = pd.bdate_range("2024-01-01", "2026-01-02")
        close = pd.Series(range(100, 100 + len(dates)), dtype=float)
        data = pd.DataFrame({
            "Date": dates,
            "Open": close,
            "High": close + 1,
            "Low": close - 1,
            "Close": close,
            "Volume": 1000,
        })
        changed_future = data.copy()
        changed_future.loc[changed_future["Date"] >= "2025-12-01", "Close"] *= 100

        first = calculate_training_factors(data)
        second = calculate_training_factors(changed_future)

        pd.testing.assert_frame_equal(first, second)
        self.assertLess(first["Date"].max(), pd.Timestamp("2025-12-01"))

    def test_indicator_warmup_and_direction(self):
        rising = pd.Series(range(1, 81), dtype=float)
        rsi = calculate_rsi(rising)
        macd, signal = calculate_macd(rising)
        ema_difference = calculate_ema_crossover(rising)

        self.assertTrue(rsi.iloc[:14].isna().all())
        self.assertEqual(rsi.iloc[-1], 100)
        self.assertGreater(macd.iloc[-1], signal.iloc[-1])
        self.assertGreater(ema_difference.iloc[-1], 0)
        self.assertTrue(ema_difference.iloc[:49].isna().all())

    def test_replacement_changes_only_its_assigned_existing_factor(self):
        dates = pd.bdate_range("2024-01-01", periods=180)
        close = pd.Series(
            [100 + index * 0.2 + ((index % 12) - 6) for index in range(len(dates))],
            dtype=float,
        )
        data = pd.DataFrame({
            "Date": dates,
            "Open": close,
            "High": close + 1,
            "Low": close - 1,
            "Close": close,
            "Volume": [1000 + (index % 7) * 100 for index in range(len(dates))],
        })
        baseline = calculate_training_factors(data)

        for variant, changed_column in (
            ("RSI-14", "f_momentum"),
            ("MACD", "f_momentum"),
            ("EMA 20/50", "f_trend"),
        ):
            modified = replace_factor(baseline, variant)
            for factor_column in (
                "f_trend",
                "f_momentum",
                "f_volume",
                "f_volatility",
                "f_gap",
            ):
                if factor_column != changed_column:
                    pd.testing.assert_series_equal(
                        baseline[factor_column], modified[factor_column]
                    )

    def test_drawdown_includes_initial_capital_peak(self):
        equity = pd.Series([95000.0, 98000.0])

        self.assertAlmostEqual(max_drawdown_pct(equity), -5.0)

    def test_empty_trade_period_returns_zero_metrics(self):
        data = pd.DataFrame({
            "Date": pd.to_datetime(["2025-01-02"]),
            "signal": ["NOT_READY"],
            "f_volatility": [0],
        })

        stats = performance_stats(data)

        self.assertEqual(stats["trades"], 0)
        self.assertEqual(stats["return_pct"], 0)
        self.assertEqual(stats["max_drawdown_pct"], 0)
        self.assertEqual(stats["win_rate_pct"], 0)

    def test_comparisons_include_each_training_year(self):
        dates = pd.bdate_range("2024-01-01", "2025-11-28")
        close = pd.Series(
            [100 + index * 0.03 + ((index % 10) - 5) * 0.4
             for index in range(len(dates))],
            dtype=float,
        )
        data = pd.DataFrame({
            "Date": dates,
            "Open": close,
            "High": close + 1,
            "Low": close - 1,
            "Close": close,
            "Volume": [1000 + index % 20 * 25 for index in range(len(dates))],
        })
        prepared = calculate_training_factors(data)

        results = run_comparisons(prepared)

        self.assertEqual(set(results), {"Baseline", "RSI-14", "MACD", "EMA 20/50"})
        for result in results.values():
            self.assertEqual(set(result["years"]), {2024, 2025})
            self.assertIn("trades", result["overall"])
            self.assertIn("max_drawdown_pct", result["overall"])


if __name__ == "__main__":
    unittest.main()