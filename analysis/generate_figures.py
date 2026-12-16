#!/usr/bin/env python3
"""Regenerate six Stage I figure types from the analysis CSVs (headless)."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

WORKLOADS = {'request_01':'Mathematics','request_02':'Software engineering',
             'request_03':'AI research','request_04':'Creative writing','request_05':'Systems engineering'}
SWEEPS = [('context','max-context','Configured context (tokens)'),
          ('workers','pool-workers','CPU workers'),('reserve','vram-reserve-mib','VRAM reserve (MiB)'),
          ('window','spec','Requested speculative window'),('confidence','draft-conf','Draft confidence'),
          ('swapping','adapt-async','Adaptive swapping')]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); a.output.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(a.input/'conditions_enriched.csv')
    d = d.loc[(d.status=='complete') & (d.group!='occupied')].copy()
    r = pd.read_csv(a.input/'requests.csv')
    r = r.loc[r.status=='complete'].merge(d[['case','repeat']], on=['case','repeat'])
    t = pd.read_csv(a.input/'telemetry_samples.csv')
    if 'repeat' not in t: t['repeat'] = 1  # historical export
    t = t.merge(d[['case','repeat']], on=['case','repeat'])
    if d.empty or not (d.case=='baseline').any():
        raise SystemExit('At least one valid baseline is required')
    base = d.loc[d.case=='baseline','decode_tps'].mean()
    rank = d.groupby('case').decode_tps.mean().sort_values()
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':120})
    def save(fig, name):
        fig.tight_layout(); fig.savefig(a.output/name, dpi=200, bbox_inches='tight'); plt.close(fig)
    fig, axes = plt.subplots(2,3,figsize=(13,7))
    for ax,(group,key,label) in zip(axes.flat,SWEEPS):
        q = d.loc[d.group.isin(['baseline',group])].copy()
        q[key] = pd.to_numeric(q[key],errors='coerce')
        if group=='swapping': q[key]=q[key].fillna(-1)
        q = q.groupby(key).decode_tps.agg(['mean','std']).sort_index()
        ax.plot(q.index,q['mean'],marker='o'); ax.axhline(base,ls='--',alpha=.5)
        if q['std'].notna().any(): ax.errorbar(q.index,q['mean'],yerr=q['std'].fillna(0),fmt='none',capsize=3)
        ax.set_xticks(q.index); ax.set_xlabel(label); ax.set_ylabel('Decode tok/s')
        if group=='swapping': ax.set_xticklabels(['Auto' if v==-1 else 'Sync' if v==0 else 'Async' for v in q.index])
        if group=='context': ax.set_xticklabels([f'{v/1024:.0f}K' for v in q.index])
        ax.grid(alpha=.2)
    fig.suptitle('Stage I | Requested parameter sweeps'); save(fig,'01_parameter_sweeps.png')
    fig,ax=plt.subplots(figsize=(9,8)); ax.barh(rank.index,rank.values); ax.axvline(base,ls='--',label='Baseline'); ax.legend(); ax.set_xlabel('Aggregate decode tok/s')
    for i,v in enumerate(rank): ax.text(v+.3,i,f'{v:.2f}',va='center',fontsize=8)
    ax.set_xlim(0,rank.max()*1.15); ax.set_title('Configuration ranking (mean of valid runs)'); save(fig,'02_ranking.png')
    heat=r.pivot_table(index='case',columns='request',values='decode_tps',aggfunc='mean').reindex(rank.index[::-1]); heat=heat.rename(columns=WORKLOADS)
    fig,ax=plt.subplots(figsize=(10,9)); im=ax.imshow(heat.values,aspect='auto',cmap='viridis'); ax.set_xticks(range(len(heat.columns)),heat.columns,rotation=25,ha='right'); ax.set_yticks(range(len(heat)),heat.index)
    for i in range(len(heat)):
        for j in range(len(heat.columns)):
            v=heat.iloc[i,j]
            if pd.notna(v): ax.text(j,i,f'{v:.1f}',ha='center',va='center',color='white' if v<(im.norm.vmin+im.norm.vmax)/2 else 'black',fontsize=8)
    fig.colorbar(im,ax=ax,label='Decode tok/s'); ax.set_title('Per-workload decode throughput'); save(fig,'03_workload_heatmap.png')
    metrics={'mean_gpu_power_w':'GPU power (W)','peak_gpu_temp_c':'Peak GPU temp (°C)','mean_pcie_pct':'PCIe expert share (%)','mean_hit_rate_pct':'Expert hit rate (%)','acceptance_pct':'Draft acceptance (%)','swapout_gib_4k':'Swap-out traffic (GiB)'}
    fig,axes=plt.subplots(2,3,figsize=(13,7))
    for ax,(key,label) in zip(axes.flat,metrics.items()):
        q=d[[key,'decode_tps']].dropna(); ax.scatter(q[key],q.decode_tps); corr=q.corr().iloc[0,1]
        ax.set_title(f'Pearson r = {corr:.3f} (n={len(q)})'); ax.set_xlabel(label); ax.set_ylabel('Decode tok/s'); ax.grid(alpha=.2)
    fig.suptitle('Exploratory resource correlations, not causal estimates'); save(fig,'04_resource_correlations.png')
    # Sampled values only; no interpolation or energy integration. Select representative traces for readability.
    cases=list(dict.fromkeys(['baseline',rank.index[-1],rank.index[0],'context_131072','swapping_1']))
    series=[('vram_used_mib','VRAM (MiB)'),('mem_available_gib','Available RAM (GiB)'),('gpu_temp_c','GPU temperature (°C)'),('gpu_power_w','GPU power (W)'),('live_tps','Live decode tok/s'),('swap_used_gib','Swap in use (GiB)')]
    fig,axes=plt.subplots(3,2,figsize=(13,9))
    for ax,(key,label) in zip(axes.flat,series):
        for case in cases:
            q=t.loc[t.case==case]
            if q.empty: continue
            q=q.loc[q['repeat']==q['repeat'].min()].dropna(subset=[key]); ax.plot(q.elapsed_s/60,q[key],label=case,lw=.9,alpha=.8)
        ax.set_xlabel('Minutes from first sample'); ax.set_ylabel(label); ax.grid(alpha=.2)
    axes.flat[0].legend(fontsize=7); fig.suptitle('Sampled telemetry | selected runs, first valid repeat'); save(fig,'05_telemetry.png')
    fig,axes=plt.subplots(1,2,figsize=(12,7)); q=d.groupby('case').actual_expert_slots.mean().reindex(rank.index)
    axes[0].barh(q.index,q.values); axes[0].set_xlabel('Effective GPU expert slots'); axes[1].scatter(d.actual_expert_slots,d.decode_tps); axes[1].set_xlabel('Effective GPU expert slots'); axes[1].set_ylabel('Decode tok/s'); axes[1].grid(alpha=.2)
    fig.suptitle('Effective expert-cache allocation'); save(fig,'06_expert_slots.png')
    print(f'Six figures saved to {a.output}')

if __name__=='__main__': main()
