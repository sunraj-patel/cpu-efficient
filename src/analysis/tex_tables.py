"""LaTeX tables for the manuscript, generated from results/*.csv and models/*.json."""
import json
import os
import pandas as pd

TEX_OUT = os.environ.get("CE_TEX_OUT", "paper/tables")

N = {"sync": "Sync FIFO", "fixed8": "Fixed $L{=}8$", "fixed16": "Fixed $L{=}16$", "fixed32": "Fixed $L{=}32$",
     "batch": "Batching", "rr": "Round-robin", "ll": "Least-loaded", "slo": "SLO-aware",
     "slo_nopred": "no cost model (mean service time)", "slo_fifo": "FIFO instead of EDF",
     "slo_nothreads": "no thread budgeting", "slo_noadm": "no admission test", "slo_noadapt": "no adaptive $\\alpha$",
     "slo_oracle": "oracle predictor (offline profile)", "slo_noise0.5": "predictor noise $\\sigma{=}0.5$",
     "slo_noise1.0": "predictor noise $\\sigma{=}1.0$"}


def ci(r, m, d=2, scale=1.0):
    return f"{r[m] * scale:.{d}f} [{r[m + '_lo'] * scale:.{d}f}, {r[m + '_hi'] * scale:.{d}f}]"


def write(name, body):
    open(f"{TEX_OUT}/{name}.tex", "w").write(body)


def tab_e5():
    a = pd.read_csv("results/tables/E5_main.csv")
    rows = []
    for (rate, burst), g in a.groupby(["rate", "burst"]):
        wl = f"Poisson, {rate:.0f} req/s" if burst == 1 else f"MMPP ($\\times$4), {rate:.0f} req/s"
        for lab in ("sync", "fixed8", "fixed16", "slo"):
            r = g[g.label == lab].iloc[0]
            rows.append(f"{wl} & {N[lab]} & {ci(r, 'good_frac', 3)} & {ci(r, 'goodput_rps', 0)} & {r.reject_frac:.3f} & {r.p99_ms:.0f} \\\\")
        rows.append("\\midrule")
    write("e5", "\\begin{tabular}{llllrr}\\toprule Workload & Policy & SLO-met fraction [95\\% CI] & Goodput req/s [95\\% CI] & Rejected & P99 served (ms) \\\\\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\\end{tabular}")


def tab_e3():
    a = pd.read_csv("results/tables/E3_main.csv").set_index("label")
    t = pd.read_csv("results/tables/paired_tests.csv")
    t = t[(t.exp == "E3")].set_index("B")
    order = ["slo", "slo_fifo", "slo_nopred", "slo_noise1.0", "slo_noise0.5", "slo_noadapt", "slo_noadm", "slo_nothreads", "slo_oracle", "fixed16"]
    rows = []
    for l in order:
        r = a.loc[l]
        d = "--" if l == "slo" else f"{-t.loc[l, 'mean_diff']:+.3f} ($p{{=}}{t.loc[l, 'p_wilcoxon']:.3f}$)"
        rows.append(f"{N[l] if l != 'slo' else 'Full mechanism'} & {ci(r, 'good_frac', 3)} & {r.reject_frac:.3f} & {r.late_frac:.3f} & {r.p99_ms:.0f} & {r.rss_mb_peak:.0f} & {d} \\\\")
    write("e3", "\\begin{tabular}{lllrrrl}\\toprule Variant & SLO-met fraction [95\\% CI] & Rejected & Late & P99 (ms) & Peak RSS (MB) & Change vs.\\ full (paired) \\\\\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}")


