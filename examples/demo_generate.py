"""Generate a self-contained sample offline dashboard using synthetic portfolio data."""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from zsvg_dash import (
    DashboardBuilder,
    KpiCard,
    NavPoint,
    evaluate_allocation_drift,
    render_drift_gauge_svg,
    render_nav_drawdown_svg,
    render_stacked_bar_html,
    render_table_html,
)


def main() -> None:
    points = [
        NavPoint("2026-01-05", 1.0000, 1.0000, marker="Baseline"),
        NavPoint("2026-02-02", 1.0320, 1.0150),
        NavPoint("2026-03-02", 0.9910, 0.9620),
        NavPoint("2026-04-06", 1.0480, 0.9980),
        NavPoint("2026-05-04", 1.0890, 1.0210),
        NavPoint("2026-06-01", 1.0740, 1.0090),
        NavPoint("2026-07-06", 1.1260, 1.0450),
    ]
    drift = evaluate_allocation_drift(
        primary_equity=189_000.0,
        secondary_equity=111_000.0,
        target_primary_weight=0.60,
        tolerance_pct=0.03,
        is_rebalance_window=True,
    )

    builder = DashboardBuilder(
        "Portfolio Telemetry Demo",
        subtitle="100% synthetic sample data · Pure stdlib offline HTML + inline SVG",
    )
    builder.add_kpi_strip(
        "Overview",
        [
            KpiCard("Latest NAV", "1.1260", "+12.60% cumulative", "ACTIVE", "ok"),
            KpiCard("Max Drawdown", "-3.97%", "Ref line -15.0%", "IN BAND", "ok"),
            KpiCard("Sleeve Drift", f"{drift.drift_pct * 100:+.2f}%", f"Suggested transfer: {drift.suggested_transfer:,.2f}", drift.status, "danger"),
            KpiCard("External Dependencies", "0", "Pure Python stdlib · Zero CDN", "VERIFIED", "info"),
        ],
    )
    builder.add_html_section(
        "NAV & Synchronized Underwater Drawdown",
        render_nav_drawdown_svg(points, mdd_ref_pct=-15.0),
        subtitle="Hover points for values",
    )
    builder.add_html_section(
        "60/40 Allocation Drift Gauge & Weights",
        render_drift_gauge_svg(drift.drift_pct * 100.0)
        + "<div style='margin-top:14px'>"
        + render_stacked_bar_html({"EQUITY_CORE": 0.42, "BOND_10Y": 0.35, "GOLD": 0.13, "COMMODITY": 0.10})
        + "</div>",
        subtitle="Tolerance band ±3%",
    )
    builder.add_html_section(
        "Sample Execution Log",
        render_table_html(
            ["Date", "Ticker", "Side", "Qty", "Price"],
            [
                ["2026-07-06", "EQUITY_CORE", "BUY", "1,200", "2.415"],
                ["2026-07-06", "BOND_10Y", "SELL", "300", "105.120"],
            ],
            numeric_cols={3, 4},
        ),
    )

    out = builder.write_atomic(ROOT / "examples" / "demo_dashboard.html")
    print(f"[OK] Demo dashboard written -> {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
