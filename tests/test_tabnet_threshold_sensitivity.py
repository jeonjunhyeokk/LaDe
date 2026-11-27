import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_tabnet_threshold_sensitivity as runner


def result(target, run_id, seed, mae):
    return {
        'target': target, 'model': 'tabnet', 'run_id': run_id, 'seed': seed,
        'weather_representation': 'binary' if run_id else 'raw_numeric',
        'thresholds': runner.GRID[run_id] if run_id else None,
        'mae': mae, 'wape': mae / 2, 'train_rows': 10, 'valid_rows': 3, 'test_rows': 3,
    }


class ThresholdTests(unittest.TestCase):
    def test_original_grid_and_default(self):
        self.assertEqual(len(runner.GRID), 243)
        self.assertEqual(len({tuple(x.items()) for x in runner.GRID.values()}), 243)
        self.assertEqual(runner.BASELINE_ID, 122)

    def test_pair_then_average_and_exclude_incomplete(self):
        pairs = pd.DataFrame([
            {'target': 'pickup', 'run_id': run, 'seed': seed, 'binary_mae': raw + delta,
             'raw_mae': raw, 'delta_mae': delta, 'delta_wape': delta / 2}
            for run, seed, raw, delta in [(1, 42, 10, -5), (1, 7, 20, 1), (1, 2024, 30, 1), (2, 42, 10, -99)]
        ])
        combined = runner.aggregate_pairs(pairs, runner.SEEDS)
        self.assertEqual(combined.run_id.tolist(), [1])
        self.assertEqual(combined.delta_mae_mean.iloc[0], -1)
        self.assertAlmostEqual(combined.delta_mae_sd.iloc[0], 3.464101615)
        self.assertEqual(runner.table_rows(combined).negative_rate.iloc[0], 1)
        with self.assertRaises(ValueError):
            runner.aggregate_pairs(pd.concat([pairs, pairs.iloc[[0]]]), runner.SEEDS)

    def test_config_and_checkpoint_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            config_path = directory / 'RUN_CONFIG.json'
            runner.guard_config(config_path, {'epochs': 150})
            runner.guard_config(config_path, {'epochs': 150})
            with self.assertRaises(ValueError):
                runner.guard_config(config_path, {'epochs': 2})
            checkpoint = runner.result_path(directory, 1, 42)
            runner.write_json(checkpoint, result('pickup', 1, 42, 10))
            self.assertEqual(runner.read_result(directory, 'pickup', 1, 42)['mae'], 10)
            with self.assertRaises(ValueError):
                runner.read_result(directory, 'delivery', 1, 42)
            checkpoint.write_text('{broken')
            with self.assertRaises(json.JSONDecodeError):
                runner.read_result(directory, 'pickup', 1, 42)

    def test_completed_fit_is_never_retrained(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for seed in runner.SEEDS:
                runner.write_json(runner.result_path(directory, 0, seed), result('pickup', 0, seed, 10))
            with patch.object(runner, 'fit_predict') as fit:
                runner.train_representation(None, None, directory, 'pickup', 0, runner.SEEDS)
                fit.assert_not_called()

    def test_partial_grid_cannot_publish_table5(self):
        config = {'mode': 'paper', 'seeds': runner.SEEDS, 'run_ids': list(runner.GRID)}
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            output = Path(tmp)
            for target in runner.TARGETS:
                directory = output / f'{target}_1440m'
                for seed in runner.SEEDS:
                    runner.write_json(runner.result_path(directory, 0, seed), result(target, 0, seed, 10))
                for run_id in runner.GRID:
                    for seed in runner.SEEDS:
                        if (target, run_id, seed) == ('delivery', 243, 2024):
                            continue
                        delta = -1 if run_id == 1 else 1
                        runner.write_json(runner.result_path(directory, run_id, seed), result(target, run_id, seed, 10 + delta))
            runner.summarize(output, config)
            final = output / 'summary/table5_all_models.csv'
            self.assertFalse(final.exists())
            status = json.loads((output / 'summary/STATUS.json').read_text())
            self.assertEqual(status['targets']['delivery']['complete_combinations'], 242)
            runner.write_json(runner.result_path(output / 'delivery_1440m', 243, 2024), result('delivery', 243, 2024, 11))
            runner.summarize(output, config)
            table = pd.read_csv(final)
            self.assertEqual(table.model.tolist(), ['hist_gradient_boosting', 'xgboost', 'tabnet'] * 2)
            self.assertEqual(table[table.model == 'tabnet'].runs.tolist(), [243, 243])
            self.assertAlmostEqual(table[table.model == 'tabnet'].negative_rate.iloc[0], 1 / 243)
            trees = pd.read_csv(runner.ROOT / 'archive/reference_revision_20260909/threshold_summary.csv')
            pd.testing.assert_frame_equal(
                table[table.model != 'tabnet'].sort_values(['target', 'model']).reset_index(drop=True),
                trees.sort_values(['target', 'model']).reset_index(drop=True),
            )

    def test_raw_sample_is_threshold_invariant(self):
        # Real input check, no training: use both extreme combinations and the default.
        with tempfile.TemporaryDirectory() as tmp:
            for target in runner.TARGETS:
                args = argparse.Namespace(
                    demand_input=runner.ROOT / f'archive/demand_{target}_1d_no_aoi.csv',
                    weather_input=Path(tmp) / 'weather.csv', freq_minutes=1440,
                    lag_minutes='1440,10080', rolling_minutes='none', calendar_level='official',
                )
                frames = []
                for run_id in [1, runner.BASELINE_ID, 243]:
                    runner.build_weather_variant(runner.ROOT / 'archive/city_weather_hourly_raw.csv', args.weather_input, runner.GRID[run_id])
                    prepared = runner.prepare_data(args)
                    frames.append(prepared.feature_df.drop(columns=prepared.binary_weather_cols))
                pd.testing.assert_frame_equal(frames[0], frames[1], check_exact=True)
                pd.testing.assert_frame_equal(frames[1], frames[2], check_exact=True)
                old = pd.read_csv(runner.ROOT / f'archive/tabnet_main_comparison_seedfix/{target}_1440m/metrics_by_run.csv').iloc[0]
                parts = runner.split_by_time(frames[1], 0.7, 0.15)
                self.assertEqual([len(part) for part in parts], [old.train_rows, old.valid_rows, old.test_rows])


if __name__ == '__main__':
    unittest.main()
