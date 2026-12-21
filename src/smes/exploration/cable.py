"""Cable of the sweep winners (so far) and of the duty-map winners: Rutherford cable, coupling loss between strands, stability.

Strand 0.8 mm, two layers, 100 mm twist pitch, interstrand resistance Rc 20 (low) / 100 (central) / 1000 uohm (coated). ASSUMED.
Loss: Wilson, P = (1/120) (dB/dt)^2 / Rc (c/b) N (N - 1) p, W per m3 of cable, field perpendicular to the wide face.
Stekly number: rho I^2 / (A_cu h P_w (Tc - T0)); h = 1500 W/m2/K (pool boiling recovery), half of the cable perimeter wet. ASSUMED.
"""

from smes.exploration.files import open_input, open_output
import json
import math
import numpy as np
from smes.exploration import solfast as S

RHO = 1.6e-8 / 100 + 5e-11 * 5

def one(nm, I, Acond, Acu, B, dBdt_rms, Vc, model_W, s):
    Ast = math.pi * 0.0008 ** 2 / 4
    N = max(2, math.ceil(Acond / Ast))
    w = N * 0.0008 / 2 * 1.05
    b = 0.00075
    c = w / 2
    p = 0.1
    row = dict(name=nm, I_kA=I / 1000.0, strands=N, width_mm=w * 1000.0)
    for Rc in (2e-05, 0.0001, 0.001):
        row[f'coupling_W_Rc{Rc * 1000000.0:g}u'] = dBdt_rms ** 2 / Rc / 120 * (c / b) * N * (N - 1) * p * Vc
    row['model_loss_W'] = model_W
    per = 0.5 * (2 * w + 0.003)
    T_c = 9.2 * (1 - B / 14.5) ** 0.59
    row['stekly_no_added_copper'] = RHO * I * I / (Acond * 2 / 3 * 1500 * per * (T_c - 4.2))
    row['stekly'] = RHO * I * I / ((Acond * 2 / 3 + Acu) * 1500 * per * (T_c - 4.2))
    k = 2.45e-08 * 5.5 / RHO
    J = I / (Acond + Acu)
    dT = max((T_c - 4.2) * (1 - S.A.LOAD_FRAC), 0.05)
    l = math.sqrt(2 * k * (T_c - 4.2) / (J * J * RHO))
    row['MQE_mJ'] = (Acond + Acu) * l * 3000 * dT * 1000.0 * 2
    return row

def main():
    out = []
    rows = [json.loads(q) for q in open_input('wide_band.jsonl')]
    win = [r for r in rows if r["bu"]["viol"] < .01 and r["bu"]["tco"] < r["sc"]]
    Ic = np.array([r["bu"]["x"]["I_kA"] for r in win])
    print("sweep rows", len(rows), "SMES wins", len(win), "I > 10 kA:", int((Ic > 10).sum()), "max", Ic.max() if len(Ic) else None)
    for r in duty if (duty := json.load(open_input('duty_map_same.json'))['rows']) else []:
            s = r['smes_bottom_up']
            if s['tco'] / 1000000.0 >= min((r[k][0] for k in ('supercap', 'film', 'flywheel', 'battery'))):
                continue
            ds = 1 - s['x'][7]
            f = min(0.5 / r['t'], 1000.0)
            out.append(one('%g MW %g s %.0e' % (r['P'] / 1000000.0, r['t'], r['N']), s['x'][3] * 1000.0, s['Ac'], s['x'][4] * 1e-06, s['B'], s['B'] * 0.5 * ds * 2 * f * (r['N'] * 2 * r['t'] / 631000000.0) ** 0.5, s['Vc'], s['Wac'], s['x'][7]))
    for r in out: print({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})
    json.dump(dict(rows=out, sweep=dict(n=len(rows), wins=len(win), over10kA=int((Ic > 10).sum()))), open_output("cable.json", "w"), indent=1)

if __name__ == '__main__':
    main()
