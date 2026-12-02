import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FixedFormatter, MultipleLocator, NullLocator

import deck_style as ds

matplotlib.use("Agg")
RESULTS = Path("results")
OUT = Path("figures")
ERROR_TYPES = ["Random bit flips", "Byte swaps", "Burst errors"]
PACKET_SIZES = [64, 128, 256, 512, 1024, 1500]
FIG4_MARKER_PT = 14
BURST_BIN = 16


# uv run packetsim --figures results -n 20000    # regenerate the data
# uv run --group plots python make_figures.py   # draw figures/fig1-fig5
def read_csv(name: str) -> list[dict]:
    with open(RESULTS / name, newline="") as f:
        return list(csv.DictReader(f))


def pooled(rows, *keys) -> dict:
    acc = defaultdict(lambda: [0, 0])
    for r in rows:
        k = tuple(r[key] for key in keys)
        acc[k][0] += int(r["trials"])
        acc[k][1] += int(r["undetected"])
    return {k: tuple(v) for k, v in acc.items()}


def rate_or_bound(trials: int, undetected: int) -> tuple[float, bool]:
    return (3 / trials, True) if undetected == 0 else (undetected / trials, False)


def fmt_n(n: int) -> str:
    return f"{n / 1e6:.2g}M" if n >= 1_000_000 else f"{n:,}"


def finish(fig, name: str) -> None:
    ds.keep_inside(fig)
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / f"{name}.png")
    fig.savefig(OUT / f"{name}_transparent.png", transparent=True)
    fig.savefig(OUT / f"{name}.svg")
    plt.close(fig)
    print(f"wrote {OUT / name}.png, {name}_transparent.png, {name}.svg")


def log_limits(values, pad=0.35):
    lo, hi = min(values), max(values)
    return math.floor(math.log10(lo) - pad), math.ceil(math.log10(hi) + pad)


def fig1_detection():
    rows = read_csv("detection.csv")
    data = pooled(rows, "method", "error_type")
    fig, ax = plt.subplots(figsize=(16.64, 6.0))

    n = len(ds.METHODS)
    group_w = 0.8
    bar_w = group_w / n
    values = [rate_or_bound(*data[m, e])[0] for e in ERROR_TYPES for m in ds.METHODS]
    lo, hi = log_limits(values + [1e-1])
    hi = min(hi, 0)
    ax.set_yscale("log")
    ax.set_ylim(10.0 ** lo, 10.0 ** hi)
    base = 10.0 ** lo

    for gi, e in enumerate(ERROR_TYPES):
        for mi, m in enumerate(ds.METHODS):
            x = gi - group_w / 2 + bar_w * (mi + 0.5)
            trials, undetected = data[m, e]
            value, zero = rate_or_bound(trials, undetected)
            color = ds.METHOD_COLORS[m]
            w = bar_w * 0.86
            if zero:
                ax.add_patch(Rectangle((x - w / 2, base), w, value - base, facecolor="none",
                                       edgecolor=color, linewidth=1.8, zorder=2))
                ax.annotate(f"0 in\n{fmt_n(trials)}", xy=(x, value), xytext=(0, 6), textcoords="offset points",
                            ha="center", va="bottom", fontsize=ds.NOTE_PT, style="italic",
                            color=ds.TEXT_SECONDARY, linespacing=1.0)
            else:
                ax.add_patch(Rectangle((x - w / 2, base), w, value - base, facecolor=color,
                                       edgecolor="none", zorder=2))

            ax.annotate(ds.SHORT_NAMES[m], xy=(x, 0), xycoords=("data", "axes fraction"),
                        xytext=(0, -10), textcoords="offset points", ha="center", va="top",
                        fontsize=ds.NOTE_PT, color=color)

    ax.set_xlim(-0.5, len(ERROR_TYPES) - 0.5)
    ax.xaxis.set_major_locator(FixedLocator(range(len(ERROR_TYPES))))
    ax.xaxis.set_major_formatter(FixedFormatter(ERROR_TYPES))
    ax.tick_params(axis="x", length=0, pad=42, labelsize=ds.LABEL_PT, labelcolor=ds.TEXT)
    ds.log_axis(ax.yaxis, lo, hi)
    ax.set_ylabel("Undetected error rate")
    fig.tight_layout(pad=1.2)
    finish(fig, "fig1_detection")


