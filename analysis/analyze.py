#!/usr/bin/env python3
"""Rebuild Stage I tables from raw benchmark records without modifying them."""
from __future__ import annotations
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmark'))
from strata_bench import report  # original harness aggregation rules


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def num(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def capture(text, pattern):
    m = re.search(pattern, text)
    return float(m.group(1)) if m else None


def engine_fields(attempt):
    final = attempt / 'metrics_final.json'
    ready = attempt / 'ready.json'
    e = load(final).get('engine', {}) if final.exists() else {}
    if not e and ready.exists():
        e = load(ready).get('/metrics', {}).get('engine', {})
    log = attempt / 'engine.log'
    text = log.read_text(errors='replace') if log.exists() else ''
    kv = re.search(r'--kv-grow is (off|on)\b', text)
    return {**{f'actual_{key}': e.get(field) for key, field in {
        'expert_slots': 'expert_slots', 'prefill_cap': 'prefill_cap',
        'spec': 'spec', 'mtp_max': 'mtp_max', 'pool_workers': 'pool_workers',
        'kv_resident': 'kv_resident'}.items()},
        'kv_grow_effective': kv.group(1) if kv else None,
        'resident_gib': capture(text, r'complement ready: resident ([\d.]+) GiB'),
        'pinned_gib': capture(text, r'complement ready: resident [\d.]+ GiB, pinned ([\d.]+) GiB')}


def samples(attempt, case):
    path = attempt / 'monitor.jsonl'
    if not path.exists():
        return
    first = None
    for line_no, line in enumerate(path.open(encoding='utf-8'), 1):
        try:
            x = json.loads(line)
            stamp = datetime.fromisoformat(x['at'].replace('Z', '+00:00'))
        except (ValueError, KeyError) as exc:
            print(f'Warning: {path}:{line_no}: {exc}', file=sys.stderr)
            continue
        if first is None:
            first = stamp
        mem = x.get('meminfo') or ''
        total = capture(mem, r'(?m)^SwapTotal:\s+(\d+)')
        free = capture(mem, r'(?m)^SwapFree:\s+(\d+)')
        available = capture(mem, r'(?m)^MemAvailable:\s+(\d+)')
        gpu = {}
        for row in csv.reader((x.get('nvidia_smi') or {}).get('stdout', '').splitlines()):
            if len(row) == 10 and row[0].strip() == '0':
                gpu = {k: num(row[i]) for k, i in {
                    'vram_used_mib': 3, 'vram_free_mib': 4, 'gpu_util_pct': 5,
                    'gpu_temp_c': 6, 'gpu_power_w': 7, 'gpu_clock_mhz': 8,
                    'mem_clock_mhz': 9}.items()}
                break
        yield {'case': case['name'], 'repeat': case['repeat'], 'attempt': attempt.name,
               'phase': x.get('phase'), 'elapsed_s': (stamp-first).total_seconds(),
               'mem_available_gib': available/1048576 if available is not None else None,
               'swap_used_gib': (total-free)/1048576 if total is not None and free is not None else None,
               'pswpout_pages': capture(x.get('vmstat') or '', r'(?m)^pswpout (\d+)'),
               'live_tps': (x.get('metrics') or {}).get('live', {}).get('tok_s'), **gpu}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, required=True, help='Extracted benchmark root with manifest.json and runs/')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    src, out = a.input.resolve(), a.output.resolve()
    if src == out or src in out.parents:
        p.error('Use a separate output directory, outside the raw input tree')
    manifest = load(src / 'manifest.json')
    if not (src / 'runs').is_dir():
        p.error('Missing raw runs directory')
    out.mkdir(parents=True, exist_ok=True)
    # The harness report writes only top-level tables. Symlink raw records read-only by convention.
    with tempfile.TemporaryDirectory(prefix='strata-analysis-') as tmp:
        work = Path(tmp)
        shutil.copy2(src / 'manifest.json', work / 'manifest.json')
        (work / 'runs').symlink_to(src / 'runs', target_is_directory=True)
        report(work)
        for name in ('requests.csv', 'runs.csv', 'conditions.csv', 'attempts.csv', 'report.md'):
            shutil.copy2(work / name, out / name)
    runs = pd.read_csv(out / 'runs.csv')
    req = pd.read_csv(out / 'requests.csv')
    if 'decode_tps' not in runs:
        raise SystemExit('No completed runs; raw outcome tables have been saved.')
    good = runs.loc[(runs.status == 'complete') & runs.decode_tps.notna()].copy()
    if good.empty:
        raise SystemExit('No valid runs; raw outcome tables have been saved.')
    req = req.loc[req.status == 'complete'].merge(good[['case','repeat']], on=['case','repeat'], how='inner')
    base = good.loc[good.case == 'baseline'].set_index('repeat').decode_tps
    good['delta_pct'] = (good.decode_tps / good['repeat'].map(base) - 1)*100
    good.loc[good.group == 'occupied', 'delta_pct'] = float('nan')
    good['gpu_tps_per_w_proxy'] = good.decode_tps / good.mean_gpu_power_w.where(good.mean_gpu_power_w > 0)
    good['swapout_gib_4k'] = good.pswpout_delta_pages * 4096 / 2**30
    g = req.groupby(['case','repeat'])
    extra = g.pcie_share.mean().mul(100).rename('mean_pcie_pct').to_frame()
    extra['mean_reasoning_fraction'] = (req.reasoning_tokens / req.completion_tokens.where(req.completion_tokens > 0)).groupby([req.case,req['repeat']]).mean()
    fields, telemetry = [], []
    valid = set(zip(good.case, good['repeat']))
    for case in manifest['plan']:
        key = case['name'], case['repeat']
        dirs = sorted((src / 'runs' / case['id']).glob('attempt-*'))
        if not dirs:
            continue
        # Match the original harness: latest attempt only, previous attempts remain in attempts.csv.
        d = dirs[-1]
        telemetry.extend(samples(d, case))
        if key in valid:
            fields.append({'case': key[0], 'repeat': key[1], **engine_fields(d)})
    good = good.merge(extra.reset_index(), on=['case','repeat'], how='left')
    if fields:
        good = good.merge(pd.DataFrame(fields), on=['case','repeat'], how='left')
    good.to_csv(out / 'conditions_enriched.csv', index=False)
    pd.DataFrame(telemetry).to_csv(out / 'telemetry_samples.csv', index=False)
    metrics = ['decode_tps', 'mean_gpu_power_w', 'peak_gpu_temp_c', 'acceptance_pct',
               'swapout_gib_4k', 'mean_hit_rate_pct', 'peak_vram_mib', 'mean_pcie_pct']
    normal = good.loc[good.group != 'occupied', metrics]
    normal.corr().to_csv(out / 'correlations.csv')
    print(f'{len(good)} valid runs; {len(req)} requests; {len(telemetry)} Monitor samples')
    print(good[['case','repeat','decode_tps','delta_pct']].sort_values('decode_tps', ascending=False).to_string(index=False))


if __name__ == '__main__':
    main()
