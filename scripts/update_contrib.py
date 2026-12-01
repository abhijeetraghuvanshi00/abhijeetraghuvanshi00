"""Generate an animated electric-blue Contribution Graph SVG from live GitHub contributions."""

from __future__ import annotations

import re
import urllib.request
from pathlib import Path

USERNAME = "abhijeetraghuvanshi00"
OUT_SVG = Path(__file__).resolve().parent.parent / "assets" / "contrib-graph.svg"


def fetch_recent_contributions(username: str, days_count: int = 15) -> list[tuple[str, int]]:
    """Fetch daily contribution counts for the last `days_count` days from GitHub."""
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")

    tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html))
    records: list[tuple[str, int]] = []
    for tag in re.findall(r"<td[^>]+ContributionCalendar-day[^>]*>", html):
        date_m = re.search(r'data-date="([^"]+)"', tag)
        id_m = re.search(r'id="([^"]+)"', tag)
        if not (date_m and id_m):
            continue
        tip = tips.get(id_m.group(1), "")
        cnt_m = re.match(r"(\d+)\s+contribution", tip)
        records.append((date_m.group(1), int(cnt_m.group(1)) if cnt_m else 0))

    records.sort(key=lambda item: item[0])
    return records[-days_count:] if records else [("Today", 0)]


