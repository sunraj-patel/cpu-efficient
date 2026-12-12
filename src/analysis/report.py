"""Build summary tables, statistics and figures from raw logs in results/raw/.
Every number in the manuscript is produced here:  python -m src.analysis.report
Outputs: results/summary.csv, results/tables/*.csv|tex, results/figs/*.pdf
"""
import glob
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from src.analysis.metrics import summarize

OUT = "results"
LAB_ORDER = ["sync", "fixed8", "fixed16", "fixed32", "batch", "rr", "ll", "slo"]
NICE = {"sync": "Sync FIFO", "fixed8": "Fixed L=8", "fixed16": "Fixed L=16", "fixed32": "Fixed L=32",
        "batch": "Batching", "rr": "Round-robin", "ll": "Least-loaded", "slo": "SLO-aware (ours)"}
COL = {"sync": "#7f7f7f", "fixed8": "#9ecae1", "fixed16": "#4292c6", "fixed32": "#08519c", "batch": "#a1d99b",
       "rr": "#fdae6b", "ll": "#e6550d", "slo": "#d62728"}
ABL = {"slo": "Full mechanism", "slo_fifo": "FIFO instead of EDF", "slo_nopred": "No cost model", "slo_noise1.0": "Predictor noise 1.0",
       "slo_noise0.5": "Predictor noise 0.5", "slo_noadapt": "No adaptive alpha", "slo_noadm": "No admission test",
       "slo_nothreads": "No thread budgeting", "slo_oracle": "Oracle predictor", "fixed16": "Fixed L=16"}
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 150,
                     "axes.spines.top": False, "axes.spines.right": False})


def load_all():
    rows = []
    for f in glob.glob("results/raw/E*/*.json"):
        exp = f.split("/")[2]
        d = json.load(open(f))
        lab = d.get("label") or re.match(r"(.+?)_(sync|fixed|batch|rr|ll|slo[a-z_]*)_L", os.path.basename(f)).group(1)
        s = summarize(d)
        from src.exp.suite import qc_ratio
        s.update(qc_ratio=qc_ratio(f), exp=exp, label=lab, cores=d["cores"], burst=d["wl"].get("burst", 1), file=f)
        rows.append(s)
    df = pd.DataFrame(rows)
    df = df[df.get('qc_ratio', 1.0) <= 1.6] if 'qc_ratio' in df else df
    os.makedirs(OUT, exist_ok=True)
    df.to_csv(f"{OUT}/summary.csv", index=False)
    return df


