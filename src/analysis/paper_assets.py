"""Figures and tables of the manuscript, from results/e7 and results/e8 (see e7.py, e7_starve.py).
Usage: python3 -m src.analysis.paper_assets [submission_dir]"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

D = sys.argv[1] if len(sys.argv) > 1 else "submission_fgcs"
MODELS = ["logreg_tab", "lgbm_tab", "xgb_tab", "rf_pipe", "mlp", "cnn", "tiny_bert"]
NAME = {"sjf_predexp": "SJF + drop", "edf_predexp": "EDF + drop", "fifo_predexp": "FIFO + drop",
        "slo": "EDF + admission (full)", "fixed6": "Fixed $L{=}6$", "fixed8": "Fixed $L{=}8$",
        "edf_drop": "EDF, drop expired", "sync": "Sync FIFO"}
STYLE = {"sjf_predexp": ("#c0392b", "-", "o"), "edf_predexp": ("#2b6cb0", "-", "s"), "slo": ("#6b46c1", "--", "v"),
         "fifo_predexp": ("#b7791f", "-.", "^"), "fixed8": ("#555555", ":", "D")}
WL = {"poisson": "Poisson, 1430 req/s", "mmpp": "Bursty (4:1), 1001 req/s"}
plt.rcParams.update({"font.size": 8, "axes.grid": True, "grid.alpha": 0.3, "legend.frameon": False,
                     "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})

runs = pd.read_csv("results/e7/runs.csv")
e8 = pd.read_csv("results/e8/runs.csv")
starve = pd.read_csv("results/e7/starve.csv")


def half(x):
    return stats.t.ppf(0.975, len(x) - 1) * stats.sem(x)


def fig_floor():
    fig, ax = plt.subplots(2, 2, figsize=(7.0, 4.2), sharex=True, sharey="row")
    for j, wl in enumerate(WL):
        for i, (m, ylab) in enumerate((("all", "SLO-met, all requests"), ("macro", "SLO-met, mean over models"))):
            for lab, (c, ls, mk) in STYLE.items():
                g = runs[(runs.wl == wl) & (runs.label == lab)].groupby("floor")[m]
                ax[i, j].errorbar(range(4), g.mean(), yerr=g.apply(half), color=c, ls=ls, marker=mk, ms=4,
                                  capsize=2, lw=1.2, label=NAME[lab])
            ax[i, j].set_xticks(range(4), ["4", "8", "16", "32"])
            if j == 0:
                ax[i, j].set_ylabel(ylab)
        ax[0, j].set_title(WL[wl], fontsize=8.5)
        ax[1, j].set_xlabel("Deadline floor (ms)")
    h, l = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(f"{D}/figs/fig_floor.pdf")
    plt.close(fig)


def fig_cost():
    s = starve[starve.group == "decile"].copy()
    s["key"] = s.key.astype(int)
    fig, ax = plt.subplots(2, 2, figsize=(7.0, 3.9), sharex=True, sharey=True)
    for i, fl in enumerate((8, 32)):
        for j, wl in enumerate(WL):
            for lab in ("sjf_predexp", "edf_predexp", "fixed8"):
                c, ls, mk = STYLE[lab]
                g = s[(s.floor == fl) & (s.wl == wl) & (s.label == lab)].groupby("key").met.mean()
                ax[i, j].plot(g.index + 1, g, color=c, ls=ls, marker=mk, ms=4, lw=1.2, label=NAME[lab])
            ax[i, j].set_title(f"{WL[wl]}; floor {fl} ms", fontsize=8)
            ax[i, j].set_xticks(range(1, 11))
            ax[i, j].set_ylim(0, 1.04)
        ax[i, 0].set_ylabel("SLO-met fraction")
    for j in range(2):
        ax[1, j].set_xlabel("Predicted-cost decile (1 = cheapest)")
    h, l = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(f"{D}/figs/fig_cost.pdf")
    plt.close(fig)


def write(name, spec, head, rows):
    body = "\n".join(" & ".join(r) + r" \\" if r else r"\midrule" for r in rows)
    open(f"{D}/tables/{name}.tex", "w").write(
        f"\\begin{{tabular}}{{{spec}}}\\toprule\n{head} \\\\\\midrule\n{body}\n\\bottomrule\\end{{tabular}}\n")


def tab_main():
    rows = []
    for lab in NAME:
        cells = [NAME[lab]]
        for wl in WL:
            s = runs[(runs.floor == 8) & (runs.wl == wl) & (runs.label == lab)]
            cells += [f"{s['all'].mean():.3f} $\\pm$ {half(s['all']):.3f}", f"{s.macro.mean():.3f}",
                      f"{s.p99_ms.mean():.0f}"]
        rows.append(cells)
    write("main", "lrrrrrr",
          " & \\multicolumn{3}{c}{Poisson, 1430 req/s} & \\multicolumn{3}{c}{Bursty, 1001 req/s} \\\\\n"
          "Policy & All (95\\% CI) & Models & P99 & All (95\\% CI) & Models & P99", rows)


def tab_models_met():
    rows = []
    for m in MODELS:
        cells = [f"\\texttt{{{m.replace('_', chr(92) + '_')}}}"]
        for wl in WL:
            for lab in ("sjf_predexp", "edf_predexp", "fixed8"):
                cells.append(f"{runs[(runs.floor == 8) & (runs.wl == wl) & (runs.label == lab)][m].mean():.3f}")
        rows.append(cells)
    write("per_model", "lrrrrrr",
          " & \\multicolumn{3}{c}{Poisson} & \\multicolumn{3}{c}{Bursty} \\\\\n"
          "Model & SJF & EDF & $L{=}8$ & SJF & EDF & $L{=}8$", rows)


def tab_e8():
    rows = []
    for fl in (8, 32):
        for rate in (572, 1001, 1430):
            cells = [str(fl), str(rate)]
            for lab in ("sjf_predexp", "edf_predexp", "slo", "fixed6", "fixed8", "sync"):
                s = e8[(e8.floor == fl) & (e8.wl == f"replay{rate}") & (e8.label == lab)]["all"]
                cells.append(f"{s.mean():.3f}")
            rows.append(cells)
        if fl == 8:
            rows.append([])
    write("e8", "rrrrrrrr", "Floor (ms) & req/s & SJF+drop & EDF+drop & Full & $L{=}6$ & $L{=}8$ & Sync", rows)


def tab_e10():
    r = pd.read_csv("results/e10/runs.csv")
    s = pd.read_csv("results/e10/starve.csv")
    s = s[(s.group == "decile") & (s.key.astype(str) == "9")]
    rows = []
    for lab, name in (("sjf_predexp", "SJF + drop"), ("sjf_noexp", "without dropping"),
                      ("sjf_model", "per-model mean cost")):
        cells = [name]
        for wl in WL:
            g = r[(r.wl == wl) & (r.label == lab)]
            top = s[(s.wl == wl) & (s.label == lab)].met.mean()
            p99 = g.p99_ms.mean()
            cells += [f"{g['all'].mean():.3f}", f"{g.macro.mean():.3f}", f"{top:.2f}",
                      f"{p99 / 1000:.1f}\\,s" if p99 > 1000 else f"{p99:.0f}\\,ms"]
        rows.append(cells)
    write("e10", "lrrrrrrrr",
          " & \\multicolumn{4}{c}{Poisson} & \\multicolumn{4}{c}{Bursty} \\\\\n"
          "Variant & All & Models & Top & P99 & All & Models & Top & P99", rows)


def tab_models():
    one = json.load(open("results/e7/profile_frozen.json"))
    four = json.load(open("results/e7/profile_4cpu.json"))
    man = {m["name"]: m for m in json.load(open("models/manifest.json"))["models"]}
    fam = {"logreg_tab": "linear (scikit-learn)", "lgbm_tab": "boosted trees (LightGBM)",
           "xgb_tab": "boosted trees (XGBoost)", "rf_pipe": "random forest (scikit-learn)",
           "mlp": "MLP (PyTorch)", "cnn": "CNN (PyTorch)", "tiny_bert": "small transformer (PyTorch)"}
    rows = []
    for m in MODELS:
        k = sorted(one[m]["1"], key=int)
        lo, hi = one[m]["1"][k[0]] * 1e3, one[m]["1"][k[-1]] * 1e3
        rows.append([f"\\texttt{{{m.replace('_', chr(92) + '_')}}}", fam[m],
                     ("tokens " if m == "tiny_bert" else "rows ") + f"{man[m]['size_min']}--{man[m]['size_max']}",
                     f"{lo:.2f}--{hi:.2f}", f"{one[m]['1'][k[-1]] / four[m]['4'][k[-1]]:.1f}$\\times$"])
    write("models", "lllrr", "Model & Family & Input size & 1-thread time (ms) & 4-thread speed-up", rows)


if __name__ == "__main__":
    fig_floor(); fig_cost(); tab_main(); tab_models_met(); tab_e8(); tab_e10(); tab_models()