def catmull_rom_path(points: list[tuple[float, float]]) -> str:
    """Convert polyline points into a smooth SVG cubic Bezier path clamped above baseline."""
    if len(points) < 2:
        return ""
    d = [f"M {points[0][0]:.1f},{points[0][1]:.1f}"]
    n = len(points)
    for i in range(n - 1):
        p0 = points[max(i - 1, 0)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(i + 2, n - 1)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = p1[1] + (p2[1] - p0[1]) / 6.0
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = p2[1] - (p3[1] - p1[1]) / 6.0
        # Clamp control Y inside chart bounds so smooth spline never dips below baseline
        c1y = min(max(c1y, 58.0), 218.0)
        c2y = min(max(c2y, 58.0), 218.0)
        d.append(f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    return " ".join(d)


def build_svg(records: list[tuple[str, int]]) -> str:
    """Render electric-blue + midnight-navy animated contribution graph SVG."""
    w, h = 920, 278
    pad_l, pad_r, pad_t, pad_b = 64.0, 38.0, 58.0, 60.0
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    base_y = pad_t + plot_h

    max_val = max((c for _, c in records), default=1)
    y_ceil = max(4, ((max_val + 3) // 4) * 4)

    n = len(records)
    pts: list[tuple[float, float]] = []
    for idx, (_, cnt) in enumerate(records):
        x = pad_l + (plot_w * idx / max(n - 1, 1))
        y = base_y - (cnt / y_ceil) * plot_h
        pts.append((x, y))

    line_d = catmull_rom_path(pts)
    area_d = f"{line_d} L {pts[-1][0]:.1f},{base_y:.1f} L {pts[0][0]:.1f},{base_y:.1f} Z"

    # Y-axis gridlines & labels
    y_grid_lines = []
    for step in range(5):
        val = int(round(y_ceil * step / 4))
        yy = base_y - (plot_h * step / 4)
        y_grid_lines.append(
            f'<line x1="{pad_l:.1f}" y1="{yy:.1f}" x2="{w - pad_r:.1f}" y2="{yy:.1f}" '
            f'stroke="rgba(56,189,248,0.16)" stroke-width="1" stroke-dasharray="4 4"/>'
        )
        y_grid_lines.append(
            f'<text x="{pad_l - 12:.1f}" y="{yy + 4:.1f}" text-anchor="end" '
            f'font-family="Consolas, monospace" font-size="11.5" fill="#93c5fd">{val}</text>'
        )

    # X-axis labels (MM-DD) & plotted glowing points
    x_labels = []
    nodes = []
    for idx, ((date_str, cnt), (px, py)) in enumerate(zip(records, pts)):
        short_d = date_str[5:] if len(date_str) >= 10 else date_str
        if idx % 2 == 0 or idx == n - 1:
            x_labels.append(
                f'<text x="{px:.1f}" y="{base_y + 22:.1f}" text-anchor="middle" '
                f'font-family="Consolas, monospace" font-size="11" fill="#93c5fd">{short_d}</text>'
            )
        if idx == n - 1:
            nodes.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="rgba(56,189,248,0.35)" class="pulse"/>'
            )
        r_dot = "4.8" if cnt > 0 else "3.3"
        fill_dot = "#ffffff" if cnt > 0 else "#0066ff"
        nodes.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r_dot}" fill="{fill_dot}" '
            f'stroke="#38bdf8" stroke-width="2" filter="url(#glow)"/>'
        )

    total_recent = sum(c for _, c in records)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
  <defs>
    <linearGradient id="bgNavy" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#030816"/>
      <stop offset="55%" stop-color="#06122c"/>
      <stop offset="100%" stop-color="#081a3e"/>
    </linearGradient>
    <linearGradient id="areaBlue" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0077ff" stop-opacity="0.58"/>
      <stop offset="70%" stop-color="#0055ff" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#040b1c" stop-opacity="0.02"/>
    </linearGradient>
    <linearGradient id="lineCyan" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#0077ff"/>
      <stop offset="55%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#ffffff"/>
    </linearGradient>
    <linearGradient id="scanSweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="rgba(56,189,248,0)"/>
      <stop offset="50%" stop-color="rgba(56,189,248,0.16)"/>
      <stop offset="100%" stop-color="rgba(56,189,248,0)"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="12"/>
    </clipPath>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="3.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <style>
    @keyframes scanMove {{ 0% {{ transform: translateX(-160px); }} 55%, 100% {{ transform: translateX({w + 160}px); }} }}
    @keyframes pulseDot {{ 0%, 100% {{ transform: scale(0.75); opacity: 0.4; }} 50% {{ transform: scale(1.45); opacity: 1; }} }}
    @keyframes linePulse {{ 0%, 100% {{ stroke-opacity: 0.85; }} 50% {{ stroke-opacity: 1; }} }}
    .scan {{ animation: scanMove 4.6s ease-in-out infinite; }}
    .pulse {{ transform-box: fill-box; transform-origin: center; animation: pulseDot 1.9s ease-in-out infinite; }}
    .curve {{ animation: linePulse 2.6s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#cardClip)">
    <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="12" fill="url(#bgNavy)"/>
    <rect x="0" y="0" width="120" height="{h}" fill="url(#scanSweep)" class="scan"/>
  </g>
  <rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="12" fill="none" stroke="#0066ff" stroke-width="2.5"/>

  <text x="{w / 2:.1f}" y="31" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="18" font-weight="700" fill="#ffffff">
    @{USERNAME}'s Contribution Graph
  </text>
  <rect x="{w - 178}" y="14" width="144" height="24" rx="12" fill="#040b1c" stroke="#38bdf8" stroke-width="1.2"/>
  <text x="{w - 106}" y="30" text-anchor="middle" font-family="Consolas, monospace" font-size="11.5" font-weight="700" fill="#38bdf8">
    15D TOTAL: {total_recent}
  </text>

  {''.join(y_grid_lines)}
  {''.join(x_labels)}

  <path d="{area_d}" fill="url(#areaBlue)"/>
  <path d="{line_d}" fill="none" stroke="url(#lineCyan)" stroke-width="3.2" stroke-linecap="round" filter="url(#glow)" class="curve"/>
  {''.join(nodes)}

  <text x="{w / 2:.1f}" y="{h - 14}" text-anchor="middle" font-family="Consolas, monospace" font-size="11.5" fill="#93c5fd">
    Days (UTC)
  </text>
</svg>
"""


def main() -> None:
    records = fetch_recent_contributions(USERNAME, days_count=15)
    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text(build_svg(records), encoding="utf-8")
    print(f"Wrote {OUT_SVG} with {len(records)} days (total={sum(c for _, c in records)})")


if __name__ == "__main__":
    main()