def fig2_by_size():
    rows = read_csv("by_size.csv")
    data = pooled(rows, "method", "packet_bytes")
    sizes = sorted({int(k[1]) for k in data})
    fig, ax = plt.subplots(figsize=(8.08, 5.6))
    ax.set_yscale("log")

    series, values = {}, []
    for i, m in enumerate(ds.METHODS):
        shift = size_dodge(i)
        pts = [(s * shift, *rate_or_bound(*data[m, str(s)])) for s in sizes]
        series[m] = pts
        values += [v for _, v, _ in pts]
    lo, hi = log_limits(values)
    ax.set_ylim(10.0 ** lo, 10.0 ** hi)
    for m, pts in series.items():
        draw_series(ax, m, [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts])

    packet_size_axis(ax)
    ds.log_axis(ax.yaxis, lo, hi)
    ax.set_ylabel("Undetected error rate")
    fig.tight_layout(pad=1.2)
    ds.spread_labels(ax, [(pts[-1][0], pts[-1][1], m, ds.METHOD_COLORS[m]) for m, pts in series.items()])
    fig.tight_layout(pad=1.2)
    finish(fig, "fig2_by_size")


def packet_size_axis(ax, pad=1.12):
    ax.set_xscale("log")
    ax.set_xlim(64 / pad, 1500 * pad)
    ax.set_xticks(PACKET_SIZES, [str(s) for s in PACKET_SIZES])
    ax.xaxis.set_minor_locator(NullLocator())
    labels = ax.get_xticklabels()
    labels[-2].set_horizontalalignment("right")
    labels[-1].set_horizontalalignment("left")
    ax.set_xlabel("Packet size (bytes)")


def size_dodge(i: int) -> float:
    return 10 ** ds.dodge(i, len(ds.METHODS), 0.02)


def draw_series(ax, method, xs, ys, zeros, zorder=3, markersize=ds.MARKER_PT, clip=True):
    color, marker = ds.METHOD_COLORS[method], ds.METHOD_MARKERS[method]
    z = zorder + {"CRC-32": 1, "Internet checksum": 0.6}.get(method, 0)
    ax.plot(xs, ys, color=color, marker="none", zorder=z)
    for x, y, zero in zip(xs, ys, zeros):
        if zero:
            ax.plot([x], [y], marker=marker, color=color, markerfacecolor=ds.BACKGROUND,
                    markeredgecolor=color, markeredgewidth=2.0, markersize=markersize, zorder=z + 0.5,
                    clip_on=clip)
        else:
            ax.plot([x], [y], marker=marker, color=color, markersize=markersize, zorder=z + 0.5, clip_on=clip)