def tab_e1():
    a = pd.read_csv("results/tables/E1_main.csv")
    rows = []
    rates = sorted(a.rate.unique())
    for rate in rates[1:]:
        g = a[a.rate == rate]
        for lab in ("sync", "fixed8", "fixed16", "fixed32", "batch", "rr", "ll", "slo"):
            r = g[g.label == lab].iloc[0]
            rows.append(f"{rate:.0f} & {N[lab]} & {r.good_frac:.3f} & {r.goodput_rps:.0f} & {r.reject_frac:.3f} & {r.p99_ms:.0f} & {r.req_per_cpu_s:.0f} \\\\")
        rows.append("\\midrule")
    write("e1", "\\begin{tabular}{rlrrrrr}\\toprule Offered (req/s) & Policy & SLO-met & Goodput & Rejected & P99 (ms) & Req/CPU-s \\\\\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\\end{tabular}")


def tab_e6():
    a = pd.read_csv("results/tables/E6_main.csv").sort_values("good_frac")
    t = pd.read_csv("results/tables/paired_tests.csv")
    t = t[t.exp == "E6"]
    wls = sorted(set(t.group), key=lambda g: eval(g)[1])
    N6 = dict(N, fixed2="Fixed $L{=}2$", fixed3="Fixed $L{=}3$", fixed4="Fixed $L{=}4$", fixed6="Fixed $L{=}6$",
              fifo_drop="FIFO + drop expired", fixed8_drop="Fixed $L{=}8$ + drop expired", edf_drop="EDF + drop expired",
              edf_predexp="EDF + predicted expiry only")
    rows = []
    for _, r in a.iterrows():
        l = r.label
        cells = []
        for w in wls:
            x = t[(t.B == l) & (t.group == w)]
            cells.append("--" if l == "slo" or x.empty else f"{x.iloc[0].mean_diff:+.3f} ($p{{=}}{x.iloc[0].p_wilcoxon:.3f}$)")
        rows.append(f"{N6.get(l, l) if l != 'slo' else 'Full mechanism'} & {ci(r, 'good_frac', 3)} & {r.reject_frac:.3f} & {r.late_frac:.3f} & {r.p99_ms:.0f} & " + " & ".join(cells) + " \\\\")
    write("e6", "\\begin{tabular}{lllrrll}\\toprule Policy & SLO-met [95\\% CI, $n{=}16$] & Rejected & Late & P99 (ms) & Full minus policy, Poisson workload & Full minus policy, MMPP workload \\\\\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}")


def tab_models():
    man = {m["name"]: m for m in json.load(open("models/manifest.json"))["models"]}
    prof = json.load(open("models/profile.json"))
    rows = []
    for n, m in man.items():
        p = prof[n]["1"]; xs = sorted(map(int, p))
        lo, hi = p[str(xs[0])] * 1e3, p[str(xs[-1])] * 1e3
        s2 = prof[n]["4"][str(xs[-1])] * 1e3
        rows.append(f"\\texttt{{{n.replace('_', chr(92) + '_')}}} & {m['family'].replace('_', ' ')} & {m['size_knob'].replace('_', ' ')} {m['size_min']}--{m['size_max']} & {lo:.2f}--{hi:.2f} & {hi / s2:.1f}$\\times$ & {m['size_mb']:.1f} \\\\")
    write("models", "\\begin{tabular}{lllrrr}\\toprule Model & Family & Size knob & 1-thread latency (ms) & 4-thread speed-up at max & File (MB) \\\\\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}")


def tab_overhead():
    d = pd.read_csv("results/summary.csv")
    g = d.groupby("label")
    rows = []
    for l in ("sync", "fixed16", "slo", "slo_oracle"):
        x = g.get_group(l)
        rows.append(f"{N[l]} & {x.ctrl_us_per_req.mean():.1f} & {x.rss_mb_peak.mean():.0f} & {x.client_lag_p99_ms.median():.1f} \\\\")
    write("overhead", "\\begin{tabular}{lrrr}\\toprule Policy & Controller time ($\\mu$s/req) & Peak RSS (MB) & Median client send-lag P99 (ms) \\\\\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\\end{tabular}")


if __name__ == "__main__":
    for f in (tab_e5, tab_e3, tab_e1, tab_e6, tab_models, tab_overhead):
        f()
