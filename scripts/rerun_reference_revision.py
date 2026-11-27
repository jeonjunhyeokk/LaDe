"""Reproduce the daily weather comparisons and correct grouped importance.

Existing outputs are read-only. New fits use the original model parameters,
common sample, chronological split and seeds; only group shuffling is corrected.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import platform
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/lade-matplotlib')

import numpy as np
import pandas as pd
import sklearn
import xgboost
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from threadpoolctl import threadpool_limits

import train_weather_binary_hypothesis as original
from run_weather_threshold_sensitivity import DEFAULT_GRID, BASELINE_THRESHOLDS

ROOT = Path('archive/reference_revision_20260909')
SEEDS = [42, 7, 2024]


def metrics(y, pred):
    return {
        'mae': float(mean_absolute_error(y, pred)),
        'rmse': float(np.sqrt(mean_squared_error(y, pred))),
        'wape': float(100 * np.abs(y - pred).sum() / np.abs(y).sum()),
        'r2': float(r2_score(y, pred)),
        'bias': float(np.mean(pred - y)),
    }


def prepare(target):
    args = argparse.Namespace(
        demand_input=Path(f'archive/demand_{target}_1d_no_aoi.csv'),
        weather_input=Path('archive/city_weather_hourly_features.csv'),
        freq_minutes=1440, lag_minutes='1440,10080', rolling_minutes='none',
        calendar_level='official',
    )
    prepared = original.prepare_data(args)
    df = prepared.feature_df
    cols = (prepared.history_cols + prepared.calendar_cols + prepared.categorical_cols
            + original.RAW_WEATHER + original.BINARY_WEATHER)
    train, valid, test = original.split_by_time(df, 0.7, 0.15)
    xs = original.encode_split(train, valid, test, cols, prepared.categorical_cols)
    groups = {
        group: [c for c in xs[0].columns if original.feature_group(
            original.canonical_feature(c, cols), prepared) == group]
        for group in ['history', 'categorical_id', 'calendar',
                      'raw_numeric_weather', 'binary_weather']
    }
    weather = pd.read_csv(args.weather_input, parse_dates=['datetime'])
    weather['date'] = weather.datetime.dt.floor('D')
    hourly = weather.set_index(['city', 'date'])
    cache = {
        'xs': xs, 'ys': [part.order_count.to_numpy() for part in [train, valid, test]],
        'keys': [pd.MultiIndex.from_arrays([part.city, part.datetime])
                 for part in [train, valid, test]],
        'hourly': hourly, 'groups': groups,
    }
    pd.to_pickle(cache, ROOT / f'{target}_cache.pkl')
    info = {'target': target, 'rows': len(df), 'splits': {}}
    for name, part in zip(['train', 'validation', 'test'], [train, valid, test]):
        info['splits'][name] = dict(rows=len(part), start=str(part.datetime.min()),
                                   end=str(part.datetime.max()),
                                   timestamps=part.datetime.nunique())
    (ROOT / f'{target}_dataset.json').write_text(json.dumps(info, indent=2))


@lru_cache(maxsize=2)
def cache_for(target):
    return pd.read_pickle(ROOT / f'{target}_cache.pkl')


def fit_job(job):
    target, model_name, seed, rep, values = job
    signature = '_'.join(map(str, values)) if values else 'base'
    key = f'{target}_{model_name}_{seed}_{rep}_{signature}'
    path = ROOT / 'fits' / f'{key}.json'
    if path.exists():
        return json.loads(path.read_text())
    cache = cache_for(target)
    x_train, x_valid, x_test = [x.copy() for x in cache['xs']]
    if values:
        heavy, hot, humid, windy, cloudy = values
        hourly = cache['hourly']
        indicators = pd.DataFrame({
            'is_rainy': (hourly.precip > 0).astype(float),
            'is_heavy_rain': (hourly.precip >= heavy).astype(float),
            'is_hot': (hourly.temp > hot).astype(float),
            'is_humid': (hourly.humidity >= humid).astype(float),
            'is_windy': (hourly.wind >= windy).astype(float),
            'is_cloudy': (hourly.cloudcover >= cloudy).astype(float),
        }).groupby(level=[0, 1]).mean()
        for x, keys in zip([x_train, x_valid, x_test], cache['keys']):
            x[original.BINARY_WEATHER] = indicators.reindex(keys).to_numpy()
    drop = []
    if rep in ['none', 'binary']:
        drop += original.RAW_WEATHER
    if rep in ['none', 'raw_numeric']:
        drop += original.BINARY_WEATHER
    x_train, x_valid, x_test = [x.drop(columns=drop) for x in [x_train, x_valid, x_test]]
    model = original.make_model(model_name)
    model.set_params(random_state=seed)
    if model_name == 'xgboost':
        model.set_params(n_jobs=1)
    with threadpool_limits(limits=1):
        if model_name == 'xgboost':
            model.fit(x_train, cache['ys'][0], eval_set=[(x_valid, cache['ys'][1])],
                      verbose=False)
        else:
            model.fit(x_train, cache['ys'][0])
        pred = model.predict(x_test)
        row = dict(target=target, model=model_name, seed=seed, representation=rep,
                   thresholds=values, **metrics(cache['ys'][2], pred))
        if rep == 'raw_plus_binary':
            groups = []
            rng = np.random.default_rng(seed)
            # A common permutation across columns preserves within-group structure.
            # The same 20 row permutations are also used across groups.
            permutations = [rng.permutation(len(x_test)) for _ in range(20)]
            for group, cols in cache['groups'].items():
                deltas = []
                for indices in permutations:
                    shuffled = x_test.copy()
                    shuffled.loc[:, cols] = x_test.iloc[indices][cols].to_numpy()
                    deltas.append(float(mean_absolute_error(
                        cache['ys'][2], model.predict(shuffled)) - row['mae']))
                groups.append(dict(group=group, importance=float(np.mean(deltas)),
                                   permutation_sd=float(np.std(deltas, ddof=1)),
                                   repeats=20, column_count=len(cols)))
            row['group_importance'] = groups
    path.write_text(json.dumps(row, indent=2))
    return row


def main():
    ROOT.mkdir(exist_ok=True)
    (ROOT / 'fits').mkdir(exist_ok=True)
    env = dict(python=platform.python_version(), platform=platform.platform(),
               numpy=np.__version__, pandas=pd.__version__, sklearn=sklearn.__version__,
               xgboost=xgboost.__version__, seeds=SEEDS, threads_per_worker=1,
               group_permutation='joint row permutation within each group',
               importance_split='test', permutation_repeats=20)
    env['sha256'] = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in [
        Path(__file__), Path('scripts/train_weather_binary_hypothesis.py'),
        Path('scripts/train_xgboost_weather_ablation.py'),
        Path('archive/city_weather_hourly_features.csv'),
        Path('archive/city_weather_hourly_raw.csv'),
        Path('archive/demand_pickup_1d_no_aoi.csv'),
        Path('archive/demand_delivery_1d_no_aoi.csv')]}
    (ROOT / 'ENVIRONMENT.json').write_text(json.dumps(env, indent=2))
    for target in ['pickup', 'delivery']:
        prepare(target)
    jobs = []
    for target, model, seed, rep in itertools.product(
            ['pickup', 'delivery'], ['xgboost', 'hist_gradient_boosting'], SEEDS,
            ['none', 'raw_numeric', 'binary', 'raw_plus_binary']):
        jobs.append((target, model, seed, rep, ()))
    for target, values, seed in itertools.product(
            ['pickup', 'delivery'], itertools.product(*DEFAULT_GRID.values()), SEEDS):
        jobs.append((target, 'xgboost', seed, 'binary', values))
    # HGB's first pickup combination was incomplete; repeat it with all three seeds.
    # Recheck both endpoints and the baseline in each target before reusing other HGB fits.
    probes = [(3., 28., 75., 15., 70.), (8., 32., 85., 25., 90.),
              tuple(BASELINE_THRESHOLDS.values())]
    for target, values, seed in itertools.product(['pickup', 'delivery'], probes, SEEDS):
        jobs.append((target, 'hist_gradient_boosting', seed, 'binary', values))
    print(f'Jobs={len(jobs)}; workers=4; existing matching checkpoints resume', flush=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fit_job, job): job for job in jobs}
        done = 0
        for future in as_completed(futures):
            future.result()
            done += 1
            if done % 25 == 0 or done == len(jobs):
                print(f'Completed {done}/{len(jobs)}', flush=True)
    print('ALL FITS COMPLETE', flush=True)


if __name__ == '__main__':
    main()
