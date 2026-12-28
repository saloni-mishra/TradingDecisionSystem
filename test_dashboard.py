import tempfile
import unittest
from pathlib import Path

import pandas as pd

from backtest import CAPITAL, run_backtest
from dashboard import (
    DATA_PATH,
    TRAINING_CUTOFF,
    build_dashboard,
    calculate_factors,
    generate_report,
    monthly_results,
    performance_result,
    signal_explanation,
)
from decision import generate_decisions
from factors.gap_absorption import calculate_gap_absorption
from factors.momentum import calculate_momentum
from factors.trend import calculate_trend
from factors.volatility import calculate_volatility
from factors.volume import calculate_volume


PROJECT_ROOT = Path(__file__).parent


def sample_data(rows=180):
    dates = pd.bdate_range("2024-01-02", periods=rows)
    close = pd.Series(
        [100 + index * 0.15 + ((index % 13) - 6) * 0.8 for index in range(rows)],
        dtype=float,
    )
    opened = close + pd.Series(
        [((index % 5) - 2) * 0.3 for index in range(rows)],
        dtype=float,
    )
    return pd.DataFrame({
        "Date": dates,
        "Open": opened,
        "High": pd.concat([opened, close], axis=1).max(axis=1) + 1,
        "Low": pd.concat([opened, close], axis=1).min(axis=1) - 1,
        "Close": close,
        "Volume": [1000 + (index % 9) * 100 for index in range(rows)],
    })


class DashboardTests(unittest.TestCase):
    def test_dashboard_training_metrics_match_main_pipeline(self):
        raw_data = pd.read_csv(DATA_PATH)
        page, comparison, data, training, holdout = build_dashboard(raw_data)

        main_data = raw_data.copy()
        for step in (
            calculate_trend,
            calculate_momentum,
            calculate_volume,
            calculate_volatility,
            calculate_gap_absorption,
            generate_decisions,
        ):
            main_data = step(main_data)
        main_data["Date"] = pd.to_datetime(main_data["Date"])
        main_training = main_data.loc[
            main_data["Date"] < TRAINING_CUTOFF
        ].copy()
        for dashboard_period, main_period in (
            (training, main_training),
            (holdout, main_data.loc[main_data["Date"] >= TRAINING_CUTOFF]),
        ):
            main_trades, main_equity = run_backtest(
                main_period,
                return_equity=True,
            )
            expected_drawdown = (
                (main_equity - main_equity.cummax()) / main_equity.cummax()
            ).min() * 100
            actual_period = performance_result(dashboard_period)[3]
            self.assertEqual(actual_period["Trades"], len(main_trades))
            self.assertEqual(actual_period["Return %"], round(
                (main_equity.iloc[-1] / CAPITAL - 1) * 100,
                2,
            ))
            self.assertEqual(
                actual_period["Max drawdown %"],
                round(expected_drawdown, 2),
            )
            self.assertEqual(actual_period["Win rate %"], round(
                (main_trades["Profit"] > 0).mean() * 100,
                2,
            ))

        self.assertEqual(len(training), len(main_training))
        self.assertEqual(comparison.iloc[0]["Version"], "Current system")
        self.assertIn("2025-12-01 onward were seen once previously", page)

    def test_training_comparison_does_not_change_with_holdout_values(self):
        raw_data = pd.read_csv(DATA_PATH)
        _, first_comparison, _, first_training, _ = build_dashboard(raw_data)
        changed = raw_data.copy()
        dates = pd.to_datetime(changed["Date"])
        holdout = dates >= TRAINING_CUTOFF
        changed.loc[holdout, "Close"] *= 10
        changed.loc[holdout, "Open"] *= 10
        changed.loc[holdout, "High"] *= 10
        changed.loc[holdout, "Low"] *= 10
        _, second_comparison, _, second_training, _ = build_dashboard(changed)

        pd.testing.assert_frame_equal(first_comparison, second_comparison)
        pd.testing.assert_frame_equal(first_training, second_training)

    def test_factors_are_prefix_stable_and_decision_executes_next_session(self):
        raw_data = sample_data(160)
        complete = calculate_factors(raw_data)
        prefix = calculate_factors(raw_data.iloc[:110])
        compared_columns = [
            "f_trend",
            "f_momentum",
            "f_volume",
            "f_volatility",
            "f_gap",
            "SMA_50",
            "return_20",
            "avg_volume_20",
            "daily_return",
            "volatility_10",
            "volatility_baseline",
            "previous_close",
            "total_score",
            "signal",
        ]
        pd.testing.assert_frame_equal(
            complete.loc[:109, compared_columns].reset_index(drop=True),
            prefix[compared_columns].reset_index(drop=True),
        )

        execution_data = pd.DataFrame({
            "Date": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"]),
            "Open": [100.0, 101.0, 103.0],
            "High": [101.0, 103.0, 105.0],
            "Low": [99.0, 100.0, 102.0],
            "Close": [100.0, 102.0, 104.0],
            "signal": ["BUY", "EXIT", "EXIT"],
            "f_volatility": [0, 0, 0],
        })
        trades = run_backtest(execution_data)

        self.assertEqual(trades.iloc[0]["Entry Date"], pd.Timestamp("2024-01-03"))
        self.assertEqual(trades.iloc[0]["Exit Date"], pd.Timestamp("2024-01-04"))
        self.assertEqual(trades.iloc[0]["Entry Price"], 101.0)
        self.assertEqual(trades.iloc[0]["Exit Price"], 103.0)

    def test_month_target_uses_intramonth_daily_equity(self):
        dates = pd.to_datetime([
            "2024-01-02",
            "2024-01-03",
            "2024-01-04",
        ])
        part = pd.DataFrame({"Date": dates})
        equity = pd.Series(
            [103_000.0, 101_000.0],
            index=dates[1:],
        )

        months = monthly_results(part, equity)

        self.assertEqual(len(months), 1)
        self.assertTrue(months[0]["target_hit"])
        self.assertAlmostEqual(months[0]["return_pct"], 1.0)

    def test_hover_explanation_uses_previous_session_factors(self):
        raw_data = pd.read_csv(DATA_PATH)
        data = calculate_factors(raw_data)
        training = data.loc[data["Date"] < TRAINING_CUTOFF]
        trades, _, _, _ = performance_result(training)

        explanation = signal_explanation(data, trades.iloc[0]["Entry Date"])

        self.assertIn("Previous signal date:", explanation)
        self.assertIn("Signal: BUY", explanation)
        self.assertIn("Trend:", explanation)
        self.assertIn("Momentum:", explanation)

    def test_report_and_training_comparison_csv_are_written(self):
        with tempfile.TemporaryDirectory(dir=PROJECT_ROOT) as directory:
            report_path = Path(directory) / "report.html"
            comparison_path = Path(directory) / "factor_comparison.csv"
            comparison, data, training, _ = generate_report(
                DATA_PATH,
                report_path,
                comparison_path,
            )

            report = report_path.read_text(encoding="utf-8")
            comparison = pd.read_csv(comparison_path)

        self.assertIn("plotly-graph-div", report)
        self.assertIn("hovertemplate", report)
        self.assertIn("Factor-version comparison", report)
        self.assertEqual(comparison.iloc[0]["Trades"], 22)
        self.assertLess(training["Date"].max(), TRAINING_CUTOFF)
        self.assertGreaterEqual(
            pd.to_datetime(data["Date"]).max(),
            TRAINING_CUTOFF,
        )


if __name__ == "__main__":
    unittest.main()