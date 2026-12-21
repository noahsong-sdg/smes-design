"""L6 (LIMITS.md): 4,000 paired samples, 100 MW 3 s 1e8 cycles (A) and 1 s (B). Shared: converter price, contingency and BOP, energy price, maintenance. All bands ASSUMED
except the built-magnet fit. SMES designs are fixed: option T (0.8 kW/m2) and cable-in-conduit (10 ms). Competitors: the lowest of supercapacitor (price 6 to 16 k$/kWh, cycle
exponent 1.5 to 2, 0.5 to 2 million full cycles), film capacitor ($0.03 to 0.20/J), flywheel and battery (between low and central)."""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
import numpy as np
from smes.exploration import best
from smes.exploration import best_repair as R
from smes.exploration import lim_cicc as K
from smes.exploration import duty_map as D

C, M = R.C, R.M

def sc_(P, t, N, usd, k, Nf, *, total_fn=D.total, conv_fn=D.conv):
    return D.supercap(P, t, N, False, prices=(usd, k, Nf),
                      storage_grid=(2, 60, 60), total_fn=total_fn, conv_fn=conv_fn)

def smes(d, P, t, N, z, kind, built, built_fit=None):
    intercept, spread = built_fit if built_fit is not None else (D.a_, D.sd)
    x = np.array([[v] for v in d['x'].values()])
    s = d['x']['s']
    m = round(d['x'].get('m', d['x'].get('n_w', 1)))
    p = np.array(d['parts'])
    usdm = p[0] * z['wire'] + p[1] * z['cu'] + p[2] * z['st'] + p[3] * z['cryo'] + p[4] + p[5] * (z['wind'] if kind == 'cic' else z['g10']) + (p[6] * z['wind'] if len(p) > 6 else 0)
    if built:
        usdm = max(usdm, 0) * 0 + D.fit.CPI * math.exp(intercept + D.b_ * math.log(d['E'] / 1000000.0) + spread * z['zb']) * 1000000.0 / C.MULT
    pcs0 = 0.7 * 0.25 * P + 0.3 * 0.25 * P / s
    other = d['capex'] / C.MULT - sum(p) - pcs0 - M.CONTROLS_USD - M.SECTION_USD * m
    cap = z['mult'] * (usdm + pcs0 * z['pcs'] + M.CONTROLS_USD + M.SECTION_USD * m * z['pcs'] + other * z['aux'])
    conv = (d.get('conv') or M.CHOP_LOSS * P / s * math.sqrt(0.5 * (1 + s * s)) + M.INV_LOSS * 2 * P * t * N / 20 / 3600000.0 / 8.76 + 0) * z['closs']
    c0 = d.get('conv') or M.CHOP_LOSS * P / s * math.sqrt(0.5 * (1 + s * s)) + M.INV_LOSS * 2 * P * t * N / 20 / 3600000.0 / 8.76
    rest = (d['tco'] - d['capex']) / 20 - 0.02 * d['capex'] - (d['wp'] + c0) * 0.876
    return cap + 20 * ((d['wp'] * z['ac'] + conv) * 8.76 * z['e'] + z['om'] * cap + rest * z['aux'])

def comp(P, t, N, z):
    def accounting(c0, rep, op, power, rating):
        cap = z['mult'] * (c0 + M.pcs_usd(power, rating) * z['pcs'] + M.CONTROLS_USD)
        return cap + z['mult'] * rep + 20 * (op * z['e'] / .1 * 1. + z['om'] * cap)
    conversion = lambda *args: D.conv(*args) * z['closs']
    def interpolate(fn):
        low = fn(P, t, N, True, total_fn=accounting, conv_fn=conversion)
        central = fn(P, t, N, False, total_fn=accounting, conv_fn=conversion)
        return math.exp(math.log(low) * (1 - z['u']) + math.log(central) * z['u'])
    return dict(supercap=sc_(P, t, N, z['scp'], z['sck'], z['scn'],
                            total_fn=accounting, conv_fn=conversion),
                film=interpolate(D.film), flywheel=interpolate(D.flywheel),
                battery=interpolate(D.battery))

def main(output_name='lim_uncert.json', built_fit=None):
    rng = np.random.default_rng(1)
    n = 4000
    ln = lambda lo, hi: np.exp(rng.uniform(math.log(lo), math.log(hi), n))
    Z = dict(pcs=ln(.5, 1.6), mult=rng.uniform(1.3, 1.9, n), e=ln(.05, .15), om=rng.uniform(.01, .03, n), closs=ln(.6, 1.5), wire=ln(.6, 2), cu=ln(.8, 1.4), st=ln(.7, 2), cryo=ln(.5, 2.5), g10=ln(.5, 2), wind=ln(.25, 3.5), aux=ln(.6, 2.), ac=ln(.7, 2.), zb=rng.standard_normal(n), scp=ln(6e3, 16e3), sck=rng.uniform(1.5, 2, n), scn=ln(.5e6, 2e6), u=rng.uniform(0, 1, n))
    out = {}
    for (nm, (P, t, N)) in best.CELLS.items():
            dT = json.load(open_input('lim_design.json'))['T'][f'{nm} T central 800']
            dC = json.load(open_input('lim_cicc.json'))[f'{nm} ntau 10 ms central 800']
            res = []
            for i in range(n):
                z = {k: float(v[i]) for (k, v) in Z.items()}
                c = comp(P, t, N, z)
                res.append([smes(dT, P, t, N, z, 'T', False), smes(dT, P, t, N, z, 'T', True, built_fit), smes(dC, P, t, N, z, 'cic', False), smes(dC, P, t, N, z, 'cic', True, built_fit), *c.values()])
            A = np.array(res) / 1000000.0
            low = A[:, 4:].min(1)
            o = out[nm] = {}
            one = {k: 1.0 for k in Z} | dict(mult=C.MULT, e=0.1, om=0.02, zb=0.0)
            print(nm, 'check at central:', smes(dT, P, t, N, one, 'T', False) / 1000000.0, dT['tco'] / 1000000.0, smes(dC, P, t, N, one, 'cic', False) / 1000000.0, dC['tco'] / 1000000.0, sc_(P, t, N, 12000.0, 1.5, 1000000.0) / 1000000.0, D.supercap(P, t, N, False) / 1000000.0)
            for (j, k) in enumerate(('T', 'T built', 'cic 10 ms', 'cic 10 ms built')):
                win = A[:, j] < low
                o[k] = dict(p=float(win.mean()), halves=[float(win[:n // 2].mean()), float(win[n // 2:].mean())], per={q: float((A[:, j] < A[:, 4 + i]).mean()) for (i, q) in enumerate(('supercap', 'film', 'flywheel', 'battery'))}, quant=list(np.percentile(A[:, j], (5, 50, 95))))
                print(nm, k, o[k])
            o['lowest'] = {q: float((A[:, 4:].argmin(1) == i).mean()) for (i, q) in enumerate(('supercap', 'film', 'flywheel', 'battery'))}
            o['low_quant'] = list(np.percentile(low, (5, 50, 95)))
            from scipy.stats import spearmanr
            o['drivers'] = sorted(((k, float(spearmanr(v, A[:, 0] - low)[0])) for (k, v) in Z.items()), key=lambda q: -abs(q[1]))[:7]
            print(o['lowest'], o['low_quant'], o['drivers'], flush=True)
    json.dump(out, open_output(output_name, 'w'), indent=1, default=float)

if __name__ == '__main__':
    main()
