"""Zero-dependency pure Python stdlib offline SVG dashboard generator."""
from __future__ import annotations

from .charts import (
    AllocationDriftResult,
    NavPoint,
    compute_drawdowns,
    evaluate_allocation_drift,
    render_drift_gauge_svg,
    render_nav_drawdown_svg,
    render_stacked_bar_html,
)
from .dashboard import DashboardBuilder, KpiCard, render_table_html

__all__ = [
    "AllocationDriftResult",
    "DashboardBuilder",
    "KpiCard",
    "NavPoint",
    "compute_drawdowns",
    "evaluate_allocation_drift",
    "render_drift_gauge_svg",
    "render_nav_drawdown_svg",
    "render_stacked_bar_html",
    "render_table_html",
]
__version__ = "0.1.0"
