"""Build an HTML report that compares LLM providers per workload.

Reads the per-provider benchmark exports written by provider_benchmark_sglang.ipynb
(output_performance/benchmark_results_<provider>.json) and writes performance_report.html
in the project root. If several files cover the same workload/provider (e.g. an older
combined export), the most recently generated one is used.

Usage:
    python notebooks/performance_report.py                         # all providers in output_performance
    python notebooks/performance_report.py --providers dgx18 vllm  # only these providers
    python notebooks/performance_report.py --input a.json b.json   # specific export files
    python notebooks/performance_report.py --offline               # embed plotly.js (works without internet)
"""
from __future__ import annotations

import argparse
import html
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / 'output_performance'

PROVIDER_COLORS = {
    'vllm': '#1f77b4',
    'sglang': '#2ca02c',
    'azure_openai': '#ff7f0e',
    'vlam': '#9467bd',
    'dgx18': '#d62728',
    'dgxcluster': '#17becf',
}
FALLBACK_COLORS = ['#636efa', '#ef553b', '#00cc96', '#ab63fa', '#ffa15a', '#19d3f3']

# Chart rows: column, label, unit, error-bar column, decimals.
CHART_METRICS = [
    ('tps_total', 'Total throughput', 'tok/s', 'tps_total_run_std', 0),
    ('tps_req', 'Speed per request', 'tok/s', None, 1),
    ('latency_mean_s', 'Mean latency', 's', 'latency_run_std_s', 2),
    ('e2e_ttft_mean_s', 'Time to first token', 's', None, 3),
]


# ---------------------------------------------------------------- data loading

def load_data(args) -> tuple[pd.DataFrame, list[dict], dict, list[str]]:
    files = [Path(p) for p in args.input] if args.input else sorted(OUTPUT_DIR.glob('benchmark_results_*.json'))
    if not files:
        raise SystemExit(f'No benchmark exports found in {OUTPUT_DIR}. Run the benchmark notebook first.')

    exports = []  # (generated_at, file name, results, payload)
    for path in files:
        payload = json.loads(path.read_text(encoding='utf-8'))
        df = pd.DataFrame(payload.get('results', []))
        if df.empty or 'provider' not in df.columns:
            continue
        if 'workload' not in df.columns:  # exports from before the workload profiles
            df['workload'] = 'normal'
        generated = payload.get('generated_at') or datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec='seconds')
        df['source_file'] = path.name
        df['generated_at'] = generated
        exports.append((generated, path.name, df, payload))

    if not exports:
        raise SystemExit('The selected export(s) contain no results.')
    exports.sort(key=lambda e: e[0])  # oldest -> newest, so newer workload definitions win

    data = pd.concat([e[2] for e in exports], ignore_index=True)
    if args.providers:
        data = data[data['provider'].isin(args.providers)]
    # When several files cover the same workload/provider, keep only the most recent one.
    newest = data.groupby(['workload', 'provider'])['generated_at'].transform('max')
    data = data[data['generated_at'] == newest]
    one_file = data.groupby(['workload', 'provider'])['source_file'].transform('max')  # tie-break on equal timestamps
    data = data[data['source_file'] == one_file]
    if 'status' in data.columns:
        data = data[data['status'] == 'success']
    if data.empty:
        raise SystemExit('No successful results for the selected provider(s).')
    data = data.sort_values(['workload', 'provider', 'concurrency']).reset_index(drop=True)

    used = set(data['source_file'])
    settings, workloads, sources = [], {}, []
    for generated, name, _, payload in exports:
        if name not in used:
            continue
        settings.append(payload.get('settings', {}))
        workloads.update(payload.get('workloads', {}))
        sources.append(f'{name} ({datetime.fromisoformat(generated):%d-%m-%Y %H:%M})')
    return data, settings, workloads, sources


def setting_values(settings: list[dict], key: str) -> str:
    values = dict.fromkeys('provider default' if s.get(key, '–') is None else str(s.get(key, '–')) for s in settings)
    return ', '.join(values) or '–'


def workload_order(data: pd.DataFrame, settings: list[dict]) -> list[str]:
    present = list(dict.fromkeys(data['workload']))
    preferred = list(dict.fromkeys(w for s in settings for w in s.get('workloads_run', []) if w in present))
    return preferred + [w for w in present if w not in preferred]


