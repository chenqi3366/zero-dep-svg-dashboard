"""Self-contained zero-CDN offline HTML dashboard builder with atomic file writes."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import os
from pathlib import Path
from typing import Sequence

from .charts import esc


@dataclass(frozen=True)
class KpiCard:
    label: str
    value: str
    subtext: str = ""
    badge_text: str = ""
    badge_tone: str = "info"  # "ok" | "warn" | "danger" | "info" | "muted"


def render_table_html(headers: Sequence[str], rows: Sequence[Sequence[object]], *, numeric_cols: set[int] | None = None) -> str:
    """Render an HTML-escaped table with tabular-num alignment on numeric columns."""
    num_set = numeric_cols or set()
    if not rows:
        return "<div class='zsvg-empty'>No records to display.</div>"
    th_html = "".join(
        f"<th class='{'zsvg-num' if i in num_set else ''}'>{esc(h)}</th>"
        for i, h in enumerate(headers)
    )
    tr_list = []
    for r in rows:
        tds = "".join(
            f"<td class='{'zsvg-num' if i in num_set else ''}'>{esc(val)}</td>"
            for i, val in enumerate(r)
        )
        tr_list.append(f"<tr>{tds}</tr>")
    return (
        "<div class='zsvg-table-wrap'><table><thead><tr>"
        + th_html
        + "</tr></thead><tbody>"
        + "\n".join(tr_list)
        + "</tbody></table></div>"
    )


class DashboardBuilder:
    """Compose sections into a single offline HTML document and persist atomically."""

    def __init__(self, title: str, *, subtitle: str = "", badge: str = "OFFLINE · STDLIB ONLY") -> None:
        self.title = title
        self.subtitle = subtitle
        self.badge = badge
        self._sections: list[tuple[str, str, str, str]] = []  # (id, heading, sub, body_html)

    def add_kpi_strip(self, heading: str, cards: Sequence[KpiCard], *, subtitle: str = "", section_id: str | None = None) -> "DashboardBuilder":
        blocks = []
        for c in cards:
            tone = c.badge_tone if c.badge_tone in ("ok", "warn", "danger", "info", "muted") else "info"
            b_html = f"<span class='zsvg-badge zsvg-badge-{tone}'>{esc(c.badge_text)}</span>" if c.badge_text else ""
            blocks.append(
                "<div class='zsvg-kpi'>"
                f"  <div class='zsvg-kpi-top'><span>{esc(c.label)}</span>{b_html}</div>"
                f"  <div class='zsvg-kpi-val'>{esc(c.value)}</div>"
                f"  <div class='zsvg-kpi-sub'>{esc(c.subtext)}</div>"
                "</div>"
            )
        return self.add_html_section(
            heading,
            "<div class='zsvg-kpi-grid'>" + "".join(blocks) + "</div>",
            subtitle=subtitle,
            section_id=section_id,
        )

    def add_html_section(self, heading: str, body_html: str, *, subtitle: str = "", section_id: str | None = None) -> "DashboardBuilder":
        sid = section_id or f"sec-{len(self._sections) + 1}"
        self._sections.append((sid, heading, subtitle, body_html))
        return self

    def render(self) -> str:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        nav_links = "".join(
            f"<a class='zsvg-tab{' active' if i == 0 else ''}' href='#{esc(sid)}'>{esc(head)}</a>"
            for i, (sid, head, _, _) in enumerate(self._sections)
        )
        sec_blocks = "".join(
            f"<section id='{esc(sid)}' class='zsvg-card'>"
            f"  <h2>{esc(head)} <span class='zsvg-sub'>{esc(sub)}</span></h2>"
            f"  {body}"
            "</section>"
            for sid, head, sub, body in self._sections
        )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{esc(self.title)}</title>
<style>
  :root {{
    --bg: #0b1120; --card: #111827; --sub: #162033; --border: #1f2937;
    --text: #e2e8f0; --muted: #94a3b8; --accent: #38bdf8;
    --ok: #10b981; --warn: #f59e0b; --danger: #ef4444;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px 24px 36px; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.5;
  }}
  .zsvg-wrap {{ max-width: 1280px; margin: 0 auto; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
    gap: 12px; margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid var(--border);
  }}
  h1 {{ margin: 0; font-size: 21px; }}
  .zsvg-tag {{
    display: inline-block; margin-left: 8px; padding: 2px 9px; border-radius: 999px;
    background: rgba(56,189,248,0.14); color: var(--accent); font-size: 11px; font-weight: 700;
  }}
  .zsvg-meta {{ font-size: 12px; color: var(--muted); }}
  nav {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }}
  .zsvg-tab {{
    padding: 5px 12px; border-radius: 8px; font-size: 13px; color: var(--text);
    text-decoration: none; background: var(--sub); border: 1px solid var(--border);
  }}
  .zsvg-tab:hover, .zsvg-tab.active {{ border-color: var(--accent); color: var(--accent); }}
  .zsvg-card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 18px 20px; margin-bottom: 18px;
  }}
  .zsvg-card h2 {{ margin: 0 0 12px; font-size: 16px; display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; }}
  .zsvg-sub {{ font-size: 12px; color: var(--muted); font-weight: 400; }}
  .zsvg-kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }}
  .zsvg-kpi {{ background: var(--sub); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; }}
  .zsvg-kpi-top {{ display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--muted); }}
  .zsvg-kpi-val {{ font-size: 22px; font-weight: 700; margin: 6px 0 4px; font-family: ui-monospace, Menlo, Consolas, monospace; }}
  .zsvg-kpi-sub {{ font-size: 12px; color: var(--muted); }}
  .zsvg-badge {{ display: inline-block; padding: 2px 8px; border-radius: 6px; font-size: 11px; font-weight: 700; }}
  .zsvg-badge-ok {{ background: rgba(16,185,129,0.18); color: #34d399; border: 1px solid rgba(16,185,129,0.4); }}
  .zsvg-badge-warn {{ background: rgba(245,158,11,0.22); color: #fbbf24; border: 1px solid rgba(245,158,11,0.55); }}
  .zsvg-badge-danger {{ background: rgba(239,68,68,0.18); color: #f87171; border: 1px solid rgba(239,68,68,0.4); }}
  .zsvg-badge-info {{ background: rgba(56,189,248,0.16); color: #38bdf8; border: 1px solid rgba(56,189,248,0.4); }}
  .zsvg-badge-muted {{ background: #1e293b; color: #94a3b8; }}
  .zsvg-chart {{ width: 100%; height: auto; display: block; background: #0f172a; border-radius: 8px; border: 1px solid var(--border); }}
  .zsvg-stack-bar {{ display: flex; width: 100%; height: 22px; border-radius: 6px; overflow: hidden; background: #1e293b; }}
  .zsvg-stack-seg {{ display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700; color: #0b1120; white-space: nowrap; overflow: hidden; }}
  .zsvg-table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ color: var(--muted); font-size: 12px; }}
  .zsvg-num {{ text-align: right; font-family: ui-monospace, Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; }}
  .zsvg-empty {{ padding: 18px; text-align: center; color: var(--muted); background: #0f172a; border: 1px dashed #334155; border-radius: 8px; font-size: 13px; }}
  #zsvg-tip {{
    position: fixed; display: none; pointer-events: none; z-index: 999;
    background: #0f172a; color: #f8fafc; border: 1px solid #38bdf8;
    padding: 5px 9px; border-radius: 6px; font-size: 12px;
  }}
  footer {{ text-align: center; font-size: 11px; color: var(--muted); margin-top: 8px; }}
</style>
</head>
<body>
<div id="zsvg-tip"></div>
<div class="zsvg-wrap">
  <header>
    <div>
      <h1>{esc(self.title)} <span class="zsvg-tag">{esc(self.badge)}</span></h1>
      <div class="zsvg-meta">{esc(self.subtitle)}</div>
    </div>
    <div class="zsvg-meta">Generated: {ts}</div>
  </header>
  <nav>{nav_links}</nav>
  {sec_blocks}
  <footer>Generated with zero-dep-svg-dashboard · Zero external CDN · Pure Python stdlib</footer>
</div>
<script>
(function() {{
  var tip = document.getElementById('zsvg-tip');
  document.addEventListener('mousemove', function(e) {{
    var el = e.target.closest ? e.target.closest('[data-tip]') : null;
    if (el && el.getAttribute('data-tip')) {{
      tip.textContent = el.getAttribute('data-tip');
      tip.style.display = 'block';
      tip.style.left = Math.min(window.innerWidth - 260, e.clientX + 12) + 'px';
      tip.style.top = (e.clientY + 14) + 'px';
    }} else {{
      tip.style.display = 'none';
    }}
  }});
}})();
</script>
</body>
</html>
"""

    def write_atomic(self, out_path: str | Path) -> Path:
        """Atomically persist the rendered HTML via `.tmp` + `os.replace`."""
        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(self.render(), encoding="utf-8")
        os.replace(tmp, target)
        return target
