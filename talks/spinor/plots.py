"""Figures for the Spinor talk; recorded costs are read from their pinned log edition."""
import argparse
import hashlib
import json
from pathlib import Path
from recorded_costs import load_recorded_costs

HERE = Path(__file__).resolve().parent


def generate(output_dir, economics_dir=HERE / "edition"):
    ECO, OUT = Path(economics_dir), Path(output_dir)
    T, SM, SCv, sm_total, sc_total, provenance = load_recorded_costs(ECO)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    OUT.mkdir(parents=True, exist_ok=True)
    BG, FG, MUTED, GOLD, RUST = "#0a0b0d", "#ecece7", "#9da2ab", "#6c727d", "#a690ff"   # Atom Planetarium tokens; RUST = SMES accent
    plt.rcParams.update({"font.size": 14, "axes.edgecolor": MUTED, "axes.labelcolor": FG, "xtick.color": FG, "ytick.color": FG,
                         "figure.facecolor": BG, "axes.facecolor": BG, "axes.spines.top": False, "axes.spines.right": False, "font.family": "sans-serif", "font.sans-serif": ["Space Grotesk", "Helvetica Neue", "DejaVu Sans"], "text.color": FG, "grid.color": "#23262c"})
    raw = (ECO / "crossover.json").read_bytes()
    X = json.loads(raw)
    provenance["inputs"]["crossover.json"] = hashlib.sha256(raw).hexdigest()

    # 1. SMES TCO vs magnet factor, with supercap bands (central duty fc=0.2)
    fig, ax = plt.subplots(figsize=(9, 5.2))
    s = sorted((r["mf"], r["smes"]) for r in X["smes"] if r["fc"] == 0.2)
    ax.plot(*zip(*s), "o-", color=RUST, lw=2.5, label="REBCO SMES ($18/m tape)")
    for usd, c in ((12000, "#ecece7"), (18000, "#9da2ab"), (25000, "#6c727d")):
        v = next(q["sc"] for q in X["sc"] if q["fc"] == 0.2 and q["usd"] == usd and q["k"] == 1.5)
        ax.hlines(v, 0.9, 5.2, color=c, ls="--", lw=1.8); ax.text(5.3, v, f"supercap ${usd//1000}k/kWh", va="center", fontsize=12, color=c)
    ax.axvspan(15, 25, color=MUTED, alpha=0.15)
    ax.set_xlim(-0.2, 7.0); ax.set_xlabel("magnet factor (× bottom-up magnet cost)"); ax.set_ylabel("20-year cost ($M)")
    ax.text(0.08, s[0][1] - 0.35, "tape only", color=MUTED, fontsize=11)
    ax.set_title("Against $12k/kWh supercaps SMES loses even paying only for tape", fontsize=14, color=FG, loc="left")
    ax.text(1.0, max(v for _, v in s) - 0.5, "median built magnet: ~13×  (off chart)", color=MUTED, fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / "crossover.png", dpi=200); plt.close(fig)

    # 2. break-even map: SC price x k at fc=0.2
    U, K = X["sc_usd"], X["sc_k"]
    M = np.array([[next(b["mf_breakeven"] for b in X["breakeven"] if b["fc"] == 0.2 and b["usd"] == u and b["k"] == k) for u in U] for k in K])
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.imshow(np.clip(np.nan_to_num(M, posinf=6), 0, 6), cmap=matplotlib.colors.LinearSegmentedColormap.from_list("ap", ["#121316", "#a690ff"]), vmin=0, vmax=6, aspect="auto")
    for i in range(len(K)):
        for j in range(len(U)):
            v = M[i, j]; ax.text(j, i, "none" if v == 0 else ("> 5" if np.isinf(v) else f"{v:.1f}×"), ha="center", va="center", fontsize=14, color="#0a0b0d" if (np.isinf(v) or v > 3.5) else FG)
    ax.set_xticks(range(len(U)), [f"${u//1000}k" for u in U]); ax.set_yticks(range(len(K)), [f"k = {k}" for k in K])
    ax.set_xlabel("supercapacitor price ($/kWh)"); ax.set_title("break-even magnet factor (central duty)", loc="left", fontsize=14, color=FG)
    for s_ in ax.spines.values(): s_.set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "breakeven.png", dpi=200); plt.close(fig)

    # 3. measured traces (traces_20.log after audit 3, 20 yr, 5 %, rack caps off, lockstep): REBCO SMES at mf 0 and 1 vs supercap k 1.5, $M

    fig, ax = plt.subplots(figsize=(9, 4.6)); x = np.arange(len(T))
    ax.bar(x - 0.27, [t[1] for t in T], 0.27, color="#4b3f8f", label="SMES, tape only (mf 0)")
    ax.bar(x, [t[2] for t in T], 0.27, color=RUST, label="SMES, bottom-up magnet (mf 1)")
    ax.bar(x + 0.27, [t[3] for t in T], 0.27, color="#6c727d", label="supercapacitor")
    ax.set_xticks(x, [t[0] for t in T]); ax.set_ylabel("20-year cost ($M)"); ax.legend(frameon=False, labelcolor=FG, fontsize=11)
    ax.set_title("20-year costs on measured H100 traces", loc="left", fontsize=14, color=FG)
    fig.tight_layout(); fig.savefig(OUT / "measured.png", dpi=200); plt.close(fig)

    # 4. the duty: facility load, grid draw and what the store covers (central synthetic trace, rack caps on, fc 0.2 Hz)
    from smes.integrated.economics import ai_smoothing as AS
    d = AS.make_duty(rack=True, fc=0.2); Pl, Ps = d["_Pl"] / 1e6, d["_Ps"] / 1e6; t = np.arange(Pl.size) * AS.dt
    w = (t >= 280) & (t <= 340)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True, gridspec_kw=dict(height_ratios=[1.4, 1]))
    a1.plot(t[w], Pl[w], color=MUTED, lw=1.0, label="GPU load"); a1.plot(t[w], (Pl - Ps)[w], color=FG, lw=2.2, label="grid draw (ramp-limited)")
    a1.set_ylabel("MW"); a1.legend(frameon=False, labelcolor=FG, fontsize=11, loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2)
    a2.fill_between(t[w], 0, Ps[w], color=RUST, alpha=0.35, lw=0); a2.plot(t[w], Ps[w], color=RUST, lw=1.2)
    a2.axhline(0, color=GOLD, lw=0.8); a2.set_ylabel("storage MW"); a2.set_xlabel("time (s)")
    fig.tight_layout(); fig.savefig(OUT / "duty.png", dpi=200); plt.close(fig)


    # 5. where the money goes (economics/decomp.log, central duty, mf 1, 20-yr PV $M)
    parts = ["storage device", "converters", "controls + cryocooler", "operating cost", "replacements", "salvage"]

    cols = [RUST, "#6c727d", "#4b3f8f", "#c9ccd2", "#3a3d44", "#1d1f24"]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for row, (name, vals) in enumerate([(f"supercap  ${sc_total:.1f}M", SCv), (f"SMES  ${sm_total:.1f}M", SM)]):
        left = 0.0
        for v, c, p_ in zip(vals, cols, parts):
            if v < 0:
                continue
            ax.barh(row, v, left=left, color=c, height=0.55, label=p_ if row == 0 else None)
            if v > 1.2:
                ax.text(left + v / 2, row, f"{v:.1f}", ha="center", va="center", fontsize=12, color="#0a0b0d" if c in (RUST, "#c9ccd2") else FG)
            left += v
        ax.text(left + 0.2, row, f"− {-vals[-1]:.1f} salvage", va="center", fontsize=11, color=MUTED)
    ax.set_yticks([0, 1], [f"supercap  ${sc_total:.1f}M", f"SMES  ${sm_total:.1f}M"]); ax.set_xlabel("20-year cost before salvage ($M)")
    ax.legend(frameon=False, labelcolor=FG, fontsize=10, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0))
    for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "breakdown.png", dpi=200); plt.close(fig)

    provenance["scope"] = "Recorded edition binds measured and breakdown costs; crossover uses the separately hashed saved output and duty is the current make_duty waveform."
    provenance["figures"] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in (OUT / name for name in ("crossover.png", "breakeven.png", "measured.png", "duty.png", "breakdown.png"))}
    (OUT / "plot-provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    generate(args.output_dir)