# ---------------------------------------------------------------- formatting

def fmt(value, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return '–'
    return f'{value:,.{decimals}f}'


def esc(value) -> str:
    return html.escape(str(value))


def provider_color(provider: str, providers: list[str]) -> str:
    return PROVIDER_COLORS.get(provider.lower(), FALLBACK_COLORS[providers.index(provider) % len(FALLBACK_COLORS)])


# ---------------------------------------------------------------- sections

def header_html(data: pd.DataFrame, settings: list[dict], sources: list[str], providers: list[str]) -> str:
    facts = [
        ('Providers', ', '.join(providers)),
        ('Concurrency levels', ', '.join(str(int(c)) for c in sorted(data['concurrency'].unique()))),
        ('Runs per level', setting_values(settings, 'benchmark_runs')),
        ('Temperature', setting_values(settings, 'temperature')),
        ('Sources', ', '.join(sources)),
    ]
    items = ''.join(f'<div><span>{esc(k)}</span>{esc(v)}</div>' for k, v in facts)
    generated = datetime.now().strftime('%d-%m-%Y %H:%M')
    return (f'<header><h1>LLM Provider Performance</h1>'
            f'<p class="hint">Generated {generated}</p><div class="facts">{items}</div></header>')


def workloads_html(data: pd.DataFrame, workloads: dict, order: list[str], providers: list[str]) -> str:
    head = ''.join(f'<th>{esc(p)}</th>' for p in providers)
    rows, prompts = [], []
    for w in order:
        info = workloads.get(w, {})
        subset = data[data['workload'] == w]
        input_est = info.get('input_tokens_est', subset['input_tokens_est'].iloc[0] if 'input_tokens_est' in subset else None)
        limits = subset['output_limit'].dropna().unique().tolist() if 'output_limit' in subset else []
        limit = ', '.join(limits) if limits else (f"max_tokens={info['max_tokens']}" if 'max_tokens' in info else '–')
        measured = ''
        if 'output_tokens_per_request' in subset:
            means = subset.groupby('provider')['output_tokens_per_request'].mean()
            measured = ''.join(f'<td>{fmt(means.get(p), 0)}</td>' for p in providers)
        else:
            measured = ''.join('<td>–</td>' for _ in providers)
        rows.append(f'<tr><th>{esc(w)}</th><td class="left">{esc(info.get("description", ""))}</td>'
                    f'<td>{fmt(input_est, 0)}</td><td class="left">{esc(limit)}</td>{measured}</tr>')
        if info.get('prompt'):
            prompts.append(f'<h3>{esc(w)}</h3><pre>{esc(info["prompt"].strip())}</pre>')

    prompts_html = f'<details><summary>Show prompts</summary>{"".join(prompts)}</details>' if prompts else ''
    return f'''<section>
  <h2>Workload profiles</h2>
  <div class="scroll"><table>
    <thead>
      <tr><th rowspan="2">Workload</th><th rowspan="2" class="left">Description</th><th rowspan="2">Input tokens<sup>*</sup></th>
          <th rowspan="2" class="left">Output limit</th><th colspan="{len(providers)}" class="group">Measured output tokens / request<sup>*</sup></th></tr>
      <tr>{head}</tr>
    </thead>
    <tbody>{"".join(rows)}</tbody>
  </table></div>
  <p class="note">* Estimated with the cl100k tokenizer; the model's own tokenizer may count slightly differently.
  Compare latency between providers only when their measured output length is similar.</p>
  {prompts_html}
</section>'''


def charts_html(data: pd.DataFrame, order: list[str], providers: list[str], include_plotlyjs) -> str:
    levels = sorted(data['concurrency'].unique())
    fig = make_subplots(
        rows=len(CHART_METRICS), cols=len(order), column_titles=[f'<b>{w}</b>' for w in order],
        horizontal_spacing=0.06, vertical_spacing=0.07,
    )
    for col, w in enumerate(order, start=1):
        for provider in providers:
            group = data[(data['workload'] == w) & (data['provider'] == provider)]
            if group.empty:
                continue
            color = provider_color(provider, providers)
            for row, (metric, label, unit, err_col, decimals) in enumerate(CHART_METRICS, start=1):
                err = None
                if err_col and err_col in group:
                    err = dict(type='data', array=group[err_col].fillna(0), visible=True, thickness=1, width=3)
                fig.add_trace(go.Scatter(
                    x=group['concurrency'], y=group[metric], error_y=err, mode='lines+markers',
                    name=provider, legendgroup=provider, showlegend=(row == 1 and col == 1),
                    line=dict(color=color, width=2), marker=dict(color=color, size=6),
                    hovertemplate=f'{provider}: %{{y:,.{decimals}f}} {unit}<extra></extra>',
                ), row=row, col=col)

    for row, (_, label, unit, _, _) in enumerate(CHART_METRICS, start=1):
        fig.update_yaxes(title_text=f'{label} ({unit})', row=row, col=1)
    fig.update_xaxes(type='log', tickvals=levels, ticktext=[str(int(c)) for c in levels], gridcolor='#e5e7eb')
    for col in range(1, len(order) + 1):
        fig.update_xaxes(title_text='Concurrency', row=len(CHART_METRICS), col=col)
    fig.update_yaxes(rangemode='tozero', gridcolor='#e5e7eb')
    fig.update_layout(
        height=230 * len(CHART_METRICS) + 120, template='plotly_white', hovermode='x unified',
        legend=dict(orientation='h', yanchor='bottom', y=1.03, xanchor='center', x=0.5),
        margin=dict(l=70, r=20, t=70, b=50), font=dict(family='Segoe UI, Arial, sans-serif', size=12),
    )
    plot = fig.to_html(full_html=False, include_plotlyjs=include_plotlyjs, config={'displaylogo': False, 'responsive': True})
    return f'''<section>
  <h2>Performance by concurrency</h2>
  <p class="hint">Columns are workloads, rows are metrics. Concurrency = simultaneous requests (log scale).
  Throughput and speed: higher is better. Latency and time to first token: lower is better. Error bars show the spread between runs.</p>
  <div class="panel">{plot}</div>
</section>'''


def summary_table_html(data: pd.DataFrame, order: list[str], providers: list[str]) -> str:
    rows = []
    for w in order:
        subset = data[data['workload'] == w]
        first = True
        for provider in providers:
            group = subset[subset['provider'] == provider].dropna(subset=['tps_total'])
            if group.empty:
                continue
            base = group.loc[group['concurrency'].idxmin()]
            peak = group.loc[group['tps_total'].idxmax()]
            workload_cell = f'<th rowspan="{subset["provider"].nunique()}">{esc(w)}</th>' if first else ''
            first = False
            dot = f'<span class="dot" style="background:{provider_color(provider, providers)}"></span>'
            rows.append(
                f'<tr class="{"group-start" if workload_cell else ""}">{workload_cell}<td class="left">{dot}{esc(provider)}</td>'
                f'<td>{fmt(base["tps_req"], 1)}</td><td>{fmt(base["latency_mean_s"], 2)}</td><td>{fmt(base["e2e_ttft_mean_s"], 3)}</td>'
                f'<td>{fmt(peak["tps_total"], 0)}</td><td>{int(peak["concurrency"])}</td><td>{fmt(peak["latency_mean_s"], 2)}</td></tr>'
            )
    base_c = int(data['concurrency'].min())
    return f'''<section>
  <h2>Key numbers</h2>
  <div class="scroll"><table>
    <thead>
      <tr><th rowspan="2">Workload</th><th rowspan="2" class="left">Provider</th>
          <th colspan="3" class="group">Single user (concurrency {base_c})</th><th colspan="3" class="group">At peak throughput</th></tr>
      <tr><th>Speed (tok/s)</th><th>Latency (s)</th><th>First token (s)</th>
          <th>Throughput (tok/s)</th><th>Concurrency</th><th>Latency (s)</th></tr>
    </thead>
    <tbody>{"".join(rows)}</tbody>
  </table></div>
</section>'''


def raw_table_html(data: pd.DataFrame) -> str:
    columns = ['workload', 'provider', 'concurrency', 'requests', 'tps_total', 'tps_req', 'latency_mean_s',
               'latency_p95_s', 'e2e_ttft_mean_s', 'queue_wait_mean_s', 'output_tokens_per_request']
    columns = [c for c in columns if c in data.columns]
    head = ''.join(f'<th>{esc(c)}</th>' for c in columns)
    integer_cols = {'concurrency', 'requests', 'output_tokens_per_request'}
    body = ''.join(
        '<tr>' + ''.join(
            f'<td>{fmt(r[c], 0 if c in integer_cols else 3)}</td>' if isinstance(r[c], (int, float)) else f'<td class="left">{esc(r[c])}</td>'
            for c in columns
        ) + '</tr>'
        for _, r in data[columns].iterrows()
    )
    return (f'<section><details><summary>All measurements ({len(data)} rows)</summary>'
            f'<div class="scroll"><table class="raw"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
            '</details></section>')


CSS = '''
:root { --bg:#f6f7f9; --card:#fff; --text:#1f2937; --muted:#6b7280; --line:#e5e7eb; --accent:#2563eb; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--text); font-family:'Segoe UI', Arial, sans-serif; line-height:1.5; }
main { max-width:1280px; margin:0 auto; padding:28px 16px 48px; }
h1 { margin:0; font-size:26px; }
h2 { font-size:19px; margin:0 0 10px; }
h3 { font-size:15px; margin:14px 0 6px; }
section { margin-top:28px; }
.hint, .note { color:var(--muted); margin:0 0 10px; font-size:14px; }
.note { font-size:13px; margin-top:8px; }
.facts { display:flex; flex-wrap:wrap; gap:8px 24px; margin-top:12px; font-size:14px; }
.facts span { color:var(--muted); margin-right:6px; }
.panel, .scroll { background:var(--card); border:1px solid var(--line); border-radius:10px; }
.panel { padding:6px; }
.scroll { overflow-x:auto; }
table { width:100%; border-collapse:collapse; font-size:14px; }
th, td { padding:7px 12px; text-align:right; border-bottom:1px solid var(--line); white-space:nowrap; }
thead th { color:var(--muted); font-weight:600; background:#fafafa; }
th.group { text-align:center; border-bottom:1px solid var(--line); }
tbody th { text-align:left; vertical-align:top; }
.left { text-align:left; }
td.left { white-space:normal; }
tr.group-start td, tr.group-start th { border-top:2px solid var(--line); }
.dot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:8px; }
details { margin-top:10px; }
summary { cursor:pointer; color:var(--accent); font-weight:600; }
pre { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:12px; white-space:pre-wrap; font-size:13px; max-height:320px; overflow:auto; }
table.raw { font-size:13px; }
footer { margin-top:36px; color:var(--muted); font-size:13px; text-align:center; }
'''


def build_report(data: pd.DataFrame, settings: list[dict], workloads: dict, sources: list[str], offline: bool) -> str:
    providers = list(dict.fromkeys(data.sort_values('provider')['provider']))
    order = workload_order(data, settings)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LLM Provider Performance</title>
<style>{CSS}</style>
</head>
<body>
<main>
  {header_html(data, settings, sources, providers)}
  {workloads_html(data, workloads, order, providers)}
  {charts_html(data, order, providers, True if offline else 'cdn')}
  {summary_table_html(data, order, providers)}
  {raw_table_html(data)}
  <footer>Generated by notebooks/performance_report.py</footer>
</main>
</body>
</html>'''


def main():
    parser = argparse.ArgumentParser(description='Create an HTML report comparing LLM provider benchmark results per workload.')
    parser.add_argument('--input', nargs='+', help='Specific benchmark_results_*.json file(s) (default: all in output_performance).')
    parser.add_argument('--providers', nargs='+', help='Only include these providers (default: all providers found).')
    parser.add_argument('--output', help='Output HTML path (default: performance_report.html in the project root).')
    parser.add_argument('--offline', action='store_true', help='Embed plotly.js so the report works without internet.')
    args = parser.parse_args()

    data, settings, workloads, sources = load_data(args)
    report = build_report(data, settings, workloads, sources, args.offline)

    out = Path(args.output) if args.output else ROOT / 'performance_report.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding='utf-8')
    print(f'Report written to {out}')


if __name__ == '__main__':
    main()