def fig3_by_burst():
    rows = read_csv("by_burst.csv")
    for r in rows:
        b = int(r["burst_bits"])
        r["bin"] = (b - 1) // BURST_BIN
    data = pooled(rows, "method", "bin")
    bins = sorted({k[1] for k in data})
    max_bits = max(int(r["burst_bits"]) for r in rows)
    fig, ax = plt.subplots(figsize=(8.08, 5.6))
    ax.set_yscale("log")

    dodge = {m: ds.dodge(i, len(ds.METHODS), BURST_BIN * 0.09) for i, m in enumerate(ds.METHODS)}
    series, values = {}, []
    for m in ds.METHODS:
        pts = [((b + 0.5) * BURST_BIN + 0.5 + dodge[m], *rate_or_bound(*data[m, b])) for b in bins]
        series[m] = pts
        values += [v for _, v, _ in pts]
    lo, hi = log_limits(values, pad=0.6)
    ax.set_ylim(10.0 ** lo, 10.0 ** hi)
    ax.set_xlim(0, max_bits + 1)
    for m, pts in series.items():
        draw_series(ax, m, [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts])

    ax.axvline(32.5, color=ds.ACCENT, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
    ax.annotate("32 bits", xy=(32.5, 1), xycoords=("data", "axes fraction"), xytext=(6, -4),
                textcoords="offset points", ha="left", va="top", fontsize=ds.NOTE_PT,
                style="italic", color=ds.ACCENT)
    ax.xaxis.set_major_locator(MultipleLocator(BURST_BIN))
    ds.log_axis(ax.yaxis, lo, hi)
    ax.set_xlabel(f"Burst length (bits, {BURST_BIN}-bit bins)")
    ax.set_ylabel("Undetected error rate")
    fig.tight_layout(pad=1.2)
    ds.spread_labels(ax, [(pts[-1][0], pts[-1][1], m, ds.METHOD_COLORS[m]) for m, pts in series.items()])
    fig.tight_layout(pad=1.2)
    finish(fig, "fig3_by_burst")


def fig4_speed():
    det_rows = read_csv("detection.csv")
    t_rows = read_csv("timing.csv")
    data = pooled(det_rows, "method", "error_type")
    speed = {r["method"]: float(r["mb_per_s"]) for r in t_rows}
    fig, ax = plt.subplots(figsize=(7.2, 6.8))
    ax.set_yscale("log")

    points = {}
    for m in ds.METHODS:
        per_type = [data[m, e] for e in ERROR_TYPES if (m, e) in data]
        if all(u == 0 for _, u in per_type):
            points[m] = (speed[m], sum(3 / t for t, _ in per_type) / len(per_type), True)
        else:
            points[m] = (speed[m], sum(u / t for t, u in per_type) / len(per_type), False)

    lo, hi = log_limits([p[1] for p in points.values()], pad=0.5)
    ax.set_ylim(10.0 ** lo, 10.0 ** hi)
    xs = [p[0] for p in points.values()]
    span = max(xs) - min(xs)
    ax.set_xlim(min(xs) - span * 0.35, max(xs) + span * 0.9)
    for m, (x, y, zero) in points.items():
        color = ds.METHOD_COLORS[m]
        face = ds.BACKGROUND if zero else color
        edge = color if zero else ds.BACKGROUND
        ax.plot([x], [y], marker=ds.METHOD_MARKERS[m], markersize=FIG4_MARKER_PT, markerfacecolor=face,
                markeredgecolor=edge, markeredgewidth=2.2 if zero else 1.5, linestyle="none", zorder=3)
        label = f"{m}\n(0 observed)" if zero else m
        ax.annotate(label, xy=(x, y), xytext=(16, 0), textcoords="offset points", ha="left", va="center",
                    fontsize=ds.SERIES_LABEL_PT, color=color, linespacing=1.1)

    ds.log_axis(ax.yaxis, lo, hi)
    ax.set_xlabel("Throughput (MB/s)")
    ax.set_ylabel("Mean undetected error rate")
    fig.tight_layout(pad=1.2)
    finish(fig, "fig4_speed")


def fig5_throughput_by_size():
    rows = read_csv("timing_by_size.csv")
    speed = {(r["method"], int(r["packet_bytes"])): float(r["mb_per_s"]) for r in rows}
    sizes = sorted({s for _, s in speed})
    fig, ax = plt.subplots(figsize=(7.2, 6.8))

    series = {}
    for i, m in enumerate(ds.METHODS):
        series[m] = [(s * size_dodge(i), speed[m, s]) for s in sizes]
        draw_series(ax, m, [x for x, _ in series[m]], [y for _, y in series[m]], [False] * len(sizes),
                    markersize=FIG4_MARKER_PT, clip=False)

    packet_size_axis(ax, pad=1.18)
    top = max(speed.values())
    ax.set_ylim(0, top * 1.15)
    ax.set_ylabel("Throughput (MB/s)")
    fig.tight_layout(pad=1.2)
    wrapped = {"Internet checksum": "Internet\nchecksum"}  # keeps the end labels narrow on this canvas
    ds.spread_labels(ax, [(pts[-1][0], pts[-1][1], wrapped.get(m, m), ds.METHOD_COLORS[m])
                          for m, pts in series.items()], min_gap_pt=38, dx_pt=16)
    fig.tight_layout(pad=1.2)
    finish(fig, "fig5_throughput_by_size")


def main():
    ds.apply_deck_style()
    fig1_detection()
    fig2_by_size()
    fig3_by_burst()
    fig4_speed()
    fig5_throughput_by_size()


if __name__ == "__main__":
    main()
