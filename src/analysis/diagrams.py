"""Architecture diagram (matplotlib, no external tools). Drawn at print size: include at scale 1
(full text width, about 7 in). Matches src/serve/engine.py preset "sjf_predexp"."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = sys.argv[1] if len(sys.argv) > 1 else "results/figs"
BLUE, AMBER, GREEN, PURPLE, GREY, RED = (("#e8f1fa", "#2b6cb0"), ("#fdf3dc", "#b7791f"), ("#e6f4ea", "#2f855a"),
                                         ("#ede7f6", "#6b46c1"), ("#f2f2f2", "#555555"), ("#fde9e7", "#c0392b"))


def box(ax, x, y, w, h, text, col):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc=col[0], ec=col[1], lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8, linespacing=1.35)


def arrow(ax, *pts):
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#333", lw=1, solid_capstyle="butt")
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>", color="#333", lw=1, shrinkA=0, shrinkB=0))


def label(ax, x, y, text, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=7.5, color="#333", linespacing=1.3)


def architecture():
    os.makedirs(OUT, exist_ok=True)
    fig = plt.figure(figsize=(7.0, 2.6))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 7.0); ax.set_ylim(0, 2.6); ax.axis("off")   # data units are inches
    y, h = 1.25, 0.68
    mid = y + h / 2
    box(ax, 0.05, y, 1.10, h, "Load\ngenerator\n(open loop)", GREY)
    box(ax, 1.45, y, 1.05, h, "HTTP\nfront end", BLUE)
    box(ax, 2.80, y, 1.20, h, "Queue ordered\nby predicted\nservice time", AMBER)
    box(ax, 4.35, y, 1.10, h, "Expiry check\nat dispatch", RED)
    box(ax, 5.95, y, 1.00, h, "C worker\nprocesses\n(1 thread)", PURPLE)
    box(ax, 3.55, 0.15, 1.75, 0.55, "Cost model per model:\nservice time vs. input size", GREEN)
    arrow(ax, (1.15, mid), (1.45, mid))
    arrow(ax, (2.50, mid), (2.80, mid))
    arrow(ax, (4.00, mid), (4.35, mid))
    arrow(ax, (5.45, mid), (5.95, mid))
    label(ax, 5.70, mid + 0.17, "run")
    arrow(ax, (4.90, y + h), (4.90, 2.12), (2.20, 2.12), (2.20, y + h))
    label(ax, 3.55, 2.00, "predicted to miss: drop, 504")
    arrow(ax, (6.45, y + h), (6.45, 2.32), (1.75, 2.32), (1.75, y + h))
    label(ax, 3.55, 2.45, "result, reply 200")
    arrow(ax, (4.90, 0.70), (4.90, y))
    label(ax, 4.98, 0.97, "predicted time", ha="left")
    arrow(ax, (3.85, 0.70), (3.85, 0.98), (3.40, 0.98), (3.40, y))
    arrow(ax, (6.45, y), (6.45, 0.42), (5.30, 0.42))
    label(ax, 5.87, 0.27, "measured time")
    fig.savefig(f"{OUT}/fig_architecture.pdf")
    fig.savefig(f"{OUT}/fig_architecture.png", dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    architecture()
