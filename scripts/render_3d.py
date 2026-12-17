"""Render the 3D contribution charts used in the profile README."""

from __future__ import annotations

import json
import math
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "contributions.json"
CITY_PATH = ROOT / "contributions-3d.svg"
TOWERS_PATH = ROOT / "months-3d.svg"

MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# Top face colour per level (0 = no contributions). The two visible
# sides use darker versions of the same colour.
DARK_LEVELS = ("#1c232d", "#0e4429", "#006d32", "#26a641", "#39d353")
LIGHT_LEVELS = ("#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39")

FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif'


class View:
    """Map grid coordinates (w, d) and a height in pixels to the screen."""

    def __init__(self, ox: float, oy: float, w: tuple[float, float], d: tuple[float, float]):
        self.ox, self.oy = ox, oy
        self.wx, self.wy = w
        self.dx, self.dy = d

    def at(self, w: float, d: float, h: float = 0.0) -> tuple[float, float]:
        return (
            self.ox + w * self.wx + d * self.dx,
            self.oy + w * self.wy + d * self.dy - h,
        )

    def ground_text(self, w: float, d: float) -> str:
        """Transform that lays text flat on the ground, running along w."""
        x, y = self.at(w, d)
        wl = math.hypot(self.wx, self.wy)
        dl = math.hypot(self.dx, self.dy)
        return (
            f"matrix({self.wx / wl:.3f} {self.wy / wl:.3f} "
            f"{-self.dx / dl:.3f} {-self.dy / dl:.3f} {x:.1f} {y:.1f})"
        )


