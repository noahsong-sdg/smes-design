"""Work breakdown for the central NbTi 4 K solenoid: what it costs to build, line by line, against the budget to tie.

Replaces the magnet factor with a costed work breakdown. Geometry, conductor, structure and cryostat come from the live
central NbTi optimum. Every rate and hour count is an ASSUMED triangular (low, likely, high) range, sampled by Monte Carlo
with a fixed seed. Items the TCO model already prices elsewhere (converter, controls incl. quench-detection electronics,
cryoplant, land) are excluded.

Budget: the whole-magnet cost, with contingency x BOP (MULT), at which SMES ties the supercap (same method as floors.py).
A work breakdown is a direct cost, so it is compared with the budget two ways:
  strict    budget / MULT  (the model's contingency and balance of plant are real costs on top of the breakdown)
  generous  budget         (all of MULT is treated as headroom for the breakdown)
Series: engineering and tooling are shared over N units; labour follows an 85 % Wright curve; bought items do not learn.
  smes study run wbs --output-dir /absolute/new-run -> wbs.json, wbs.log
"""
import json, math, warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
from smes.integrated.parameters import DEFAULTS

N_MC, SEED, LEARN = 20000, 7, 0.85
SERIES = (1, 3, 10, 30, 100)

# ASSUMED ranges (low, likely, high). Rates are fully loaded US $/h.
RATE = {"engineer": (150, 200, 280), "technician": (90, 120, 160)}
# (name, kind, spec). kind: "labour" -> (hours range, rate key, learns, shared)  "buy" -> ($ range, shared)
#                          "scaled" -> (unit-cost range, quantity key, label)   from the live design
ITEMS = [
    ("design and analysis (NRE)", "labour", ((2000, 5000, 12000), "engineer", False, True)),
    ("tooling: winding, impregnation mould, oven", "buy", ((100e3, 250e3, 700e3), True)),
    ("conductor (bought)", "scaled", ((0.53, 1.0, 2.0), "conductor_usd", "x model price (nbti_usd_m_mm2 0.8-3.0 $/m/mm2)")),
    ("winding", "labour_per_km", ((40, 90, 200), "technician")),
    ("insulation, impregnation, cure: labour", "labour", ((300, 800, 2000), "technician", True, False)),
    ("insulation, impregnation, cure: materials", "buy", ((20e3, 50e3, 150e3), False)),
    ("joints", "joints", ((2, 5, 10), (16, 30, 60), "technician")),
    ("structure: fabricated and machined steel", "scaled", ((15, 30, 60), "struct_kg", "$/kg")),
    ("cryostat: vessel, shield, MLI, supports", "scaled", ((3000, 6000, 15000), "A_cryo_m2", "$/m2")),
    ("current leads, 1 pair", "buy", ((30e3, 80e3, 200e3), False)),
    ("dump resistor (absorbs the full stored energy)", "buy", ((50e3, 150e3, 400e3), False)),
    ("DC switch / breaker at the magnet current", "buy", ((50e3, 150e3, 400e3), False)),
    ("cold test campaign (cooldown, ramp, quench tests)", "buy", ((100e3, 300e3, 800e3), False)),
    ("QA and documentation", "labour", ((300, 800, 2000), "engineer", True, False)),
    ("shipping, rigging, install, commissioning", "buy", ((50e3, 150e3, 400e3), False)),
]


def tri(rng, lo, mode, hi, n):
    return rng.triangular(lo, mode, hi, n)


def design(settings):
    from smes.integrated.economics import global_sensitivity as G, crossover as X
    s = G.replace(G.parameters(X.CEN, base=settings), magnet_factor_scales_tape=True)
    r0 = G.one((0, {**X.CEN, "magnet_factor": 0.0, "cond": "NbTi_4K"}, "central", 80), settings=s)
    r1 = G.one((0, {**X.CEN, "magnet_factor": 1.0, "cond": "NbTi_4K"}, "central", 80), settings=s)
    o = G.one((0, {**X.CEN, "magnet_factor": 1.0, "cond": "NbTi_4K"}, "central", 80), return_evaluation=True, settings=s)
    (ri, ro, z0, z1), = o["dims_m"]
    budget = r1["magnet"] * (r1["sc"] - r0["smes"]) / (r1["smes"] - r0["smes"])
    return dict(E_MJ=float(o["E_MJ"]), B_peak_T=float(o["B_peak_T"]), r_in_m=float(ri), r_out_m=float(ro), height_m=float(z1 - z0),
                turns=float(o["turns"]), I_kA=float(o["NI_MA"]) * 1e3 / float(o["turns"]),
                wire_km=float(o["turns"]) * 2 * math.pi * (ri + ro) / 2 / 1e3, struct_kg=float(o["struct_t"]) * 1e3,
                A_cryo_m2=float(o["A_cryo_m2"]), conductor_usd=float(o["cost_musd"]["conductor"]) * 1e6,
                bottom_up_musd=float(r1["magnet"]), budget_musd=float(budget), MULT=float(s.MULT),
                smes_bottom_up=float(r1["smes"]), sc=float(r1["sc"]))


