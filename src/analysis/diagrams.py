"""System architecture and control-loop diagrams (matplotlib, no external tools)."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

os.makedirs("results/figs", exist_ok=True)


def box(ax, x, y, w, h, text, fc="#e8f1fa", ec="#2b6cb0", fs=8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)


def arrow(ax, a, b, text="", dy=0.12):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, lw=1.1, color="#333"))
    if text:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, text, ha="center", fontsize=6.5, color="#444")


def architecture():
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.2); ax.axis("off")
    box(ax, 0.0, 1.6, 1.6, 1.0, "Open-loop load\ngenerator\n(Poisson / MMPP)", fc="#f2f2f2", ec="#555", fs=7)
    box(ax, 1.9, 1.6, 1.7, 1.0, "HTTP front end\n(aiohttp)\nmodel, size, deadline", fs=6.5)
    box(ax, 3.7, 2.7, 2.9, 1.1, "Admission control\npredicted finish <= deadline?\nreject early (HTTP 429)", fc="#fde9e7", ec="#c0392b", fs=7)
    box(ax, 3.9, 1.2, 2.3, 1.1, "EDF queue +\ncore-token dispatcher\n(threads per job)", fc="#fdf3dc", ec="#b7791f", fs=7)
    box(ax, 4.0, 0.0, 2.0, 0.8, "Cost predictor\n(per model, threads; EW least squares)", fc="#e6f4ea", ec="#2f855a", fs=7)
    for i in range(3):
        box(ax, 6.7 + 0.5 * i, 2.0 - 0.45 * i, 1.5, 0.8, f"Worker {i + 1}" if i < 2 else "Worker C\n(ORT, t=1,2,4)", fc="#ede7f6", ec="#6b46c1", fs=7)
    box(ax, 8.5, 0.0, 1.4, 0.8, "Metrics\n/metrics, /dump", fc="#f2f2f2", ec="#555", fs=7)
    arrow(ax, (1.5, 2.1), (2.0, 2.1))
    arrow(ax, (3.5, 2.4), (3.7, 3.0))
    arrow(ax, (5.0, 2.7), (5.0, 2.3), "admit")
    arrow(ax, (6.0, 1.7), (6.7, 1.9))
    arrow(ax, (5.0, 0.8), (5.0, 1.2), "predict")
    arrow(ax, (7.4, 1.0), (6.0, 0.4), "service time")
    arrow(ax, (2.75, 1.6), (2.75, 1.0), "")
    ax.text(2.75, 0.7, "responses\n200 / 429 / 504", fontsize=6.5, ha="center")
    fig.savefig("results/figs/fig_architecture.pdf", bbox_inches="tight")
    plt.close(fig)


def control():
    fig, ax = plt.subplots(figsize=(8.5, 3.0))
    ax.set_xlim(0, 10); ax.set_ylim(0, 3); ax.axis("off")
    box(ax, 0.05, 1.0, 1.8, 1.0, "Request\n(model m, size s,\ndeadline d)", fs=7)
    box(ax, 2.35, 1.0, 2.3, 1.0, "Estimate W:\nbacklog work with\ndeadline <= d, divided by C", fc="#fdf3dc", ec="#b7791f", fs=7)
    box(ax, 5.15, 1.0, 2.3, 1.0, "Admit iff\nnow + alpha*W\n+ p95(m,s) <= d", fc="#fde9e7", ec="#c0392b", fs=7)
    box(ax, 8.05, 1.0, 1.85, 1.0, "EDF queue;\ndispatch to free\ncore tokens", fc="#e6f4ea", ec="#2f855a", fs=7)
    box(ax, 3.4, 2.3, 4.2, 0.7, "Windowed AIMD on alpha:\nmiss rate > eps: alpha *= 1+b, else alpha *= 1-g", fc="#ede7f6", ec="#6b46c1", fs=6.5)
    for a, b in (((1.85, 1.5), (2.35, 1.5)), ((4.65, 1.5), (5.15, 1.5)), ((7.45, 1.5), (8.05, 1.5))):
        arrow(ax, a, b)
    arrow(ax, (9.0, 2.0), (7.6, 2.65), "outcomes")
    arrow(ax, (6.3, 2.3), (6.3, 2.0), "alpha")
    arrow(ax, (9.0, 1.0), (9.0, 0.3))
    ax.text(9.0, 0.1, "service times -> predictor", ha="center", fontsize=6.5)
    fig.savefig("results/figs/fig_control.pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    control()