def shade(colour: str, factor: float) -> str:
    channels = (int(colour[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{min(255, round(c * factor)):02x}" for c in channels)


def points(*corners: tuple[float, float]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in corners)


def box(
    view: View,
    w0: float, d0: float, w1: float, d1: float,
    h: float, top: str, front: str, side: str, base: float = 0.0,
) -> str:
    """A box seen from the front-right: top face, front face (d0), right face (w1)."""
    a, b, c = view.at(w0, d0, base), view.at(w1, d0, base), view.at(w1, d1, base)
    at, bt, ct, et = (
        view.at(w0, d0, h), view.at(w1, d0, h),
        view.at(w1, d1, h), view.at(w0, d1, h),
    )
    return (
        f'<polygon class="{front}" points="{points(a, b, bt, at)}"/>'
        f'<polygon class="{side}" points="{points(b, c, ct, bt)}"/>'
        f'<polygon class="{top}" points="{points(at, bt, ct, et)}"/>'
    )


def bar(view: View, w0: float, d0: float, w1: float, d1: float, h: float, level: int) -> str:
    return box(view, w0, d0, w1, d1, h, f"t{level}", f"f{level}", f"s{level}")


def plate(view: View, w0: float, d0: float, w1: float, d1: float, thickness: float) -> str:
    return box(view, w0, d0, w1, d1, 0.0, "pt", "pf", "ps", base=-thickness)


def level_vars(levels: tuple[str, ...], front: float, side: float, bottom: float) -> str:
    return "\n      ".join(
        f"--t{i}: {top}; --f{i}: {shade(top, front)}; --fb{i}: {shade(top, front * bottom)}; "
        f"--s{i}: {shade(top, side)}; --sb{i}: {shade(top, side * bottom)};"
        for i, top in enumerate(levels)
    )


def gradients() -> str:
    """Side faces get a little darker towards the ground."""
    parts = []
    for i in range(5):
        for face in ("f", "s"):
            parts.append(
                f'<linearGradient id="{face}{i}" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0" class="{face}{i}a"/><stop offset="1" class="{face}{i}b"/>'
                f"</linearGradient>"
            )
    return "  <defs>\n    " + "\n    ".join(parts) + "\n  </defs>"


def style() -> str:
    level_classes = "\n    ".join(
        f".t{i} {{ fill: var(--t{i}); }} "
        f".f{i} {{ fill: url(#f{i}); }} .s{i} {{ fill: url(#s{i}); }} "
        f".f{i}a {{ stop-color: var(--f{i}); }} .f{i}b {{ stop-color: var(--fb{i}); }} "
        f".s{i}a {{ stop-color: var(--s{i}); }} .s{i}b {{ stop-color: var(--sb{i}); }}"
        for i in range(5)
    )
    return f"""  <style>
    :root {{
      color-scheme: light dark;
      --bg: #0d1117; --border: #30363d; --text: #f0f6fc; --muted: #9198a1; --accent: #f0883e;
      --pt: #151b23; --pf: #11161d; --ps: #0f1319;
      {level_vars(DARK_LEVELS, 0.78, 0.58, 0.62)}
    }}
    @media (prefers-color-scheme: light) {{
      :root {{
        --bg: #ffffff; --border: #d1d9e0; --text: #1f2328; --muted: #59636e; --accent: #bc4c00;
        --pt: #f6f8fa; --pf: #e3e8ed; --ps: #d6dce2;
        {level_vars(LIGHT_LEVELS, 0.9, 0.78, 0.85)}
      }}
    }}
    text {{ font-family: {FONT}; fill: var(--text); }}
    .bg {{ fill: var(--bg); stroke: var(--border); }}
    .muted {{ fill: var(--muted); }}
    .accent {{ fill: var(--accent); }}
    .pt {{ fill: var(--pt); }} .pf {{ fill: var(--pf); }} .ps {{ fill: var(--ps); }}
    {level_classes}
    .grow {{
      transform-box: fill-box; transform-origin: 50% 100%;
      animation: grow 0.9s cubic-bezier(0.2, 0.7, 0.3, 1) both;
    }}
    .fade {{ animation: fade 0.6s ease-out 1.6s both; }}
    @keyframes grow {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
    @keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{
      .grow, .fade {{ animation: none; }}
    }}
  </style>"""


def short_date(value: date) -> str:
    return f"{value.day} {MONTHS[value.month - 1]}"


def long_date(value: date) -> str:
    return f"{value.day} {MONTHS[value.month - 1]} {value.year}"


def day_count(value: int) -> str:
    return "1 day" if value == 1 else f"{value} days"


def level_for(value: int, maximum: int) -> int:
    if value <= 0 or maximum <= 0:
        return 0
    return min(4, 1 + int(value / maximum * 4 - 1e-9))


def svg_open(width: int, height: int, title: str, desc: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'  <title id="title">{title}</title>',
        f'  <desc id="desc">{desc}</desc>',
        style(),
        gradients(),
        f'  <rect class="bg" x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="6"/>',
    ]


def render_city(data: dict) -> str:
    days = data["days"]
    stats = data["stats"]
    first = date.fromisoformat(days[0]["date"])
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)

    cells = []
    for day in days:
        current = date.fromisoformat(day["date"])
        week, row = divmod((current - sunday).days, 7)
        cells.append((week, row, current, int(day["count"]), int(day["level"])))
    week_count = max(cell[0] for cell in cells) + 1
    top_count = max(cell[3] for cell in cells) or 1

    def tower_height(count: int) -> float:
        return 1.2 if count == 0 else 3 + 170 * math.sqrt(count / top_count)

    peak_week, peak_row, peak_date, peak_count, _ = max(cells, key=lambda cell: cell[3])

    # Put the grid as high as it can go without a tower (or the peak label)
    # reaching into the header. The card height follows from that.
    w_step, d_step = (11.4, 2.8), (7.6, -7.2)
    probe = View(0, 0, w_step, d_step)
    highest = min(
        probe.at(week + 0.1, 6 - row + 0.9, tower_height(count))[1]
        for week, row, _, count, _ in cells
    )
    peak_y = probe.at(peak_week + 0.5, 6 - peak_row + 0.5, tower_height(peak_count))[1]
    oy = max(104 - highest, 108 - peak_y, 104 - probe.at(-0.5, 7.4)[1])
    view = View(107, oy, w_step, d_step)

    # The stats go below the front edge of the plate, on the left.
    edge_left = view.at(-0.5, -1.9)
    edge_right = view.at(week_count + 0.5, -1.9)
    slope = (edge_right[1] - edge_left[1]) / (edge_right[0] - edge_left[0])
    stats_y = edge_left[1] + 9 + (430 - edge_left[0]) * slope + 44
    width = 860
    height = round(max(stats_y + 20, edge_right[1] + 9) + 26)

    # Draw week by week, back to front. A box can only cover boxes from
    # earlier weeks or further back, so it always lands on top of them.
    cells.sort(key=lambda cell: (cell[0], cell[1]))
    towers = []
    for week, row, _, count, level in cells:
        depth = 6 - row  # Sunday at the back, like the GitHub calendar
        shape = bar(view, week + 0.1, depth + 0.1, week + 0.9, depth + 0.9, tower_height(count), level)
        if count == 0:
            towers.append(f"    {shape}")
        else:
            delay = week * 20 + row * 8
            towers.append(f'    <g class="grow" style="animation-delay:{delay}ms">{shape}</g>')

    # A label at the start of every month. The first month is usually only
    # partly in range; it only gets a label if there is room before the next.
    starts = sorted(
        (week, current.month)
        for week, _, current, _, _ in cells
        if current.day == 1 or current == first
    )
    if len(starts) > 1 and starts[1][0] - starts[0][0] < 3:
        starts = starts[1:]
    labels = [
        f'    <text class="muted" font-size="10" '
        f'transform="{view.ground_text(week + 0.15, -1.4)}">{MONTHS[month - 1]}</text>'
        for week, month in starts
    ]

    # Label the busiest day, to the right of its tower unless that runs off the card.
    peak = ""
    if peak_count > 0:
        tx, ty = view.at(peak_week + 0.5, 6 - peak_row + 0.5, tower_height(peak_count))
        peak_text = f"{peak_count} on {short_date(peak_date)}"
        pill_w = len(peak_text) * 6.3 + 16
        side = 1 if tx + 16 + pill_w < width - 20 else -1
        x_end = tx + side * 16
        pill_x = x_end if side == 1 else x_end - pill_w
        peak = (
            f'  <g class="fade">\n'
            f'    <line x1="{tx + side * 3:.1f}" y1="{ty - 3:.1f}" x2="{x_end:.1f}" y2="{ty - 16:.1f}" '
            f'stroke="var(--accent)" stroke-width="1.2"/>\n'
            f'    <rect x="{pill_x:.1f}" y="{ty - 27:.1f}" width="{pill_w:.1f}" height="20" rx="10" '
            f'fill="var(--bg)" stroke="var(--accent)"/>\n'
            f'    <text class="accent" x="{pill_x + pill_w / 2:.1f}" y="{ty - 13:.1f}" '
            f'font-size="11" font-weight="600" text-anchor="middle">{peak_text}</text>\n'
            f"  </g>"
        )

    active_days = sum(1 for cell in cells if cell[3] > 0)
    average = round(stats["total"] / active_days) if active_days else 0
    numbers = [
        (f"{active_days}", "active days"),
        (day_count(stats["longest_streak"]), "longest streak"),
        (day_count(stats["current_streak"]), "current streak"),
        (f"{average}", "per active day"),
    ]
    stat_lines = []
    for index, (value, label) in enumerate(numbers):
        x = 32 + index * 100
        stat_lines.append(
            f'    <text x="{x}" y="{stats_y:.0f}" font-size="20" font-weight="600">{value}</text>\n'
            f'    <text class="muted" x="{x}" y="{stats_y + 20:.0f}" font-size="11">{label}</text>'
        )

    legend_view = View(730, 50, (8.0, 2.0), (6.0, -4.5))
    legend = [
        '    <text class="muted" x="722" y="50" font-size="11" text-anchor="end">Less</text>',
        '    <text class="muted" x="828" y="50" font-size="11" text-anchor="end">More</text>',
    ]
    for level in range(5):
        legend.append(
            "    " + bar(legend_view, level * 1.6, 0, level * 1.6 + 1, 1, 3 + level * 2.5, level)
        )

    fetched = date.fromisoformat(data["fetched_on"])
    plate_svg = plate(view, -0.5, -1.9, week_count + 0.5, 7.4, 9)

    lines = svg_open(
        width, height,
        "GitHub contributions in 3D",
        f"Each block is one day from {long_date(first)} to {long_date(cells[-1][2])}. "
        f"Taller and greener means more contributions. {stats['total']:,} contributions in total, "
        f"the busiest day was {short_date(peak_date)} with {peak_count}.",
    )
    lines += [
        f'  <text x="32" y="50" font-size="22" font-weight="600">{stats["total"]:,} '
        f'{"contribution" if stats["total"] == 1 else "contributions"}</text>',
        f'  <text class="muted" x="32" y="72" font-size="13">in the last year, as of {long_date(fetched)}</text>',
        "  <g>",
        *legend,
        "  </g>",
        f"  {plate_svg}",
        "  <g>",
        *labels,
        "  </g>",
        "  <g>",
        *towers,
        "  </g>",
        peak,
        "  <g>",
        *stat_lines,
        "  </g>",
        "</svg>",
    ]
    return "\n".join(lines) + "\n"


BAR_HEIGHT = 185


def bar_height(value: int, top: int) -> float:
    return 2.0 if value == 0 else max(3.0, BAR_HEIGHT * value / top)


def tower_row(
    view: View, values: list[int], names: list[str], first_delay: int
) -> tuple[list[str], list[str]]:
    top = max(values) or 1
    shapes, texts = [], []
    for index, value in enumerate(values):
        h = bar_height(value, top)
        level = level_for(value, top)
        shapes.append(
            f'    <g class="grow" style="animation-delay:{first_delay + index * 70}ms">'
            + bar(view, index + 0.18, 0.18, index + 0.82, 0.82, h, level)
            + "</g>"
        )
        x, y = view.at(index + 0.5, 0.5, h)
        look = 'class="accent" font-weight="600"' if value == top and value > 0 else 'class="muted"'
        texts.append(
            f'    <text {look} x="{x:.1f}" y="{y - 9:.1f}" font-size="11" '
            f'text-anchor="middle">{value:,}</text>'
        )
        texts.append(
            f'    <text class="muted" font-size="11" text-anchor="middle" '
            f'transform="{view.ground_text(index + 0.5, -0.78)}">{names[index]}</text>'
        )
    return shapes, texts


def render_towers(data: dict) -> str:
    monthly = sorted(data["stats"]["monthly_totals"].items())[-12:]
    month_values = [value for _, value in monthly]
    month_names = [MONTHS[int(key[5:7]) - 1] for key, _ in monthly]

    weekday_values = [0] * 7
    for day in data["days"]:
        weekday_values[date.fromisoformat(day["date"]).weekday()] += int(day["count"])

    # Both rows share a baseline. Lift it as far as the tallest value label allows.
    w_step, d_step = (30, 5), (15, -8.5)
    probe = View(0, 0, w_step, d_step)
    highest = min(
        probe.at(index + 0.5, 0.5, bar_height(value, max(values) or 1))[1]
        for values in (month_values, weekday_values)
        for index, value in enumerate(values)
    )
    oy = 84 - highest
    months_view = View(40, oy, w_step, d_step)
    weekday_view = View(527, oy, w_step, d_step)
    width = 860
    height = round(months_view.at(12.15, -1.3)[1] + 8 + 22)

    month_shapes, month_texts = tower_row(months_view, month_values, month_names, 0)
    weekday_shapes, weekday_texts = tower_row(weekday_view, weekday_values, list(WEEKDAYS), 500)

    busiest_month = month_names[month_values.index(max(month_values))]
    busiest_day = WEEKDAYS[weekday_values.index(max(weekday_values))]
    lines = svg_open(
        width, height,
        "Contributions per month and per day of the week",
        f"Two 3D bar charts. Left: contributions in each of the last 12 months, "
        f"{busiest_month} was the busiest. Right: contributions per day of the week over the "
        f"last year, {busiest_day} is the busiest.",
    )
    lines += [
        '  <text x="32" y="44" font-size="14" font-weight="600">Per month</text>',
        '  <text x="519" y="44" font-size="14" font-weight="600">Per day of the week</text>',
        "  " + plate(months_view, -0.15, -1.3, 12.15, 1.0, 8),
        "  " + plate(weekday_view, -0.15, -1.3, 7.15, 1.0, 8),
        "  <g>",
        *month_shapes,
        *weekday_shapes,
        "  </g>",
        '  <g class="fade">',
        *month_texts,
        *weekday_texts,
        "  </g>",
        "</svg>",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    CITY_PATH.write_text(render_city(data), encoding="utf-8")
    TOWERS_PATH.write_text(render_towers(data), encoding="utf-8")
    print(f"Wrote {CITY_PATH.name} and {TOWERS_PATH.name}")


if __name__ == "__main__":
    main()
