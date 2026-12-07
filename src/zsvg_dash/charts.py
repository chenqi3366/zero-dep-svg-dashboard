"""Pure Python stdlib SVG financial & telemetry chart primitives."""
from __future__ import annotations

from dataclasses import dataclass
import html
import math
from typing import Mapping, Sequence

PALETTE = (
    "#38bdf8", "#10b981", "#f59e0b", "#a78bfa",
    "#f472b6", "#2dd4bf", "#fb7185", "#94a3b8",
)


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def finite_or(value: float, default: float = 0.0) -> float:
    return float(value) if (value is not None and math.isfinite(float(value))) else default


@dataclass(frozen=True)
class NavPoint:
    date: str
    nav: float
    benchmark: float | None = None
    marker: str | None = None


@dataclass(frozen=True)
class AllocationDriftResult:
    actual_primary_weight: float
    target_primary_weight: float
    drift_pct: float  # decimal, e.g. +0.032 for +3.2%
    tolerance_pct: float
    is_rebalance_window: bool
    status: str  # "TRIGGERED" | "SILENT_OUT_OF_WINDOW" | "WITHIN_BAND"
    suggested_transfer: float
    direction: str  # "SELL_PRIMARY_TO_SECONDARY" | "SELL_SECONDARY_TO_PRIMARY" | "HOLD"


def compute_drawdowns(navs: Sequence[float]) -> list[float]:
    """Compute running underwater drawdown percentages (e.g. -8.5 for -8.5%)."""
    if not navs:
        return []
    peak = finite_or(navs[0], 1.0)
    out: list[float] = []
    for raw in navs:
        v = finite_or(raw, peak)
        if v > peak:
            peak = v
        out.append(((v / peak - 1.0) * 100.0) if peak > 0 else 0.0)
    return out