def ci95(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 2:
        return (np.nan, np.nan)
    m, se = x.mean(), stats.sem(x)
    h = se * stats.t.ppf(0.975, len(x) - 1)
    return m - h, m + h


def agg(df, keys, metrics):
    g = df.groupby(keys)
    out = g[metrics].mean()
    for m in metrics:
        out[m + "_lo"] = g[m].apply(lambda x: ci95(x)[0])
        out[m + "_hi"] = g[m].apply(lambda x: ci95(x)[1])
    out["n"] = g.size()
    return out.reset_index()


def paired_test(df, a, b, metric, by):
    """Paired across repetitions (same trace seed). Returns mean diff, p (Wilcoxon exact), Cohen d_z."""
    res = []
    for k, g in df.groupby(by):
        x = g[g.label == a].sort_values("rep")[metric].values
        y = g[g.label == b].sort_values("rep")[metric].values
        n = min(len(x), len(y))
        if n < 3:
            continue
        x, y = x[:n], y[:n]
        d = x - y
        p = stats.wilcoxon(x, y).pvalue if np.any(d != 0) else 1.0
        dz = d.mean() / d.std(ddof=1) if d.std(ddof=1) > 0 else np.nan
        res.append(dict(group=k, A=a, B=b, metric=metric, mean_diff=d.mean(), p_wilcoxon=p, d_z=dz, n=n))
    return pd.DataFrame(res)


def fig_load_sweep(df):
    e = df[(df.exp == "E1")]
    if e.empty:
        return
    a = agg(e, ["label", "rate"], ["goodput_rps", "p99_ms", "p95_ms", "good_frac", "reject_frac", "req_per_cpu_s"])
    fig, ax = plt.subplots(1, 4, figsize=(11, 2.8))
    for lab in LAB_ORDER:
        s = a[a.label == lab].sort_values("rate")
        if s.empty:
            continue
        for i, (m, t) in enumerate([("goodput_rps", "SLO goodput (req/s)"), ("p99_ms", "P99 latency, served (ms)"),
                                    ("good_frac", "Fraction meeting SLO"), ("reject_frac", "Rejected fraction")]):
            ax[i].errorbar(s.rate, s[m], yerr=[s[m] - s[m + "_lo"], s[m + "_hi"] - s[m]], marker="o", ms=3,
                           lw=1.2, capsize=2, label=NICE[lab], color=COL[lab])
            ax[i].set_xlabel("Offered load (req/s)")
            ax[i].set_title(t, fontsize=9)
    ax[1].set_yscale("log")
    ax[0].set_ylim(bottom=0)
    ax[2].set_ylim(0, 1.02)
    ax[3].set_ylim(bottom=0)
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=8, fontsize=7, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    os.makedirs(f"{OUT}/figs", exist_ok=True)
    fig.savefig(f"{OUT}/figs/fig_load_sweep.pdf")
    plt.close(fig)


def fig_burst(df):
    e = df[df.exp == "E2"]
    if e.empty:
        return
    a = agg(e, ["label", "burst"], ["goodput_rps", "good_frac", "p99_ms"])
    fig, ax = plt.subplots(1, 3, figsize=(8.5, 2.8))
    for lab in LAB_ORDER:
        s = a[a.label == lab].sort_values("burst")
        for i, (m, t) in enumerate([("good_frac", "Fraction meeting SLO"), ("goodput_rps", "SLO goodput (req/s)"),
                                    ("p99_ms", "P99 latency, served (ms)")]):
            ax[i].errorbar(s.burst, s[m], yerr=[s[m] - s[m + "_lo"], s[m + "_hi"] - s[m]], marker="o", ms=3,
                           capsize=2, color=COL[lab], label=NICE[lab])
            ax[i].set_xscale("log", base=2)
            ax[i].set_xlabel("Burstiness (high/low rate ratio)")
            ax[i].set_title(t, fontsize=9)
    ax[2].set_yscale("log")
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=8, fontsize=6.5, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(f"{OUT}/figs/fig_burst.pdf")
    plt.close(fig)


def fig_ablation(df):
    e = df[df.exp == "E3"]
    if e.empty:
        return
    a = agg(e, ["label"], ["good_frac", "goodput_rps", "p99_ms", "reject_frac", "late_frac"]).sort_values("good_frac")
    fig, ax = plt.subplots(1, 2, figsize=(8, 3))
    y = np.arange(len(a))
    a = a.assign(label=a.label.map(ABL).fillna(a.label))
    ax[0].barh(y, a.good_frac, xerr=[a.good_frac - a.good_frac_lo, a.good_frac_hi - a.good_frac], color="#4292c6")
    ax[0].set_yticks(y, a.label)
    ax[0].set_xlabel("Fraction meeting SLO")
    ax[1].barh(y, a.p99_ms, xerr=[a.p99_ms - a.p99_ms_lo, a.p99_ms_hi - a.p99_ms], color="#fdae6b")
    ax[1].set_yticks(y, a.label)
    ax[1].set_xlabel("P99 latency of served requests (ms)")
    fig.tight_layout()
    fig.savefig(f"{OUT}/figs/fig_ablation.pdf")
    plt.close(fig)


def fig_latency_ecdf(df):
    e = df[(df.exp == "E2") & (df.burst == 4) & (df.rep == 0)]
    if e.empty:
        return
    fig, ax = plt.subplots(figsize=(4.2, 3))
    for lab in LAB_ORDER:
        f = e[e.label == lab].file
        if f.empty:
            continue
        d = json.load(open(f.iloc[0]))
        lat = np.sort([r[6] for r in d["client"] if r[7] == 200])
        ax.plot(lat, np.arange(1, len(lat) + 1) / len(d["client"]), color=COL[lab], label=NICE[lab], lw=1.2)
    ax.set_xscale("log")
    ax.set_xlabel("Latency (ms)")
    ax.set_ylabel("Cumulative fraction of offered requests")
    ax.legend(fontsize=6, frameon=False)
    fig.tight_layout()
    fig.savefig(f"{OUT}/figs/fig_latency_ecdf.pdf")
    plt.close(fig)


def fig_resources(df):
    e = df[(df.exp == "E2") & (df.burst == 4) & (df.rep == 0)]
    if e.empty:
        return
    fig, ax = plt.subplots(1, 2, figsize=(8, 2.8))
    for lab in ["sync", "fixed16", "slo"]:
        f = e[e.label == lab].file
        if f.empty:
            continue
        r = np.array(json.load(open(f.iloc[0]))["server"]["resources"])
        t = r[:, 0] - r[0, 0]
        ax[0].plot(t, r[:, 1], color=COL[lab], label=NICE[lab])
        ax[1].plot(t, r[:, 3] / 2**20, color=COL[lab], label=NICE[lab])
    ax[0].set_ylabel("System CPU utilisation (%)")
    ax[1].set_ylabel("Server RSS incl. workers (MB)")
    for x in ax:
        x.set_xlabel("Time (s)")
    ax[0].legend(fontsize=6, frameon=False)
    fig.tight_layout()
    fig.savefig(f"{OUT}/figs/fig_resources.pdf")
    plt.close(fig)


def fig_efficiency(df):
    e = df[df.exp == "E1"]
    if e.empty:
        return
    a = agg(e, ["label", "rate"], ["req_per_cpu_s", "cpu_s_per_req"])
    s = a[a.rate == a.rate.max()]
    fig, ax = plt.subplots(figsize=(4.2, 2.8))
    labs = [l for l in LAB_ORDER if l in set(s.label)]
    v = s.set_index("label").loc[labs]
    ax.bar(range(len(labs)), v.req_per_cpu_s, yerr=[v.req_per_cpu_s - v.req_per_cpu_s_lo, v.req_per_cpu_s_hi - v.req_per_cpu_s],
           color=[COL[l] for l in labs])
    ax.set_xticks(range(len(labs)), [NICE[l] for l in labs], rotation=40, ha="right", fontsize=7)
    ax.set_ylabel("Successful req per CPU-second")
    fig.tight_layout()
    fig.savefig(f"{OUT}/figs/fig_efficiency.pdf")
    plt.close(fig)


def tables(df):
    os.makedirs(f"{OUT}/tables", exist_ok=True)
    M = ["goodput_rps", "good_frac", "reject_frac", "late_frac", "p50_ms", "p95_ms", "p99_ms",
         "cpu_s_per_req", "req_per_cpu_s", "rss_mb_peak", "ctrl_us_per_req"]
    for exp in ("E1", "E2", "E3", "E4", "E5", "E6"):
        e = df[df.exp == exp]
        if e.empty:
            continue
        keys = ["label"] + {"E1": ["rate"], "E2": ["burst"], "E3": [], "E4": ["cores", "rate"], "E5": ["rate", "burst"], "E6": []}[exp]
        a = agg(e, keys, [m for m in M if m in e.columns])
        a.to_csv(f"{OUT}/tables/{exp}_main.csv", index=False)
    tests = []
    for exp, by in (("E1", ["rate"]), ("E2", ["burst"]), ("E4", ["cores"]), ("E5", ["rate", "burst"])):
        e = df[df.exp == exp]
        if e.empty:
            continue
        for b in ("sync", "fixed8", "fixed16", "fixed32", "ll"):
            for m in ("good_frac", "goodput_rps", "p99_ms"):
                t = paired_test(e, "slo", b, m, by)
                t["exp"] = exp
                tests.append(t)
    for exp, by in (("E3", ["g"]), ("E6", ["rate", "burst"])):
        e = df[df.exp == exp].assign(g=0)
        if e.empty:
            continue
        for b in e.label.unique():
            if b != "slo":
                t = paired_test(e, "slo", b, "good_frac", by)
                t["exp"] = exp
                tests.append(t)
    if tests:
        pd.concat(tests).to_csv(f"{OUT}/tables/paired_tests.csv", index=False)


if __name__ == "__main__":
    df = load_all()
    print(len(df), "runs")
    tables(df)
    for f in (fig_load_sweep, fig_burst, fig_ablation, fig_latency_ecdf, fig_resources, fig_efficiency):
        f(df)
