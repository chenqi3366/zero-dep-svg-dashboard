# zero-dep-svg-dashboard

[![CI](https://github.com/chenqi3366/zero-dep-svg-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/chenqi3366/zero-dep-svg-dashboard/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**[▶ Live Demo](https://chenqi3366.github.io/zero-dep-svg-dashboard/)** — a fully synthetic sample dashboard rendered by this library. One HTML file, inline SVG, zero network requests.

A **zero-dependency, pure Python standard-library** generator for self-contained offline HTML + inline SVG financial and system telemetry dashboards.

Built for environments where you want a reliable, auditable monitoring artifact that opens instantly in any browser with **zero network requests, zero CDN dependencies, and zero third-party Python packages** (`pandas`, `numpy`, `matplotlib`, `jinja2` are not required).

## Key Features

- **100% Python Standard Library**: Verified via AST import scanning in CI (`math`, `html`, `os`, `pathlib`, `datetime`, `dataclasses` only).
- **Zero External CDN**: Inline CSS, inline `<svg>`, and lightweight hover tooltips produce a single portable `.html` file.
- **Dual-Layer Synchronized NAV + Underwater Drawdown SVG**: Plots portfolio NAV (with optional normalized benchmark & event markers) synchronized over an underwater drawdown area chart with a configurable historical max-drawdown reference line.
- **Semicircle Allocation Drift Gauge**: Visualizes two-sleeve weight drift against configurable warning/rebalance bands (`evaluate_allocation_drift`) and computes exact transfer amounts.
- **Safety First**: Atomic output via `.tmp` + `os.replace`, strict `html.escape` XSS sanitization, and `NaN`/`Infinity` coordinate guards.

## Quick Start

```bash
pip install -e .
python examples/demo_generate.py
```

```python
from zsvg_dash import (
    DashboardBuilder,
    KpiCard,
    NavPoint,
    evaluate_allocation_drift,
    render_drift_gauge_svg,
    render_nav_drawdown_svg,
)

points = [
    NavPoint("2026-01-05", 1.0000, 1.0000, marker="Baseline"),
    NavPoint("2026-02-02", 1.0320, 1.0150),
    NavPoint("2026-03-02", 0.9910, 0.9620),
]
drift = evaluate_allocation_drift(189_000, 111_000, target_primary_weight=0.60, tolerance_pct=0.03)

builder = DashboardBuilder("Offline Portfolio Monitor")
builder.add_kpi_strip("Summary", [KpiCard("Latest NAV", "0.9910", "-0.90%", "WATCH", "warn")])
builder.add_html_section("NAV & Drawdown", render_nav_drawdown_svg(points, mdd_ref_pct=-15.0))
builder.add_html_section("60/40 Drift Gauge", render_drift_gauge_svg(drift.drift_pct * 100))
builder.write_atomic("out/dashboard.html")
```

## Running Tests

```bash
pip install -e ".[dev]"
pytest -v
```

## License

MIT