def render_nav_drawdown_svg(
    points: Sequence[NavPoint],
    *,
    width: int = 760,
    nav_height: int = 200,
    dd_height: int = 78,
    mdd_ref_pct: float = -15.0,
    series_label: str = "Portfolio NAV",
    benchmark_label: str = "Benchmark",
) -> str:
    """Render a synchronized dual-layer inline SVG (NAV line + underwater drawdown area)."""
    clean = [p for p in points if math.isfinite(p.nav) and p.nav > 0]
    if not clean:
        return "<div class='zsvg-empty'>No valid NAV observations available.</div>"

    gap = 14
    total_h = nav_height + gap + dd_height + 24
    pad_l, pad_r, pad_t = 60, 26, 22
    pw = width - pad_l - pad_r
    n = len(clean)

    dates = [p.date for p in clean]
    navs = [p.nav for p in clean]
    dds = compute_drawdowns(navs)

    # Normalize benchmark to match starting NAV when present
    b_anchor = next((p.benchmark for p in clean if p.benchmark is not None and math.isfinite(p.benchmark) and p.benchmark > 0), None)
    b_norm: list[float | None] = [
        (p.benchmark / b_anchor * navs[0])
        if (p.benchmark is not None and math.isfinite(p.benchmark) and b_anchor)
        else None
        for p in clean
    ]

    all_vals = list(navs) + [v for v in b_norm if v is not None]
    v_lo, v_hi = min(all_vals), max(all_vals)
    span = max(v_hi - v_lo, 0.01)
    y_lo, y_hi = v_lo - span * 0.2, v_hi + span * 0.2

    def _x(i: int) -> float:
        return pad_l + (pw * 0.5 if n == 1 else pw * (i / (n - 1)))

    def _yn(v: float) -> float:
        return pad_t + (nav_height - pad_t - 12) * (1.0 - (v - y_lo) / (y_hi - y_lo))

    dd_floor = min(min(dds), mdd_ref_pct - 2.0, -5.0)
    dd_top = nav_height + gap
    dd_bot = nav_height + gap + dd_height

    def _yd(v_pct: float) -> float:
        clamped = min(0.0, max(dd_floor, v_pct))
        return dd_top + dd_height * (abs(clamped) / abs(dd_floor))

    grid = []
    for k in range(5):
        yv = y_lo + (y_hi - y_lo) * (k / 4.0)
        yy = _yn(yv)
        grid.append(
            f"<line x1='{pad_l}' y1='{yy:.1f}' x2='{width - pad_r}' y2='{yy:.1f}' stroke='#1e293b' stroke-dasharray='3,3'/>"
            f"<text x='{pad_l - 8}' y='{yy + 4:.1f}' text-anchor='end' fill='#94a3b8' font-size='11'>{yv:.4f}</text>"
        )

    markers_svg = []
    for i, p in enumerate(clean):
        if p.marker:
            mx, my = _x(i), _yn(p.nav)
            anch = "end" if mx > width - 170 else "start"
            lx = mx - 8 if anch == "end" else mx + 8
            markers_svg.append(
                f"<line x1='{mx:.1f}' y1='{pad_t}' x2='{mx:.1f}' y2='{dd_bot}' stroke='#f59e0b' stroke-width='1.5' stroke-dasharray='5,4'/>"
                f"<circle cx='{mx:.1f}' cy='{my:.1f}' r='5.5' fill='none' stroke='#f59e0b' stroke-width='2'/>"
                f"<text x='{lx:.1f}' y='{pad_t + 12}' text-anchor='{anch}' fill='#fbbf24' font-size='11' font-weight='700'>{esc(p.marker)}</text>"
            )

    pts_nav = " ".join(f"{_x(i):.1f},{_yn(v):.1f}" for i, v in enumerate(navs))
    pts_bm = " ".join(f"{_x(i):.1f},{_yn(v):.1f}" for i, v in enumerate(b_norm) if v is not None)

    dots_nav = "".join(
        f"<circle cx='{_x(i):.1f}' cy='{_yn(v):.1f}' r='3.6' fill='#38bdf8' stroke='#0f172a' stroke-width='1.3' "
        f"data-tip='{esc(dates[i])} {esc(series_label)}={v:.4f} DD={dds[i]:.2f}%'></circle>"
        for i, v in enumerate(navs)
    )
    dots_bm = "".join(
        f"<circle cx='{_x(i):.1f}' cy='{_yn(v):.1f}' r='2.8' fill='#a78bfa' stroke='#0f172a' stroke-width='1' "
        f"data-tip='{esc(dates[i])} {esc(benchmark_label)}={v:.4f}'></circle>"
        for i, v in enumerate(b_norm) if v is not None
    )

    if n == 1:
        dd_poly = f"{_x(0) - 8:.1f},{dd_top:.1f} {_x(0) - 8:.1f},{_yd(dds[0]):.1f} {_x(0) + 8:.1f},{_yd(dds[0]):.1f} {_x(0) + 8:.1f},{dd_top:.1f}"
    else:
        dd_pts = " ".join(f"{_x(i):.1f},{_yd(v):.1f}" for i, v in enumerate(dds))
        dd_poly = f"{_x(0):.1f},{dd_top:.1f} {dd_pts} {_x(n - 1):.1f},{dd_top:.1f}"

    y_ref = _yd(mdd_ref_pct)
    dd_axis = (
        f"<line x1='{pad_l}' y1='{dd_top}' x2='{width - pad_r}' y2='{dd_top}' stroke='#334155'/>"
        f"<line x1='{pad_l}' y1='{y_ref:.1f}' x2='{width - pad_r}' y2='{y_ref:.1f}' stroke='#ef4444' stroke-dasharray='5,3' stroke-width='1.3'/>"
        f"<text x='{pad_l - 8}' y='{dd_top + 9}' text-anchor='end' fill='#94a3b8' font-size='10'>0%</text>"
        f"<text x='{pad_l - 8}' y='{y_ref + 3:.1f}' text-anchor='end' fill='#f87171' font-size='10' font-weight='700'>{mdd_ref_pct:.1f}%</text>"
    )

    step = max(1, (n + 6) // 7)
    x_labels = []
    seen = set()
    for i in list(range(0, n, step)) + [n - 1]:
        if i not in seen:
            seen.add(i)
            x_labels.append(
                f"<text x='{_x(i):.1f}' y='{total_h - 6}' text-anchor='middle' fill='#94a3b8' font-size='10'>{esc(dates[i])}</text>"
            )

    return (
        f"<svg viewBox='0 0 {width} {total_h}' class='zsvg-chart' role='img' aria-label='{esc(series_label)} NAV and Drawdown'>"
        + "".join(grid) + "".join(markers_svg)
        + (f"<polyline fill='none' stroke='#a78bfa' stroke-width='2' stroke-dasharray='6,3' points='{pts_bm}'/>" if pts_bm else "")
        + f"<polyline fill='none' stroke='#38bdf8' stroke-width='2.4' points='{pts_nav}'/>"
        + dots_bm + dots_nav
        + f"<polygon points='{dd_poly}' fill='rgba(239,68,68,0.28)' stroke='#ef4444' stroke-width='1.2'/>"
        + dd_axis + "".join(x_labels) + "</svg>"
    )


def evaluate_allocation_drift(
    primary_equity: float,
    secondary_equity: float,
    *,
    target_primary_weight: float = 0.60,
    tolerance_pct: float = 0.03,
    is_rebalance_window: bool = True,
) -> AllocationDriftResult:
    """Evaluate two-sleeve allocation drift against a symmetric tolerance band."""
    pe = max(0.0, finite_or(primary_equity, 0.0))
    se = max(0.0, finite_or(secondary_equity, 0.0))
    total = pe + se
    actual_w = (pe / total) if total > 0 else target_primary_weight
    drift = actual_w - target_primary_weight
    transfer = abs(pe - total * target_primary_weight)
    breached = abs(drift) >= tolerance_pct - 1e-12

    if breached and is_rebalance_window:
        status = "TRIGGERED"
        direction = "SELL_PRIMARY_TO_SECONDARY" if drift > 0 else "SELL_SECONDARY_TO_PRIMARY"
    elif breached:
        status = "SILENT_OUT_OF_WINDOW"
        direction = "HOLD"
    else:
        status = "WITHIN_BAND"
        direction = "HOLD"

    return AllocationDriftResult(
        actual_primary_weight=actual_w,
        target_primary_weight=target_primary_weight,
        drift_pct=drift,
        tolerance_pct=tolerance_pct,
        is_rebalance_window=is_rebalance_window,
        status=status,
        suggested_transfer=transfer,
        direction=direction,
    )


def render_drift_gauge_svg(
    drift_pct_points: float,
    *,
    scale_limit: float = 8.0,
    warn_band: float = 2.0,
    trigger_band: float = 3.0,
    center_label: str | None = None,
) -> str:
    """Render a semicircle SVG drift gauge with green/amber/red bands."""
    d_val = finite_or(drift_pct_points, 0.0)
    cx, cy, radius = 180.0, 155.0, 120.0

    def _xy(p: float, r: float = radius) -> tuple[float, float]:
        clamped = max(-scale_limit, min(scale_limit, p))
        ang = math.pi * (1.0 - (clamped + scale_limit) / (2.0 * scale_limit))
        return cx + r * math.cos(ang), cy - r * math.sin(ang)

    def _arc(p1: float, p2: float) -> str:
        x1, y1 = _xy(p1)
        x2, y2 = _xy(p2)
        return f"M {x1:.2f} {y1:.2f} A {radius:.1f} {radius:.1f} 0 0 1 {x2:.2f} {y2:.2f}"

    nx, ny = _xy(d_val, radius - 18.0)
    lbl = esc(center_label) if center_label else f"{d_val:+.2f}%"
    return (
        "<svg viewBox='0 0 360 185' class='zsvg-chart' style='max-width:390px;margin:0 auto' role='img' aria-label='Allocation Drift Gauge'>"
        f"<path d='{_arc(-scale_limit, -trigger_band)}' fill='none' stroke='#ef4444' stroke-width='18'/>"
        f"<path d='{_arc(-trigger_band, -warn_band)}' fill='none' stroke='#f59e0b' stroke-width='18'/>"
        f"<path d='{_arc(-warn_band, warn_band)}' fill='none' stroke='#10b981' stroke-width='18'/>"
        f"<path d='{_arc(warn_band, trigger_band)}' fill='none' stroke='#f59e0b' stroke-width='18'/>"
        f"<path d='{_arc(trigger_band, scale_limit)}' fill='none' stroke='#ef4444' stroke-width='18'/>"
        f"<line x1='{cx:.1f}' y1='{cy:.1f}' x2='{nx:.2f}' y2='{ny:.2f}' stroke='#f8fafc' stroke-width='3.2' stroke-linecap='round'/>"
        f"<circle cx='{cx:.1f}' cy='{cy:.1f}' r='6.5' fill='#38bdf8' stroke='#0f172a' stroke-width='2'/>"
        f"<text x='36' y='172' fill='#94a3b8' font-size='11'>-{scale_limit:.0f}%</text>"
        f"<text x='180' y='24' text-anchor='middle' fill='#94a3b8' font-size='11'>0% (Band ±{trigger_band:.0f}%)</text>"
        f"<text x='324' y='172' text-anchor='end' fill='#94a3b8' font-size='11'>+{scale_limit:.0f}%</text>"
        f"<text x='{cx:.1f}' y='125' text-anchor='middle' fill='#f8fafc' font-size='21' font-weight='700'>{lbl}</text>"
        "</svg>"
    )


def render_stacked_bar_html(weights: Mapping[str, float]) -> str:
    """Render a pure-CSS horizontal stacked allocation bar with hover tooltips."""
    items = [(str(k), max(0.0, finite_or(v, 0.0))) for k, v in weights.items() if finite_or(v, 0.0) > 0.001]
    if not items:
        return "<div class='zsvg-empty'>No active allocation weights.</div>"
    total = sum(v for _, v in items)
    if total <= 0:
        return "<div class='zsvg-empty'>No active allocation weights.</div>"
    items.sort(key=lambda kv: -kv[1])
    segs = []
    for idx, (label, val) in enumerate(items):
        pct = val / total * 100.0
        col = PALETTE[idx % len(PALETTE)]
        txt = f"{label} {pct:.0f}%" if pct >= 10.0 else ""
        segs.append(
            f"<div class='zsvg-stack-seg' style='width:{pct:.2f}%;background:{col}' "
            f"data-tip='{esc(label)}: {pct:.1f}%'>{esc(txt)}</div>"
        )
    return "<div class='zsvg-stack-bar'>" + "".join(segs) + "</div>"
