"""Unit tests for zero-dep-svg-dashboard."""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from zsvg_dash import (
    DashboardBuilder,
    KpiCard,
    NavPoint,
    compute_drawdowns,
    evaluate_allocation_drift,
    render_drift_gauge_svg,
    render_nav_drawdown_svg,
    render_stacked_bar_html,
    render_table_html,
)


def test_stdlib_only_imports():
    stdlib = set(sys.stdlib_module_names) | {"__future__", "zsvg_dash"}
    for py_file in (ROOT / "src" / "zsvg_dash").glob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] in stdlib
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    assert node.module.split(".")[0] in stdlib


def test_drawdown_math_and_non_finite_safety():
    dds = compute_drawdowns([1.0, 1.2, 0.9, 1.1])
    assert dds[0] == pytest.approx(0.0)
    assert dds[1] == pytest.approx(0.0)
    assert dds[2] == pytest.approx(-25.0)
    assert dds[3] == pytest.approx(-8.333333, rel=1e-4)


def test_allocation_drift_boundaries():
    within = evaluate_allocation_drift(188_970.0, 111_030.0, target_primary_weight=0.60, tolerance_pct=0.03, is_rebalance_window=True)
    assert within.status == "WITHIN_BAND"
    assert within.direction == "HOLD"

    triggered = evaluate_allocation_drift(189_000.0, 111_000.0, target_primary_weight=0.60, tolerance_pct=0.03, is_rebalance_window=True)
    assert triggered.status == "TRIGGERED"
    assert triggered.direction == "SELL_PRIMARY_TO_SECONDARY"
    assert triggered.suggested_transfer == pytest.approx(9000.0)

    silent = evaluate_allocation_drift(195_000.0, 105_000.0, target_primary_weight=0.60, tolerance_pct=0.03, is_rebalance_window=False)
    assert silent.status == "SILENT_OUT_OF_WINDOW"
    assert silent.direction == "HOLD"


def test_atomic_html_zero_cdn_xss_escape_and_no_nan_svg(tmp_path: Path):
    xss = '<script>alert("xss")</script> & 5 > 3'
    b = DashboardBuilder(f"Test {xss}", subtitle=xss)
    b.add_kpi_strip("KPIs", [KpiCard("Metric", "100%", xss, "OK", "ok")])
    b.add_html_section(
        "Charts",
        render_nav_drawdown_svg([NavPoint("2026-01-01", 1.0, 1.0, marker=xss), NavPoint("2026-01-02", 0.95, 0.98)])
        + render_drift_gauge_svg(3.4)
        + render_stacked_bar_html({"A": 0.6, "B": 0.4})
        + render_table_html(["Col"], [[xss]]),
    )
    out = b.write_atomic(tmp_path / "out.html")
    assert out.exists()
    assert not out.with_suffix(".html.tmp").exists()

    text = out.read_text(encoding="utf-8")
    assert not re.search(r"https?://|//cdn\.", text, flags=re.IGNORECASE)
    assert '<script>alert("xss")</script>' not in text
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in text

    svgs = re.findall(r"<svg\b[^>]*>.*?</svg>", text, flags=re.DOTALL)
    assert len(svgs) == 2
    for svg in svgs:
        assert not re.search(r"\b(?:NaN|Infinity|-Infinity)\b", svg)


def test_empty_inputs_graceful_degradation():
    assert "No valid NAV" in render_nav_drawdown_svg([])
    assert "No active allocation" in render_stacked_bar_html({})
    assert "No records" in render_table_html(["A"], [])
