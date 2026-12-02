import math

import matplotlib as mpl
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

BACKGROUND = "#F4F1EA"
TEXT = "#1F1D1A"
TEXT_SECONDARY = "#4A4540"
AXIS = "#CFC8BA"
GRID = "#E3DDD0"
ACCENT = "#8E1B2B"

METHODS = ["Internet checksum", "Fletcher-16", "Adler-32", "CRC-32"]
METHOD_COLORS = {
    "Internet checksum": "#8A8278",
    "Fletcher-16": "#3E5C76",
    "Adler-32": "#B07D2B",
    "CRC-32": "#8E1B2B",
}

METHOD_MARKERS = {"Internet checksum": "D", "Fletcher-16": "s", "Adler-32": "^", "CRC-32": "o"}
SHORT_NAMES = {"Internet checksum": "Internet", "Fletcher-16": "Fletcher", "Adler-32": "Adler", "CRC-32": "CRC"}

TICK_PT = 18
LABEL_PT = 20
SERIES_LABEL_PT = 20
NOTE_PT = 17
LINE_PT = 2.5
MARKER_PT = 7
MARKER_EDGE_PT = 1.5


def apply_deck_style() -> None:
    mpl.rcParams.update({
        "figure.facecolor": BACKGROUND,
        "axes.facecolor": BACKGROUND,
        "savefig.facecolor": BACKGROUND,
        "figure.dpi": 100,
        "savefig.dpi": 200,
        "svg.fonttype": "path",
        "font.family": "serif",
        "font.serif": ["Georgia", "DejaVu Serif"],
        "mathtext.fontset": "cm",
        "text.color": TEXT,
        "axes.labelcolor": TEXT,
        "axes.labelsize": LABEL_PT,
        "axes.labelpad": 10,
        "axes.edgecolor": AXIS,
        "axes.linewidth": 1.2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "axes.titlesize": LABEL_PT,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": AXIS,
        "ytick.color": AXIS,
        "xtick.labelcolor": TEXT_SECONDARY,
        "ytick.labelcolor": TEXT_SECONDARY,
        "xtick.labelsize": TICK_PT,
        "ytick.labelsize": TICK_PT,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": 5,
        "ytick.major.size": 5,
        "xtick.major.width": 1.2,
        "ytick.major.width": 1.2,
        "xtick.minor.visible": False,
        "ytick.minor.visible": False,
        "lines.linewidth": LINE_PT,
        "lines.markersize": MARKER_PT,
        "lines.markeredgewidth": MARKER_EDGE_PT,
        "lines.markeredgecolor": BACKGROUND,
        "legend.frameon": False,
    })


def log_axis(axis, lo_exp: int, hi_exp: int) -> None:
    axis.set_major_locator(FixedLocator([10.0 ** e for e in range(lo_exp, hi_exp + 1)]))
    axis.set_minor_locator(NullLocator())
    axis.set_major_formatter(FuncFormatter(
        lambda v, _: "$1$" if v == 1 else f"$10^{{{round(math.log10(v))}}}$" if v > 0 else ""))


def spread_labels(ax, items, min_gap_pt: float = SERIES_LABEL_PT * 1.25, dx_pt: float = 10.0):
    fig = ax.figure
    px_per_pt = fig.dpi / 72
    ys = [ax.transData.transform((x, y))[1] / px_per_pt for x, y, _, _ in items]
    order = sorted(range(len(items)), key=lambda i: ys[i])
    placed = {}

    for i in order:
        placed[i] = max(ys[i], max(placed.values()) + min_gap_pt) if placed else ys[i]

    shift = (sum(ys) - sum(placed.values())) / len(items)  # re-centre the stack on the data

    for i, (x, y, text, color) in enumerate(items):
        ax.annotate(text, xy=(x, y), xytext=(dx_pt, placed[i] + shift - ys[i]), textcoords="offset points",
                    ha="left", va="center", fontsize=SERIES_LABEL_PT, color=color, annotation_clip=False)


def keep_inside(fig, margin_px: float = 14) -> None:
    for _ in range(5):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()

        right = max((t.get_window_extent(renderer).x1 for ax in fig.axes for t in ax.texts), default=0)
        overflow = right - (fig.bbox.width - margin_px)
        if overflow <= 0.5:
            return

        fig.subplots_adjust(right=fig.subplotpars.right - overflow / fig.bbox.width)


def dodge(i: int, n: int, step: float) -> float:
    return (i - (n - 1) / 2) * step