def sample(d, rng, n=N_MC):
    """Per item: (shared $, per-unit learning labour $, per-unit bought $) arrays."""
    rate = {k: tri(rng, *v, n) for k, v in RATE.items()}
    out = {}
    for name, kind, spec in ITEMS:
        z = np.zeros(n)
        if kind == "labour":
            (h, who, learns, shared) = spec
            c = tri(rng, *h, n) * rate[who]
            out[name] = (c, z, z) if shared else ((z, c, z) if learns else (z, z, c))
        elif kind == "buy":
            (c, shared) = spec
            c = tri(rng, *c, n)
            out[name] = (c, z, z) if shared else (z, z, c)
        elif kind == "scaled":
            (u, key, _) = spec
            out[name] = (z, z, tri(rng, *u, n) * d[key])
        elif kind == "labour_per_km":
            (h, who) = spec
            out[name] = (z, tri(rng, *h, n) * d["wire_km"] * rate[who], z)
        elif kind == "joints":
            (piece_km, h, who) = spec
            nj = np.ceil(d["wire_km"] / tri(rng, *piece_km, n)) + 2           # splices plus the two lead joints
            out[name] = (z, nj * tri(rng, *h, n) * rate[who], z)
    return out


def unit_cost(items, N):
    """Average cost per unit when N are built: shared / N + labour x mean Wright factor + bought."""
    b = math.log2(LEARN)
    wright = sum(k ** b for k in range(1, N + 1)) / N
    return sum(s / N + l * wright + p for s, l, p in items.values())


def q(x):
    return [float(np.percentile(x, p)) / 1e6 for p in (5, 50, 95)]


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    d = design(settings)
    rng = np.random.default_rng(SEED)
    items = sample(d, rng)
    strict, generous = d["budget_musd"] / d["MULT"], d["budget_musd"]
    lines = [f"NbTi 4 K solenoid: E {d['E_MJ']:.0f} MJ, B {d['B_peak_T']:.1f} T, bore r {d['r_in_m']:.2f}-{d['r_out_m']:.2f} m, "
             f"h {d['height_m']:.2f} m, {d['turns']:.0f} turns at {d['I_kA']:.2f} kA, {d['wire_km']:.1f} km wound, "
             f"{d['struct_kg'] / 1e3:.1f} t structure, {d['A_cryo_m2']:.0f} m2 cryostat",
             f"model bottom-up magnet ${d['bottom_up_musd']:.2f}M incl MULT {d['MULT']:.2f}; budget to tie ${generous:.2f}M "
             f"(strict, before MULT: ${strict:.2f}M); SMES {d['smes_bottom_up']:.2f} vs SC {d['sc']:.2f}",
             "", f"{'item (first unit, $M)':52s}   p5    p50    p95"]
    rows = {}
    for name, (s, l, p) in items.items():
        rows[name] = q(s + l + p)
        lines.append(f"{name:52s} {rows[name][0]:5.2f}  {rows[name][1]:5.2f}  {rows[name][2]:5.2f}")
    series = {}
    lines.append("")
    for N in SERIES:
        c = unit_cost(items, N)
        series[N] = dict(p5_p50_p95=q(c), P_below_strict=float(np.mean(c / 1e6 <= strict)),
                         P_below_generous=float(np.mean(c / 1e6 <= generous)))
        lines.append(f"N = {N:3d} units: cost per unit p5/p50/p95 ${series[N]['p5_p50_p95'][0]:.2f} / {series[N]['p5_p50_p95'][1]:.2f} / "
                     f"{series[N]['p5_p50_p95'][2]:.2f}M   P(<= strict ${strict:.2f}M) {series[N]['P_below_strict']:.3f}   "
                     f"P(<= generous ${generous:.2f}M) {series[N]['P_below_generous']:.3f}")
    c1 = unit_cost(items, 1)
    tot = sum(s + l + p for s, l, p in items.values())
    corr = {nm: float(np.corrcoef(np.argsort(np.argsort(s + l + p)), np.argsort(np.argsort(tot)))[0, 1]) for nm, (s, l, p) in items.items()}
    lines += ["", "first-unit cost share of the median, and rank correlation with the total:"]
    for nm in sorted(rows, key=lambda k: -rows[k][1]):
        lines.append(f"  {nm:52s} {rows[nm][1] / float(np.median(c1)) * 1e6:5.1%}   rho {corr[nm]:.2f}")
    text = "\n".join(lines)
    print(text)
    (output_dir / "wbs.log").write_text(text + "\n")
    (output_dir / "wbs.json").write_text(json.dumps(dict(design=d, rates=RATE, learning=LEARN, n_mc=N_MC, seed=SEED,
                                                         items_first_unit_p5_p50_p95=rows, series=series, rank_corr=corr), indent=1))


if __name__ == "__main__":
    raise SystemExit("Use smes study run wbs --output-dir /absolute/new-run")
