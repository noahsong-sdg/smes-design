"""Render one economics snapshot for the standalone page and learning site.

CLI: build_page.py OUT.html writes the page and a co-located page_values.json.
The --json mode supplies an in-memory result to the site builder without publishing.
"""
import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def render_economics(source_dir=HERE):
    HERE = Path(source_dir).resolve()
    O = json.loads((HERE / "ai_smoothing.json").read_text())
    ACS = json.loads((HERE / "ac_scaling.json").read_text())
    SEN = json.loads((HERE / "sensitivity.json").read_text())
    ARC = json.loads((HERE.parent / "architectures" / "compete.json").read_text())
    CTL = {(c["fc_hz"], round(c["ramp_MW_s"])): c for c in SEN["controller"]}
    A = O["assumptions"]; MULT = A["MULT"]
    DU = {(d["floor"], d["rack"]): d for d in O["duties"]}
    R = DU[(0.0, True)]; R0 = DU[(0.0, False)]
    BR = O["brackets"]["floor0.0_rackTrue"]
    SC = R["supercap"]
    DCB = O["bases"]["dcbus"]; WH = O["bases"]["whole"]               # other converter bases (CONVERTER.md)
    APP = json.loads((HERE.parent / "magnet_cost" / "apply.json").read_text())
    WB = json.loads((HERE / "wide_band.json").read_text())["summary"]
    GS = json.loads((HERE / "global_sensitivity.json").read_text())["results"]
    FIT = json.loads((HERE.parent / "magnet_cost" / "fit.json").read_text())


    def f1(x):
        return f"{x:.1f}"


    def money(x):
        return f"${x:.1f}M"


    # ------------------------------------------------------------------ chart 1: cost range per option
    smes_vals = [v["tco_musd"] for v in BR.values()]
    sc_vals = [v["tco_musd"] for v in SC.values()]
    rack_vals = [v["tco_musd"] for v in DCB["supercap"].values()]
    lfp_vals = [v["tco_musd"] for v in R["lfp"].values()]
    sh_vals = [v["tco_musd"] for v in R["lfp_shared_marginal"].values()]
    OPTS = [
        ("SMES: REBCO toroid", R["smes"]["tco_musd"], min(smes_vals), max(smes_vals), "smes", "tape $5–30/m, coupling τ 0.3 ms–1 s"),
        ("Supercapacitor, substation", SC["k1.5@12000"]["tco_musd"], min(sc_vals), max(sc_vals), "sc", "$7k–25k/kWh, four aging laws"),
        ("Supercapacitor, 800 V DC bus", DCB["supercap"]["k1.5@12000"]["tco_musd"], min(rack_vals), max(rack_vals), "rack", "DC-DC stage only, no grid inverter"),
        ("LFP battery, bought only for this", R["lfp"]["p200_efc6000_k1.0"]["tco_musd"], min(lfp_vals), max(lfp_vals), "lfp", "$150–280/kWh, micro-cycle exponent 1–1.25"),
        ("LFP battery the site already owns", R["lfp_shared_marginal"]["k1.13"]["tco_musd"], min(sh_vals), max(sh_vals), "lfp2", "added wear + losses only"),
    ]


    def chart_options():
        W, H, L, top, rowh = 760, 40 + 58 * len(OPTS), 250, 34, 58
        xmax = 90.0
        sx = lambda v: L + (W - L - 30) * v / xmax
        g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="20-year cost of each smoothing option, central value and sensitivity range">']
        for t in range(0, 91, 10):
            x = sx(t)
            g.append(f'<line x1="{x:.1f}" y1="{top-6}" x2="{x:.1f}" y2="{H-22}" class="grid"/>')
            g.append(f'<text x="{x:.1f}" y="{H-6}" class="tick" text-anchor="middle">{t}</text>')
        g.append(f'<text x="{W-30}" y="{top-14}" class="tick" text-anchor="end">20-year cost, $M</text>')
        for i, (nm, c, lo, hi, cls, note) in enumerate(OPTS):
            y = top + i * rowh + 18
            g.append(f'<text x="0" y="{y-2}" class="lab">{nm}</text>')
            g.append(f'<text x="0" y="{y+15}" class="sub">{note}</text>')
            g.append(f'<rect x="{sx(lo):.1f}" y="{y-9}" width="{max(sx(hi)-sx(lo),2):.1f}" height="18" rx="3" class="rng {cls}"/>')
            g.append(f'<line x1="{sx(c):.1f}" y1="{y-14}" x2="{sx(c):.1f}" y2="{y+14}" class="mid {cls}"/>')
            g.append(f'<text x="{sx(hi)+6:.1f}" y="{y+4}" class="val">{c:.1f}</text>')
        g.append("</svg>")
        return "".join(g)


    # ------------------------------------------------------------------ chart 2: cost stacks, SMES vs substation supercap
    def stacks():
        s = R["smes"]; cm = s["cost_musd"]
        capex = s["capex_musd"]
        smes = [("Power converter", MULT * cm["pcs"]), ("Tape + winding", MULT * cm["tape"]), ("Steel structure", MULT * cm["structure"]),
                ("Cryocoolers + cryostat", MULT * (cm["cryo"] + cm["cryostat"])), ("Controls, protection", MULT * cm["controls"]),
                ("20 yr O&M + electricity", s["tco_musd"] - capex)]
        c = SC["k1.5@12000"]
        bank = MULT * c["kWh_rated"] * 12000 * 1.15 / 1e6
        pcs = MULT * c["pcs_usd"] / 1e6
        ctrl = MULT * 0.25
        om = c["tco_musd"] - bank - pcs - ctrl
        sc = [("Power converter", pcs), ("Supercapacitor modules", bank), ("Controls", ctrl), ("20 yr O&M, losses, cooling", om)]
        return smes, sc


    def chart_stacks():
        smes, sc = stacks()
        W, H, L = 760, 190, 150
        xmax = 32.0
        sx = lambda v: (W - L - 20) * v / xmax
        cls = {"Power converter": "c-pcs", "Tape + winding": "c-tape", "Steel structure": "c-steel", "Cryocoolers + cryostat": "c-cryo",
               "Controls, protection": "c-ctrl", "Controls": "c-ctrl", "20 yr O&M + electricity": "c-om", "20 yr O&M, losses, cooling": "c-om",
               "Supercapacitor modules": "c-bank"}
        g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Cost build-up of SMES and substation supercap">']
        for t in range(0, 33, 4):
            x = L + sx(t)
            g.append(f'<line x1="{x:.1f}" y1="14" x2="{x:.1f}" y2="{H-40}" class="grid"/><text x="{x:.1f}" y="{H-26}" class="tick" text-anchor="middle">{t}</text>')
        g.append(f'<text x="{W-20}" y="{H-8}" class="tick" text-anchor="end">$M over 20 years (central case)</text>')
        for row, (nm, items) in enumerate((("SMES", smes), ("Supercapacitor", sc))):
            y = 22 + row * 64; x = L
            g.append(f'<text x="0" y="{y+22}" class="lab">{nm}</text>')
            for k, v in items:
                w = sx(v)
                g.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="34" class="{cls[k]}"><title>{k}: ${v:.1f}M</title></rect>')
                if w > 34:
                    g.append(f'<text x="{x+w/2:.1f}" y="{y+22}" class="inbar" text-anchor="middle">{v:.1f}</text>')
                x += w
            g.append(f'<text x="{x+6:.1f}" y="{y+22}" class="val">{sum(v for _, v in items):.1f}</text>')
        g.append("</svg>")
        legend = "".join(f'<span class="key"><i class="{c}"></i>{k}</span>' for k, c in
                         (("Power converter", "c-pcs"), ("Tape + winding", "c-tape"), ("Steel structure", "c-steel"), ("Cryocoolers + cryostat", "c-cryo"),
                          ("Supercapacitor modules", "c-bank"), ("Controls", "c-ctrl"), ("20 yr O&M, losses", "c-om")))
        return "".join(g), legend


    # ------------------------------------------------------------------ chart 3: who wins, SMES tape price x supercap scenario
    def winner_grid():
        hyps = [("k1", "k = 1"), ("k1.5", "k = 1.5"), ("k2", "k = 2"), ("Vonly", "voltage only")]
        prices = (7000, 12000, 19200, 25000)
        tapes = (5, 15, 24, 30)
        head = "".join(f'<th scope="col">{lab}<br><span class="muted">${p//1000 if p % 1000 == 0 else p/1000:g}k</span></th>' for h, lab in hyps for p in prices)
        rows = []
        for tp in tapes:
            s = BR[f"tau3ms_tape{tp}"]["tco_musd"]
            cells = []
            for h, _ in hyps:
                for p in prices:
                    c = SC[f"{h}@{p}"]["tco_musd"]; gap = s - c
                    cls = "win" if gap < 0 else ("close" if gap < 2 else "lose")
                    cells.append(f'<td class="{cls}" title="SMES {s:.1f} vs supercap {c:.1f}">{gap:+.1f}</td>')
            rows.append(f'<tr><th scope="row">${tp}/m <span class="muted">SMES {s:.1f}</span></th>{"".join(cells)}</tr>')
        groups = "".join(f'<th colspan="4" scope="colgroup">{lab}</th>' for _, lab in hyps)
        return (f'<table class="grid-t"><thead><tr><th rowspan="2">Tape price</th>{groups}</tr><tr>{head}</tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table>')


    # ------------------------------------------------------------------ chart 4: cycling loss vs field
    def chart_field():
        series = [("plain_12mm", "Plain 12 mm tape", "c-hot"), ("plain_4mm", "Plain 4 mm tape", "c-warm"),
                  ("striated_40x0.1mm_tau300ms", "Striated, τ 300 ms", "c-cool"), ("striated_40x0.1mm_tau3ms", "Striated, τ 3 ms", "c-cold")]
        W, H, L, B_, T_ = 760, 330, 64, 40, 16
        xs = lambda b: L + (W - L - 150) * (math.log(b) - math.log(3)) / (math.log(25) - math.log(3))
        lo, hi = -1, 4    # 0.1 kW .. 10 MW wall-plug
        ys = lambda v: T_ + (H - B_ - T_) * (hi - math.log10(max(v, 10**lo))) / (hi - lo)
        g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Wall-plug cooling power for cycling loss versus peak field">']
        for e_ in range(lo, hi + 1):
            y = ys(10**e_)
            lab = {-1: "0.1 kW", 0: "1 kW", 1: "10 kW", 2: "100 kW", 3: "1 MW", 4: "10 MW"}[e_]
            g.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W-150}" y2="{y:.1f}" class="grid"/><text x="{L-6}" y="{y+4:.1f}" class="tick" text-anchor="end">{lab}</text>')
        for b in (3, 5, 8, 12, 16, 20, 25):
            x = xs(b)
            g.append(f'<line x1="{x:.1f}" y1="{T_}" x2="{x:.1f}" y2="{H-B_}" class="grid"/><text x="{x:.1f}" y="{H-B_+16}" class="tick" text-anchor="middle">{b} T</text>')
        g.append(f'<text x="{(L+W-150)/2:.0f}" y="{H-4}" class="tick" text-anchor="middle">central field of the coil</text>')
        for key, lab, cls in series:
            pts = [(xs(c["B"]), ys(c["wallplug_kW"])) for c in ACS[key]]
            d = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
            g.append(f'<path d="{d}" class="ln {cls}"/>')
            for x, y in pts:
                g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" class="dot {cls}"/>')
            g.append(f'<text x="{pts[-1][0]+8:.1f}" y="{pts[-1][1]+4:.1f}" class="lab-s">{lab}</text>')
        g.append("</svg>")
        return "".join(g)


    def ac_table():
        rows = []
        for i, b in enumerate((3, 8, 16, 25)):
            j = [c["B"] for c in ACS["plain_4mm"]].index(b)
            p4, p12, s3, s300 = (ACS[k][j] for k in ("plain_4mm", "plain_12mm", "striated_40x0.1mm_tau3ms", "striated_40x0.1mm_tau300ms"))
            rows.append(f"<tr><td>{b} T</td><td>{p4['r_m']:.2f} m</td><td>{p4['cold_W']:,.0f} W</td><td>{p4['wallplug_kW']:,.0f} kW</td>"
                        f"<td>{p12['wallplug_kW']:,.0f} kW</td><td>{s3['wallplug_kW']:,.1f} kW</td><td>{p4['elec_musd_20yr']:.1f}</td></tr>")
        return "".join(rows)


    def ni_table():
        return "".join(f"<tr><td>{n['tau_c_s']:g} s</td><td>{n['x_peak']:.3g}{'' if n['deliverable'] else ' (over 1/4)'}</td>"
                       f"<td>{100*n['loss_over_delivered_plus_loss']:.1f} %</td><td>{100*n['shortfall_energy_frac']:.0f} %</td>"
                       f"<td>{n['E_needed_for_peak_MJ']:,.0f} MJ</td></tr>" for n in ACS["ni_contact"])


    def floor_table():
        rows = []
        for f in (0.0, 0.5, 0.7, 0.9):
            d = DU[(f, True)]
            rows.append(f"<tr><td>{'none' if f == 0 else f'{int(f*100)} %'}</td><td>{d['E_range_MJ']:.1f} MJ</td><td>{d['P_peak_MW']:.1f} MW</td>"
                        f"<td>{d['waste_MW']:.2f} MW</td><td>{d['waste_musd_20yr']:.0f}</td><td>{d['supercap']['k1.5@12000']['tco_musd']:.1f}</td>"
                        f"<td>{d['supercap']['k1.5@12000']['tco_musd'] + d['waste_musd_20yr']:.1f}</td></tr>")
        return "".join(rows)


    def tau_table():
        rows = []
        for tau, fz in zip(("0.3", "3", "30", "300", "1000"), SEN["tau_fixed_design"]):
            v = BR[f"tau{tau}ms_tape24"]
            rows.append(f"<tr><td>{tau} ms</td><td>{v['ac_loss_W']:.0f} W</td><td>{v['tco_musd']:.2f}</td>"
                        f"<td>{fz['ac_loss_W']:.0f} W</td><td>{fz['tco_musd']:.2f}</td></tr>")
        return "".join(rows)


    def ctl_table():
        rows = []
        for fc in (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0):
            c = CTL[(fc, 10)]; ok = c["grid_pp5_MW"] <= SEN["grid_limit"]["pp_MW"]
            rows.append(f"<tr{' class=hl' if fc == C_BEST['fc_hz'] else ''}><td>{fc:g} Hz</td><td>{c['E_range_MJ']:.0f} MJ</td><td>{c['P_peak_MW']:.1f} MW</td>"
                        f"<td>{c['grid_pp5_MW']:.1f} MW {'✓' if ok else '✗'}</td><td>{c['max_compliant_peak_MW']:.0f} MW</td>"
                        f"<td>{c['smes']['tco_musd']:.1f}</td><td>{c['supercap_k1_5']:.1f}</td><td>{c['lfp_shared_k1_13']:.1f}</td></tr>")
        return "".join(rows)


    def ens_table():
        rows = []
        for tag, lab in (("central_fc", "0.2 Hz (central)"), ("tied_fc", "corner scaled to period")):
            w = SEN["workload"][tag]; t3 = lambda k, f="{:.0f}": " / ".join(f.format(v) for v in w[k])
            rows.append(f"<tr><td>{lab}</td><td>{t3('E_range_MJ')} MJ</td><td>{t3('grid_pp5_MW', '{:.1f}')} MW</td>"
                        f"<td>{w['compliant_at_20MW']} of {SEN['workload']['n']}</td><td>{t3('smes', '{:.1f}')}</td><td>{t3('supercap_k1_5', '{:.1f}')}</td>"
                        f"<td>{w['smes_wins_vs_supercap']} of {SEN['workload']['n']}</td></tr>")
        return "".join(rows)


    def chart_ens():
        W, H, L, B_, T_ = 760, 320, 56, 40, 16
        cs = SEN["workload"]["cases"]
        xs = lambda T: L + (W - L - 20) * (math.log(T) - math.log(0.5)) / (math.log(35) - math.log(0.5))
        ymax = 80.0
        ys = lambda v: T_ + (H - B_ - T_) * (1 - v / ymax)
        g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="20-year cost of SMES and supercap on each synthetic workload versus its iteration period">']
        for v in range(0, 81, 20):
            g.append(f'<line x1="{L}" y1="{ys(v):.1f}" x2="{W-20}" y2="{ys(v):.1f}" class="grid"/><text x="{L-6}" y="{ys(v)+4:.1f}" class="tick" text-anchor="end">{v}</text>')
        for T in (0.5, 1, 2, 5, 10, 20, 30):
            g.append(f'<line x1="{xs(T):.1f}" y1="{T_}" x2="{xs(T):.1f}" y2="{H-B_}" class="grid"/><text x="{xs(T):.1f}" y="{H-B_+16}" class="tick" text-anchor="middle">{T:g} s</text>')
        g.append(f'<text x="{(L+W)/2:.0f}" y="{H-4}" class="tick" text-anchor="middle">training iteration period</text>')
        g.append(f'<text x="{L}" y="{T_-4}" class="tick">20-year cost, $M</text>')
        for c in cs:
            x = xs(c["params"]["period_s"])
            for key, cls in (("smes", "smes"), ("supercap_k1_5", "sc")):
                g.append(f'<circle cx="{x:.1f}" cy="{ys(c["tied_fc"][key]):.1f}" r="4" class="pt {cls}"/>')
                if c["fc_tied_hz"] < 0.2:
                    g.append(f'<circle cx="{x:.1f}" cy="{ys(c["central_fc"][key]):.1f}" r="4" class="pt off {cls}"/>')
        g.append("</svg>")
        leg = ('<div class="legend"><span class="key"><i style="background:var(--smes)"></i>SMES</span>'
               '<span class="key"><i style="background:var(--sc)"></i>Supercapacitor (k 1.5, $12k/kWh)</span>'
               '<span class="key">filled: corner scaled to the period; open: central 0.2 Hz controller</span></div>')
        return "".join(g) + leg


    def weld_table():
        return "".join(f"<tr><td>{w['weld_sf_min']:g}</td><td>{w['B_peak_T']:.1f} T</td><td>{w['tape_km']:.0f} km</td><td>{w['struct_t']:.0f} t</td>"
                       f"<td>{w['tco_musd']:.1f}</td></tr>" for w in SEN["weld"])


    def sc_table():
        rows = []
        for h, lab in (("k1", "k = 1 (every coulomb wears)"), ("k1.5", "k = 1.5"), ("k2", "k = 2"), ("Vonly", "voltage and heat only (simulated)")):
            c = SC[f"{h}@12000"]
            rows.append(f"<tr><td>{lab}</td><td>{c['X']:.1f}×</td><td>{c['v']*51:.1f} V</td><td>{c['T_C']:.0f} °C</td>"
                        f"<td>{100*c['cal_share']:.0f} %</td><td>{c['life_yr']:.0f} yr</td><td>{c['tco_musd']:.1f}</td></tr>")
        return "".join(rows)


    def downtime_table():
        DT = R["downtime"]
        base = {"smes": smes_c["tco_musd"], "supercap": sc_c["tco_musd"], "lfp": R["lfp_shared_marginal"]["k1.13"]["tco_musd"]}
        names = {"smes": "SMES", "supercap": "Supercapacitor (central)", "lfp": "Site battery (k 1.13)"}
        rows = []
        for k in ("smes", "supercap", "lfp"):
            t = DT[k]; h = t["hours_yr"]; c = t["curtail_musd"]
            rows.append(f"<tr><td>{names[k]}</td><td>{h[1]:.0f} h <span class='muted'>({h[0]:.0f}–{h[2]:.0f})</span></td><td>{t['burn_musd']:.2f}</td>"
                        f"<td>{c['5k']:.1f} / {c['20k']:.1f} / {c['50k']:.1f}</td><td>{base[k] + t['burn_musd']:.1f}</td><td>{base[k] + c['20k']:.1f}</td></tr>")
        return "".join(rows)


    smes_c = R["smes"]
    sc_c = SC["k1.5@12000"]
    smes_stack, sc_stack = stacks()
    chart2, legend2 = chart_stacks()
    n_win = sum(1 for b in BR.values() for c in SC.values() if b["tco_musd"] < c["tco_musd"])
    n_tot = len(BR) * len(SC)
    tape_fit_slope = (BR["tau3ms_tape30"]["tco_musd"] - BR["tau3ms_tape5"]["tco_musd"]) / 25
    smes_free_tape = BR["tau3ms_tape5"]["tco_musd"] - 5 * tape_fit_slope
    cross_central = (sc_c["tco_musd"] - smes_free_tape) / tape_fit_slope
    cross_worst = (SC["k1@25000"]["tco_musd"] - smes_free_tape) / tape_fit_slope
    J_GPU = 1.5 * R["E_range_MJ"] * 1e6 / A["N_GPU"]
    C_BEST = min((c for c in SEN["controller"] if c["grid_pp5_MW"] <= SEN["grid_limit"]["pp_MW"] and c["smes"]["feasible"]),
                 key=lambda c: c["supercap_k1_5"])
    C0 = CTL[(0.2, 10)]; R2 = CTL[(0.2, 2)]; WELD = {w["weld_sf_min"]: w["tco_musd"] for w in SEN["weld"]}
    p4_3 = ACS["plain_4mm"][0]; p4_25 = ACS["plain_4mm"][-1]; s_25 = ACS["striated_40x0.1mm_tau3ms"][-1]
    HS = ACS["hysteresis_sensitivity"]; NI0 = ACS["ni_contact"][0]


    def span(d):
        v = list(d.values()); return f"{min(v):.0f}–{max(v):.0f}×"


    # ------------------------------------------------------------------ chart 5: would a better magnet fix it?
    OM20 = 1 + 0.02 * A["YEARS"]                                   # 2 %/yr O&M on capex, both technologies
    CONV = (smes_c["cost_musd"]["pcs"] + smes_c["cost_musd"]["controls"]) * MULT * OM20
    MAG = smes_c["tco_musd"] - CONV
    SC_CONV = MULT * (sc_c["pcs_usd"] + 0.25e6) / 1e6 * OM20
    SC_STORE = {k: SC[k]["tco_musd"] - SC_CONV for k in ("Vonly@7000", "k1.5@12000", "k1@25000")}
    cm = smes_c["cost_musd"]
    STRUCT = cm["structure"] * MULT * OM20; CRYO = (cm["cryo"] + cm["cryostat"]) * MULT * OM20
    MAG_2035 = MAG - tape_fit_slope * (24 - 8.7)
    SCEN = [("Today: tape $24/m", MAG), ("Tape at the 2035 forecast ($8.7/m)", MAG_2035),
            ("2035 tape, steel and cryogenics halved", MAG_2035 - STRUCT / 2 - CRYO / 2), ("Free tape", MAG - tape_fit_slope * 24),
            ("Perfect magnet: costs nothing", 0.0)]


    def chart_magnet():
        W, rowh, L, top = 760, 44, 290, 62
        H = top + rowh * len(SCEN) + 40
        xmax = 32.0
        sx = lambda v: L + (W - L - 40) * v / xmax
        g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="SMES 20-year cost as the magnet gets cheaper, against supercap and site-battery costs">']
        for t in range(0, 33, 4):
            g.append(f'<line x1="{sx(t):.1f}" y1="{top-8}" x2="{sx(t):.1f}" y2="{H-30}" class="grid"/><text x="{sx(t):.1f}" y="{H-14}" class="tick" text-anchor="middle">{t}</text>')
        g.append(f'<text x="{W-40}" y="{H-0}" class="tick" text-anchor="end">20-year cost, $M</text>')
        refs = [(SC["k1.5@12000"]["tco_musd"], "supercap, central", "ref-sc"), (SC["Vonly@7000"]["tco_musd"], "supercap, cheap", "ref-sc2"),
                (R["lfp_shared_marginal"]["k1.13"]["tco_musd"], "site battery, k 1.13", "ref-lfp")]
        for j, (v, lab, cls) in enumerate(refs):
            ly = top - 12 - 16 * j
            g.append(f'<line x1="{sx(v):.1f}" y1="{ly+4}" x2="{sx(v):.1f}" y2="{H-30}" class="{cls}"/>')
            g.append(f'<text x="{sx(v)+5:.1f}" y="{ly}" class="tick">{lab} {v:.1f}</text>')
        for i, (lab, m) in enumerate(SCEN):
            y = top + i * rowh + 6
            g.append(f'<text x="0" y="{y+19}" class="lab-s">{lab}</text>')
            g.append(f'<rect x="{sx(0):.1f}" y="{y}" width="{sx(CONV)-sx(0):.1f}" height="28" class="c-pcs"><title>converter + controls ${CONV:.1f}M</title></rect>')
            if m > 0:
                g.append(f'<rect x="{sx(CONV):.1f}" y="{y}" width="{sx(CONV+m)-sx(CONV):.1f}" height="28" class="c-tape"><title>magnet ${m:.1f}M</title></rect>')
            g.append(f'<text x="{sx(CONV+m)+6:.1f}" y="{y+19}" class="val">{CONV+m:.1f}</text>')
        g.append("</svg>")
        return "".join(g)

    V = dict(
        smes=f1(smes_c["tco_musd"]), sE=f1(smes_c["E_MJ"]), su=f"{100 * (1 - smes_c['s_min'] ** 2):.0f}", sq=f"{smes_c['s_min'] ** 2:.2f}", sc=f1(sc_c["tco_musd"]), gap=f1(smes_c["tco_musd"] - sc_c["tco_musd"]),
        rack=f1(DCB["supercap"]["k1.5@12000"]["tco_musd"]), sc_wh=f1(WH["supercap"]["k1.5@12000"]["tco_musd"]), smes_wh=f1(WH["smes"]["tco_musd"]), ssmin=f"{smes_c['s_min']:.2f}", sconv=f"{smes_c['conv_loss_kW']:.0f}", spcs=f1(smes_c["cost_musd"]["pcs"]), scpcs=f1(sc_c["pcs_usd"] / 1e6), srat=f"{1 / smes_c['s_min']:.2f}", scrat=f"{sc_c['rating_ratio']:.2f}",
        lfp_k1=f1(R["lfp"]["p200_efc6000_k1.0"]["tco_musd"]), lfp_k125=f1(R["lfp"]["p200_efc6000_k1.25"]["tco_musd"]),
        sh_k1=f1(R["lfp_shared_marginal"]["k1.0"]["tco_musd"]), sh_k113=f1(R["lfp_shared_marginal"]["k1.13"]["tco_musd"]),
        sh_k125=f1(R["lfp_shared_marginal"]["k1.25"]["tco_musd"]),
        E=f1(R["E_range_MJ"]), E0=f1(R0["E_range_MJ"]), P=f1(R["P_peak_MW"]), P0=f1(R0["P_peak_MW"]),
        thru=f1(R["thru_GWh_yr"]), ngpu=f"{A['N_GPU']:,.0f}", rack_fc=f1(R["rack_fc_hz"]), ramp0=f"{R0['load_max_ramp_MW_s']:,.0f}",
        ramp1=f"{R['load_max_ramp_MW_s']:,.0f}", jgpu=f"{J_GPU:,.0f}", jx=f"{J_GPU/65:.0f}",
        sB=f1(smes_c["B_peak_T"]), sI=f1(smes_c["I_kA"]), sfil=f"{smes_c['n_fil']:.0f}", stape=f"{smes_c['tape_km']:.0f}",
        sac=f1(smes_c["ac_loss_W"]), swall=f1(smes_c["wallplug_kW"]), sneq=f"{smes_c['fatigue_eq_swings_yr']:,.0f}",
        sweld=f"{smes_c['weld_sf']:.2f}", scapex=f1(smes_c["capex_musd"]),
        scX=f1(sc_c["X"]), sckwh=f"{sc_c['kWh_rated']:.0f}", scv=f"{sc_c['v']*51:.1f}",
        nwin=n_win, ntot=n_tot, pwin=f"{100*n_win/n_tot:.0f}",
        slope=f"{tape_fit_slope:.2f}", free=f1(smes_free_tape), cross_c=f1(cross_central), cross_w=f1(cross_worst),
        smin=f1(min(smes_vals)), smax=f1(max(smes_vals)), scmin=f1(min(sc_vals)), scmax=f1(max(sc_vals)),
        tau_lo=f1(min(BR[f"tau{t}ms_tape24"]["tco_musd"] for t in ("0.3", "3", "30", "300", "1000"))),
        tau_hi=f1(max(BR[f"tau{t}ms_tape24"]["tco_musd"] for t in ("0.3", "3", "30", "300", "1000"))),
        p3_cold=f"{p4_3['cold_W']:.0f}", p25_cold=f"{p4_25['cold_W']/1e3:.0f}", p25_wall=f"{p4_25['wallplug_kW']/1e3:.1f}",
        p25_usd=f"{p4_25['elec_musd_20yr']:.0f}", s25_wall=f"{s_25['wallplug_kW']:.0f}", ratio=f"{p4_25['cold_W']/p4_3['cold_W']:.0f}",
        sc_k1=f1(SC["k1@12000"]["tco_musd"]), sc_vonly=f1(SC["Vonly@12000"]["tco_musd"]),
        sc_7=f1(SC["k1.5@7000"]["tco_musd"]), sc_25=f1(SC["k1.5@25000"]["tco_musd"]),
        conv=f1(CONV), mag=f1(MAG), scconv=f1(SC_CONV), scstore=f1(SC_STORE["k1.5@12000"]), scstore_lo=f1(SC_STORE["Vonly@7000"]),
        scstore_hi=f1(SC_STORE["k1@25000"]), magx=f"{MAG / SC_STORE['k1.5@12000']:.1f}", mag35=f1(MAG_2035),
        mag35b=f1(MAG_2035 - STRUCT / 2 - CRYO / 2), magfree=f1(MAG - tape_fit_slope * 24), tapeall=f1(tape_fit_slope * 24),
        struct=f1(STRUCT), cryo=f1(CRYO), smes_dc=f1(DCB["smes"]["tco_musd"]),
        burn_h=f"{A['burn_usd_per_h']:.0f}", n_cc=R["downtime"]["smes"]["n_cryocoolers"],
        dt_gap=f1(R["downtime"]["smes"]["curtail_musd"]["20k"] - R["downtime"]["supercap"]["curtail_musd"]["20k"]),
        hs_n=HS["factorial"]["n"], hs_min=f"{HS['factorial']['min']:.0f}", hs_max=f"{HS['factorial']['max']:,.0f}",
        hs_p10=f"{HS['factorial']['p10']:.0f}", hs_p90=f"{HS['factorial']['p90']:,.0f}", sub3=f"{100*HS['central']['sub_penetration_loss_share_3T']:.0f}",
        hs_sw=span(HS["one_at_a_time"]["sw"]), hs_bp=span(HS["one_at_a_time"]["bp"]), hs_law=span(HS["one_at_a_time"]["law"]),
        ni_E=f"{NI0['E_set_MJ']:.0f}", ni_Ppk=f"{NI0['x_peak'] * 2 * NI0['E_set_MJ'] / NI0['tau_c_s']:.0f}", ni_tau=f"{ACS['ni_tau_c_max_s']:.2f}",
        ni_E17=f"{2 * 17 * NI0['x_peak'] * 2 * NI0['E_set_MJ'] / NI0['tau_c_s'] / 1e3:.1f}",
        ni_E168=f"{2 * 168 * NI0['x_peak'] * 2 * NI0['E_set_MJ'] / NI0['tau_c_s'] / 1e3:.1f}",
        ni_m17=f"{2 * 17 * NI0['x_peak'] * 2 / NI0['tau_c_s']:.0f}", ni_m168=f"{2 * 168 * NI0['x_peak'] * 2 / NI0['tau_c_s']:.0f}",
        g_pp=f1(C0["grid_pp5_MW"]), g_load=f1(C0["load_pp5_MW"]), g_max=f"{C0['max_compliant_peak_MW']:.0f}",
        g_f70=f1(DU[(0.7, True)]["load_pp5_MW"]), g_f90=f1(DU[(0.9, True)]["load_pp5_MW"]),
        c_fc=f"{C_BEST['fc_hz']:g}", c_smes=f1(C_BEST["smes"]["tco_musd"]), c_sc=f1(C_BEST["supercap_k1_5"]),
        c_gap=f1(C_BEST["smes"]["tco_musd"] - C_BEST["supercap_k1_5"]), c_ex=f"{C_BEST['E_range_MJ'] / C0['E_range_MJ']:.1f}",
        r2_E=f"{R2['E_range_MJ']:.0f}", r2_smes=f1(R2["smes"]["tco_musd"]), r2_sc=f1(R2["supercap_k1_5"]), n_ctl=len(SEN["controller"]),
        ens_n=SEN["workload"]["n"],
        tf_lo=f"{min(t['tco_musd'] for t in SEN['tau_fixed_design']):.2f}", tf_hi=f"{max(t['tco_musd'] for t in SEN['tau_fixed_design']):.2f}",
        w15=f1(WELD[1.5] - WELD[1.0]), w20=f1(WELD[2.0] - WELD[1.0]),
        dt_gap_burn=f"{R['downtime']['smes']['burn_musd'] - R['downtime']['supercap']['burn_musd']:.2f}",
    )

    ARC_ROWS = [("A", "REBCO20", "REBCO toroid, 20 K, welded case (calibrated baseline)"),
                ("B", "NbTi_4K", "NbTi solenoid, 4.2 K, unshielded, fenced 0.5 mT zone"),
                ("B", "MgB2_10", "MgB2 solenoid, 10 K"), ("B", "REBCO20", "REBCO solenoid, 20 K"),
                ("B", "MgB2_20", "MgB2 solenoid, 20 K"), ("B", "REBCO65", "REBCO solenoid, 65 K"),
                ("C", "NbTi_4K", "NbTi actively shielded pair"), ("C", "REBCO20", "REBCO actively shielded pair"),
                ("D", "NbTi_4K", "Factory-built shielded modules (best N = 2)"),
                ("E", "NbTi_4K", "Iron-bounded air gap, NbTi coil, warm laminated iron"),
                ("E", "copper", "Iron-bounded air gap, warm copper coil"),
                ("F", "REBCO20", "Force-balanced coil (toroid, 1.75× conductor, 0.4× structure)")]


    def arc_best(kind, cond, duty, basis="split"):
        rs = [r for r in ARC["rows"] if r["kind"] == kind and r["cond"] == cond and r["duty"] == duty and r["basis"] == basis
              and r["feasible"] and r["feasible_fine"]]
        return min(rs, key=lambda r: r["tco_musd"]) if rs else None


    def tco_of(r, key="tco_musd"):
        return "none feasible" if r is None else f"{r[key]:.1f}"


    def arc_table():
        out = []
        for kind, cond, lab in ARC_ROWS:
            c, k = arc_best(kind, cond, "central"), arc_best(kind, cond, "compliant")
            e = (c or {}).get("empirical", {})
            emp = f"{e['tco_green_E']:.1f}" if "tco_green_E" in e else "–"
            out.append(f"<tr><td>{kind}</td><td>{lab}</td><td>{tco_of(c)}</td><td>{tco_of(k)}</td><td>{emp}</td></tr>")
        return "".join(out)


    DUTY_NAME = {"central": "Central", "compliant": "Compliant"}
    BASIS_NAME = {"split": "split (central)", "whole": "whole", "dcbus": "DC bus"}
    COND_NAME = {"NbTi_4K": "NbTi", "REBCO20": "REBCO 20 K"}


    def break_table():
        return "".join(f"<tr><td>{DUTY_NAME[a['duty']]}</td><td>{BASIS_NAME[a['basis']]}</td><td>{COND_NAME[a['cond']]}</td><td>{a['E_MJ']:.0f} MJ</td>"
                       f"<td>{a['bottom_up']:.2f}</td><td>{'below 0' if a['break_even'] <= 0 else format(a['break_even'], '.2f')}</td>"
                       f"<td>{a['built_p5']:.1f} / {a['built_median']:.1f} / {a['built_p95']:.1f}</td></tr>" for a in APP)


    def wide_table():
        pc = lambda x: f"{100 * x:.0f} %"
        lab = [f"${a / 1e3:.0f}k–{b / 1e3:.0f}k/kWh" for a, b in zip(WB["sc_price_bins"], WB["sc_price_bins"][1:])]
        rows = "".join(f"<tr><td>{mw} MW</td>" + "".join(f"<td>{pc(WB[m]['mw'][mw]['share'])}</td>" for m in ("bottom_up", "built_p5", "built_median"))
                       + "".join(f"<td>{pc(WB['bottom_up']['mw_x_sc_price'][mw + '|' + str(i)]['share'])}</td>" for i in range(4)) + "</tr>" for mw in ("5", "20", "50", "100", "200"))
        tot = "<tr><td><strong>All</strong></td>" + "".join(f"<td><strong>{pc(WB[m]['all']['share'])}</strong></td>" for m in ("bottom_up", "built_p5", "built_median")) + "<td></td>" * 4 + "</tr>"
        return ('<thead><tr><th>Facility</th><th>Bottom-up magnet cost</th><th>Built magnets, 5 % quantile</th><th>Built magnets, median</th>'
                + "".join(f"<th>Bottom-up, bank {l}</th>" for l in lab) + f"</tr></thead><tbody>{rows}{tot}</tbody>")


    def basis_table():
        rows = []
        for b in ("split", "whole", "dcbus"):
            o = R if b == "split" else O["bases"][b]; n = arc_best("B", "NbTi_4K", "central", b)
            rows.append(f"<tr><td>{BASIS_NAME[b]}</td><td>{o['smes']['tco_musd']:.1f}</td><td>{tco_of(n)}</td><td>{o['supercap']['k1.5@12000']['tco_musd']:.1f}</td></tr>")
        return "".join(rows)


    RULES = {"normal_band_edge0.05": "10 MW, band filter, 0.05 Hz lower corner", "normal_band_edge0.1": "10 MW, band filter, 0.1 Hz lower corner",
             "normal_unfiltered": "10 MW, no filter", "with_trip_unfiltered": "10 MW, no filter, and one trip (all jobs stop for 120 s)"}


    def rule_table():
        rows = []
        for k, g in SEN["grid_rule"].items():
            lab = RULES.get(k) or ("10 MW, band filter, " + k.split("edge")[-1] + " Hz lower corner, and one trip (all jobs stop for 120 s)")
            if g is None:
                rows.append(f"<tr><td>{lab}</td><td colspan=5>no controller in the search complies</td></tr>"); continue
            rows.append(f"<tr><td>{lab}</td><td>{g['fc_hz']:g} Hz</td><td>{g['ramp_MW_s']:.0f} MW/s</td><td>{g['E_range_MJ']:.0f} MJ</td>"
                        f"<td>{g['smes']['tco_musd']:.1f}{'' if g['smes']['feasible'] else ' *'}</td><td>{g['supercap_k1_5']:.1f}</td></tr>")
        return "".join(rows)


    # ------------------------------------------------------------------ statements that depend on the results
    def app_row(duty, basis, cond="NbTi_4K"):
        return next((a for a in APP if (a["duty"], a["basis"], a["cond"]) == (duty, basis, cond)), None)


    _nb = arc_best("B", "NbTi_4K", "central"); _nbk = arc_best("B", "NbTi_4K", "compliant")
    CMP = {(d, b): (arc_best("B", "NbTi_4K", d, b), a["supercap"]) for d in ("central", "compliant") for b in ("split", "whole") if (a := app_row(d, b))}
    assert len(CMP) == 4
    lower = {k: (n is not None and n["tco_musd"] < c) for k, (n, c) in CMP.items()}
    diffs = [n["tco_musd"] - c for n, c in CMP.values() if n]
    _dc = []
    for _d in ("central", "compliant"):
        _n, _a = arc_best("B", "NbTi_4K", _d, "dcbus"), app_row(_d, "dcbus")
        _dc.append(f"${_n['tco_musd']:.1f}M against ${_a['supercap']:.1f}M on the {'central' if _d == 'central' else 'compliant'} duty")
    dc_note = "With the two on a DC bus, the cost of NbTi against the supercapacitor is " + ". It is ".join(_dc) + "."
    _per = {d: [arc_best("B", "NbTi_4K", d, b)["tco_musd"] - app_row(d, b)["supercap"] for b in ("split", "whole", "dcbus")] for d in ("central", "compliant")}
    conv_note = ("The converter bases " + ("change" if any(min(v) < 0 < max(v) for v in _per.values()) else "do not change") + " the sign of the NbTi difference on a duty. They change its size: "
                 + " and ".join(f"{min(v):+.1f} to {max(v):+.1f} $M on the {d} duty" for d, v in _per.items()) + ".")
    KEEP = all(lower.values())                                    # decision rule of CONVERTER.md
    rng = f"from −${-min(diffs):.1f}M to +${max(diffs):.1f}M" if min(diffs) < 0 < max(diffs) else f"from ${min(diffs):.1f}M to ${max(diffs):.1f}M"
    verdict = ("The REBCO toroid costs more than supercapacitors. A compact NbTi solenoid has a lower cost than the substation supercapacitor, but only with its bottom-up magnet cost."
               if KEEP else "The REBCO toroid costs more than supercapacitors. A compact NbTi solenoid has approximately the cost of the substation supercapacitor, but only with its bottom-up magnet cost." if min(diffs) <= 0 else
               "The REBCO toroid costs more than supercapacitors. A compact NbTi solenoid costs slightly more than the substation supercapacitor with its bottom-up magnet cost, and much more with the cost of built magnets.")
    arc_rule = ("It has the lower cost on each duty and converter basis that the project compared." if KEEP else
                f"The NbTi cost minus the supercapacitor cost is {rng}, over the duties and the converter bases. The sign changes with the duty and not with the converter basis. Thus, the project does not say which one costs less.")
    if not KEEP and not (min(diffs) < 0 < max(diffs)):
        arc_rule = f"On each compared duty and basis, the NbTi solenoid costs more ({rng})."
    arc_head = ("In the bottom-up model, a compact NbTi solenoid at 4.2 K costs less than the supercapacitor." if KEEP else
                ("In the bottom-up model, a compact NbTi solenoid at 4.2 K costs more than the supercapacitor on each duty and converter basis." if min(diffs) > 0 else
                 "In the bottom-up model, a compact NbTi solenoid at 4.2 K costs less than the supercapacitor on one duty and more on the other."))
    a0 = app_row("central", "split"); a1 = app_row("compliant", "split")
    n_below = sum(1 for a in APP if a["cond"] == "NbTi_4K" and a["break_even"] >= a["built_median"]); n_nb = sum(a["cond"] == "NbTi_4K" for a in APP)
    break_note = (f"In {n_nb - n_below} of the {n_nb} NbTi cases, the break-even is less than the median of the built magnets. "
                  f"On the central duty, {100 * a0['position_in_built']:.1f} % of the fitted distribution is below the break-even.")
    ens_w = sum(SEN["workload"][t]["smes_wins_vs_supercap"] for t in ("central_fc", "tied_fc"))
    ens_win = (f"The toroid does not cost less than the supercapacitor on any of {SEN['workload']['n']} synthetic traces." if ens_w == 0
               else f"The toroid costs less in {ens_w} of {2 * SEN['workload']['n']} cases of the synthetic traces.")
    cw = sum(c["smes"]["tco_musd"] < c["supercap_k1_5"] for c in SEN["controller"])
    ctl_win = f"The toroid costs less than the supercapacitor in {cw} of the {len(SEN['controller'])} controller cases."
    GR = SEN["grid_rule"]; gu = GR["normal_unfiltered"]
    bad = [k for k, g in GR.items() if g and not g["smes"]["feasible"]]
    rule_note = ("* The optimiser found no design that obeys all limits. The value is a lower limit, not a cost." if bad else "")
    min_s, max_c = min(smes_vals), max(sc_vals)
    win_note = (f"The lowest toroid cost (${min_s:.1f}M) is less than the highest supercapacitor cost (${max_c:.1f}M). Thus, the ranges overlap only at their ends."
                if min_s < max_c else "The ranges do not overlap.")
    tape_note = (f"To equal the central supercapacitor, the tape must cost ${cross_central:.1f}/m." if cross_central > 0 else
                 f"At a tape cost of zero, the toroid costs ${smes_free_tape:.1f}M. The central supercapacitor costs ${sc_c['tco_musd']:.1f}M. Thus, no tape price makes them equal.")
    tape_note += (f" To equal the most pessimistic supercapacitor, it must cost ${cross_worst:.1f}/m." if cross_worst > 0 else " No tape price equals the most pessimistic supercapacitor.")
    perfect_note = (f"This is {'more' if CONV + MAG_2035 - STRUCT / 2 - CRYO / 2 > sc_c['tco_musd'] else 'not more'} than the supercapacitor in total "
                    f"(${CONV + MAG_2035 - STRUCT / 2 - CRYO / 2:.1f}M against ${sc_c['tco_musd']:.1f}M).")
    NM = {"magnet_factor": "the magnet cost factor", "sc_usd_kwh": "the supercapacitor price"}


    def gs_sentence(t):
        g = GS[t]; lo, md, hi = g["diff_p5_p50_p95"]
        return (f"On the {'central' if t == 'central' else 'compliant'} duty, NbTi minus supercapacitor has a 5 %–95 % range of {lo:+.1f} to {hi:+.1f} $M, with a median of {md:+.1f}. "
                f"NbTi costs less in {100 * g['share_smes_lower']:.1f} % of {g['n']} samples.")


    gs_text = gs_sentence("central") + " " + gs_sentence("compliant") + " The ranges are assumptions. Thus, a share of the samples is not a probability."
    _dn = {"sc_usd_kwh": "the supercapacitor price", "mw": "the facility size", "cryo_usd_w": "the cryocooler price", "pcs_usd_kw": "the converter price", "nbti_usd_m_mm2": "the NbTi price", "fatigue_cycles": "the number of fatigue cycles", "steel_usd_kg": "the steel price"}
    _dr = list(WB["drivers_bottom_up"].items())[:2]
    wb_text = (f"With the bottom-up magnet cost, SMES costs less in {100 * WB['bottom_up']['all']['share']:.0f} % of the samples. With the 5 % quantile of built magnets, it costs less in {100 * WB['built_p5']['all']['share']:.0f} %. "
               f"With their median, it costs less in {round(WB['built_median']['all']['share'] * WB['n'])} of {WB['n']} samples. "
               f"The two strongest inputs of the bottom-up result are {_dn.get(_dr[0][0], _dr[0][0])} (rank coefficient {_dr[0][1]:+.2f}) and {_dn.get(_dr[1][0], _dr[1][0])} ({_dr[1][1]:+.2f}).")
    _wr = [json.loads(l) for l in (HERE / "wide_band.jsonl").read_text().splitlines()]
    _wq = [r for r in _wr if r["built_q5_tco"] < r["sc"]]
    _wn = [r["built_q5_tco"] < r["sc"] for r in _wr if r["built"]["E_MJ"] <= 2600]
    wb_lim = (f"Limits: {sum(r['built']['E_MJ'] > 2600 for r in _wq)} of the {len(_wq)} wins at the 5 % quantile store more than 2,600 MJ, the largest magnet in the cost data. "
              f"In the samples with a design in the data range, SMES costs less in {100 * sum(_wn) / len(_wn):.1f} %. Most of the wins need a conductor current of more than 10 kA, for which the model has no test data.")
    V.update(wb_n=str(WB["n"]), wb_text=wb_text, wb_lim=wb_lim, arc_nb=f1(_nb["tco_musd"]), arc_nbk=f1(_nbk["tco_musd"]), arc_mag=f"{_nb['empirical']['bottom_up_musd']:.1f}", arc_B=f1(_nb["info"]["B_peak_T"]),
             arc_E=f"{_nb['info']['E_MJ']:.0f}", arc_s=f"{_nb['s_min']:.2f}", arc_iron=f"{arc_best('E', 'NbTi_4K', 'central')['info']['iron_t']:,.0f}",
             arc_r1=f"{_nb['info']['dims_m'][0][0]:.2f}", arc_r2=f"{_nb['info']['dims_m'][0][1]:.2f}", arc_h=f"{_nb['info']['dims_m'][0][3] - _nb['info']['dims_m'][0][2]:.2f}",
             arc_km=f"{_nb['info']['cond_km_equiv']:.0f}", arc_struct={"steel": "co-wound steel", "cfrp": "a CFRP band"}[_nb["struct"]],
             bm_lo=f1(a0["built_p5"]), bm_md=f1(a0["built_median"]), bm_hi=f1(a0["built_p95"]), bm_tco=f1(_nb["tco_musd"] + 1.4 * (a0["built_median"] - a0["bottom_up"])),
             arc_tlo=f"{_nb['tco_musd'] + 1.4 * (a0['built_p5'] - a0['bottom_up']):.0f}", arc_thi=f"{_nb['tco_musd'] + 1.4 * (a0['built_p95'] - a0['bottom_up']):.0f}",
             be_c=f1(a0["break_even"]), be_k=f1(a1["break_even"]), dc_note=dc_note, conv_note=conv_note, verdict=verdict, arc_rule=arc_rule, arc_head=arc_head, break_note=break_note, ens_win=ens_win, ctl_win=ctl_win,
             rule_note=rule_note, win_note=win_note, tape_note=tape_note, perfect_note=perfect_note, gs_text=gs_text,
             gu_smes=f1(gu["smes"]["tco_musd"]), gu_sc=f1(gu["supercap_k1_5"]), gu_dsmes=f1(gu["smes"]["tco_musd"] - smes_c["tco_musd"]), gu_dsc=f1(gu["supercap_k1_5"] - sc_c["tco_musd"]),
             c_E=f"{C_BEST['E_range_MJ']:.0f}", c_pp=f1(C_BEST["grid_pp5_MW"]), slab=f1(round(smes_c["B_peak_T"], 1) ** 2 / (2 * 4e-7 * math.pi) / 1e6), sc_spread=f"{100 * (sc_c['cal_share']):.0f}",
             fitC=f"{FIT['ols']['C0']:.3f}", fitp=f"{FIT['ols']['p']:.3f}", fit40=f"{FIT['CPI'] * FIT['ols']['C0'] * 40 ** FIT['ols']['p']:.1f}", magx2=f"{MAG / SC_STORE['k1.5@12000']:.1f}")


    def figure(svg, cap, legend=""):
        """a chart that scrolls sideways on a phone, so that its labels stay readable"""
        return f'<figure class="chart"><div class="scroll" tabindex="0" role="group" aria-label="{cap.split(".")[0]}">{svg}</div>{legend}<figcaption>{cap}</figcaption></figure>'


    _ens, _, _ensleg = chart_ens().partition('<div class="legend">')
    FIGS = dict(
        chart_options=figure(chart_options(), "20-year cost of each option. The bar is the range of the sensitivity scenarios. The mark is the central case."),
        chart_stacks=figure(chart2, "Cost parts of the central case.", f'<div class="legend">{legend2}</div>'),
        chart_field=figure(chart_field(), "Wall power to remove the cycling loss, against the central field of the coil. The vertical axis is logarithmic."),
        chart_ens=figure(_ens, "20-year cost of the toroid and the supercapacitor on each synthetic trace, against its iteration period.", '<div class="legend">' + _ensleg),
        chart_magnet=figure(chart_magnet(), "Cost of the toroid when its magnet costs less. The converter part does not change.",
                            '<div class="legend"><span class="key"><i class="c-pcs"></i>Converter and controls</span><span class="key"><i class="c-tape"></i>Magnet: tape, steel, cryostat, cryocoolers, their maintenance and power</span></div>'))
    TPL = (HERE / "page_template.html").read_text()
    html = TPL
    for k, v in V.items():
        html = html.replace("{{" + k + "}}", str(v))
    html = (html.replace("{{chart_options}}", FIGS["chart_options"]).replace("{{chart_stacks}}", FIGS["chart_stacks"]).replace("{{basis_table}}", basis_table()).replace("{{wide_table}}", wide_table())
            .replace("{{rule_table}}", rule_table()).replace("{{break_table}}", break_table())
            .replace("{{winner_grid}}", winner_grid()).replace("{{chart_field}}", FIGS["chart_field"]).replace("{{ac_table}}", ac_table())
            .replace("{{ni_table}}", ni_table()).replace("{{floor_table}}", floor_table()).replace("{{tau_table}}", tau_table())
            .replace("{{sc_table}}", sc_table()).replace("{{chart_magnet}}", FIGS["chart_magnet"]).replace("{{downtime_table}}", downtime_table())
            .replace("{{ctl_table}}", ctl_table()).replace("{{ens_table}}", ens_table()).replace("{{chart_ens}}", FIGS["chart_ens"])
            .replace("{{weld_table}}", weld_table()).replace("{{arc_table}}", arc_table()))
    if "{{" in html:
        raise ValueError("unresolved page placeholder: " + html[html.index("{{"):html.index("{{") + 40])
    rendered = subprocess.run(
        ["node", str(Path(__file__).with_name("render_math.cjs")), "--json"],
        input=json.dumps({"html": html}), text=True, capture_output=True,
    )
    if rendered.returncode:
        raise ValueError("economics math rendering failed:\n" + rendered.stderr.strip())
    document = json.loads(rendered.stdout)
    return {"values": V, "values_json": json.dumps(V, indent=1), "html": document["html"], "body": document["body"]}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path)
    parser.add_argument("--json", action="store_true", help="return one rendered snapshot without writing files")
    args = parser.parse_args()
    if args.json == (args.output is not None):
        parser.error("select an output HTML path or --json")
    if not args.json:
        output = args.output.resolve()
        if output == output.with_name("page_values.json"):
            parser.error("standalone HTML and page_values.json require distinct output paths")
    result = render_economics()
    if args.json:
        print(json.dumps(result))
        return
    from page_publication import publish
    publish({output: result["html"], output.with_name("page_values.json"): result["values_json"]})
    print("wrote", args.output, len(result["html"]), "bytes")


if __name__ == "__main__":
    main()
