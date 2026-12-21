"""Design change 2 and L1 (LIMITS.md): one converter model for both sides, time domain, with junction temperature and wear.

Duty: square power +P / -P, each for t. SMES: coil current between s and 1, two devices conduct at all times (two-quadrant chopper of a series valve).
Supercapacitor: voltage swing of the cheapest bank of duty_map, boost half-bridge, one device conducts at all times plus a choke. The same grid inverter on both.
Device data (data sheets): Si FZ1500R33HE3 at 150 C: VCE 3.15 V, VF 2.65 V at 1,500 A, 25 C 2.55/3.10 V; Eon + Eoff + Erec 7.15 J at 1,800 V; Rth j-c 8.5 and c-h 11 K/kW (IGBT).
SiC FMF800DC-66BEW: VDS 3.45 V at 800 A 150 C (25 C: 1.60); 0.34 J + 0.006 J at 1,800 V; Rth 22.5 + 22.5 K/kW; its transient terms.
ASSUMED: IGCT 4.5 kV class, 2,800 V working, 1.15 V + 0.65 mohm at 2,000 A, 20 J; Rth 8.5 + 3 K/kW; threshold of the IGBT is half of its drop; switching 500 Hz (chopper), 1,080 Hz
(inverter); heatsink-to-water 40 C; choke 0.3 %; the thermal terms of the Si module scale from SiC. Wear: CIPS08 original coefficients, NOT valid below about 30 K swing: there
the model is an extrapolation and the true life is longer (elastic). Cost of oversize: valves are ASSUMED 30 % of the converter price.
"""

from smes.exploration.files import open_input, open_output
import json
import math
import sys
import numpy as np
from smes.exploration import duty_map as D

P = 1e8

T = "IGBT chip and diode chip are separate: the direction of power moves the loss from one to the other. A MOSFET conducts in the two directions."

DEV = dict(Si=dict(I=1500, V=1800, v=lambda i, T: (.5 + .5 * i) * (2.55 + .6 * (T - 25) / 125), vd=lambda i, T: (.5 + .5 * i) * (3.1 - .45 * (T - 25) / 125), e=5.2, er=1.95, jc=8.5e-3, ch=11e-3, jd=15.5e-3, cd=13e-3, price=1.),
           SiC=dict(I=800, V=1800, v=lambda i, T: (1.6 + 1.85 * (T - 25) / 125) * i, vd=None, e=.346, er=0, jc=22.5e-3, ch=22.5e-3, price=3.),
           IGCT=dict(I=2000, V=2800, v=lambda i, T: 1.15 + 1.3 * i, vd=lambda i, T: 1.3 + 1.3 * i, e=15., er=5., jc=8.5e-3, ch=3e-3, jd=12e-3, cd=5e-3, price=1.))

RI = np.array([.0078, .1975, .3553, .4393])

TI = np.array([1e-4, .7324, .0381, .1698])

def wave(kind, dev, t, s, over, dt, cyc=6, vsi=False, ratio=2.):
    """Hottest chips of one valve position. ratio: voltage swing of the supercapacitor. Returns plant loss (fraction of P), largest swing and peak."""
    d = DEV[dev]; n = int(round(2 * t / dt)); tt = (np.arange(n) + .5) * dt; up = tt < t; x = np.where(up, tt / t, 2 - tt / t)
    if vsi: cur = np.full(n, 2 / math.pi * .9); nd, fsw, scale = 1, 1080, 2 * 2 / math.sqrt(3); chips = [(.5, .353 * np.where(up, 1, -1))]
    elif kind == "smes": cur = np.sqrt(s * s + (1 - s * s) * x); nd, fsw, scale = 2, 500, 1 / s; chips = [(.5, .5 * np.where(up, 1, -1) * s / cur)]
    else: v = np.sqrt(1 + (ratio ** 2 - 1) * x) / ratio; cur = 1 / ratio / v; nd, fsw, scale = 1, 500, ratio; chips = [(None, (.95 * v, up)), (None, (1 - .95 * v, ~up))]
    c, loss, pk, sw = d["I"] * d["V"], 0., 0., 0.
    for base, a in chips:                                                                      # a position: transistor fraction ft, diode fraction fd; switching goes to the transistor and its opposite diode
        if base: ft = base + a; fd = 1 - ft; st = np.clip(a / .5, 0, 1) if kind != "smes" or vsi else .5 + a; sd = 1 - st
        else: f, on = a; ft, fd = np.where(on, f, 0), np.where(on, 0, f); st, sd = on * 1., 1. - on
        if vsi: st, sd = up * .5, ~up * .5
        if kind == "smes" and not vsi: st, sd = .5 * np.where(up, 1, 0) + 0., .5 * np.where(up, 0, 1)      # each half-cycle of the PWM switches one of the two positions
        if d["vd"] is None: ch = [(np.ones(n) * (ft + fd), (st + sd), d["v"], d["e"], d["jc"], d["ch"])]
        else: ch = [(ft, st, d["v"], d["e"], d["jc"], d["ch"]), (fd, sd, d["vd"], d["er"], d["jd"], d["cd"])]
        for fr, ss, vf, e, jc, rc in ch:
            X, Th, rec, tot = np.zeros(4), 60., [], 0.; i = cur / over; ext = math.exp(-dt / 5.); exj = np.exp(-dt / TI)
            q0 = np.mean(fr * i * d["I"] * np.vectorize(vf)(i, 100.) + ss * e * fsw * i); Th = 40 + q0 * rc; X = q0 * jc * RI
            for k in range(cyc * n):
                j = k % n; Tj = Th + X.sum(); w = fr[j] * d["I"] * i[j] * vf(i[j], min(max(Tj, 25), 200)) + ss[j] * e * fsw * i[j]
                if not Tj < 1e3: return None
                X = w * jc * RI + (X - w * jc * RI) * exj; Th = 40 + w * rc + (Th - 40 - w * rc) * ext
                if k >= (cyc - 1) * n: rec.append(Th + X.sum()); tot += w
            loss += tot / n * (d["V"] and 1); pk = max(pk, max(rec)); sw = max(sw, max(rec) - min(rec))
    return dict(loss=float(loss * nd * scale * over / c), Tj_max=float(pk), dT=float(sw))

def wear(dT, Tjmax, t_on, I=1500 / 24 * .1):
    """CIPS08: K dT^b1 exp(b2/(Tmin+273)) t_on^b3 I^b4 V^b5 D^b6 (10 A per bond foot, 33, 400 um). t_on 1 to 15 s."""
    return 2.03e14 * dT ** -4.416 * math.exp(1285 / (Tjmax - dT + 273)) * min(max(t_on, 1.), 15.) ** -.463 * 10 ** -.716 * 33 ** -.761 * 400 ** -.5

def swing(t, N, low):
    """Voltage ratio of the cheapest supercapacitor bank of duty_map: the same search, with the bank size and the ratio kept."""
    keep, tot = [], D.total
    def spy(*a): v = tot(*a); keep.append((v, a[4] / a[3])); return v
    D.total = spy; D.supercap(P, t, N, low); D.total = tot; return min(keep)[1]

def main():
    out = {}
    cell = dict(A=(3., 1e8, .6), B=(1., 1e8, .7))
    des = json.load(open_input("lim_design.json"))["T"]
    for n, (t, N, _) in cell.items():
        s = des[f"{n} T central 800"]["x"]["s"]
        rat = out[n] = swing(t, N, False); print(n, "supercapacitor voltage ratio central %.3f low %.3f" % (rat, swing(t, N, True)))
        for dev in DEV:
            for kind in ("smes", "sc", "vsi"):
                row = []
                for over in (.8, 1., 1.25, 1.5, 2., 3., 4., 6., 8., 12.):
                    z = wave("smes" if kind == "vsi" else kind, dev, t, s, over, t / 200, vsi=kind == "vsi", ratio=rat, cyc=max(4, int(8 / t)))
                    if z: z.update(over=over, life=wear(max(z["dT"], .1), z["Tj_max"], t)); row.append(z)
                chk = wave("smes" if kind == "vsi" else kind, dev, t, s, 1.5, t / 400, vsi=kind == "vsi", ratio=rat, cyc=max(4, int(8 / t))); a = next(z for z in row if z["over"] == 1.5); d1 = max(abs(chk["loss"] / a["loss"] - 1), abs(chk["Tj_max"] / a["Tj_max"] - 1), abs(chk["dT"] / max(a["dT"], 1) - 1) if a["dT"] > 1 else 0)
                th = min((z["over"] for z in row if z["Tj_max"] < 125), default=None); li = min((z["over"] for z in row if z["Tj_max"] < 125 and z["life"] > N), default=None); el = min((z["over"] for z in row if z["Tj_max"] < 125 and z["dT"] < 30), default=None); o = next((z for z in row if z["over"] == th), None)
                out[f"{n} {dev} {kind}"] = dict(s=s, rows=row, step_check=d1, over_thermal=th, over_wear=li, over_elastic=el); pick = lambda v: next((round(100 * z["loss"], 3) for z in row if z["over"] == v), None)
                print(n, dev, kind, "s %.2f" % s, "thermal", th, "dT<30K", el, "wear", li, "loss % at these", pick(th), pick(el), pick(li), "dT", o and round(o["dT"], 1), "Tj", o and round(o["Tj_max"]), "step %.4f" % d1, flush=True)
    usd = lambda frac: frac * P / 1e3 * 8760 * .1 * 20 / 1e6
    out["money"] = {}
    for n, (t, N, _) in cell.items():
        s = des[f"{n} T central 800"]["x"]["s"]; pcs = .25 * P * 1e-6 * 1.56 * 1.4
        for dev in DEV:
            for crit in ("over_thermal", "over_elastic", "over_wear"):
                r = {}
                for kind in ("smes", "sc", "vsi"):
                    e = out[f"{n} {dev} {kind}"]; o = e[crit]
                    if o is None: r = None; break
                    share = .3 * pcs * .3 / s if kind == "smes" else .3 * pcs * .3 * out[n] if kind == "sc" else .7 * pcs * .3
                    base = out[f"{n} Si {kind}"]["over_thermal"]; z = next(q for q in e["rows"] if q["over"] == o); ch = .003 if kind == "sc" else 0
                    r[kind] = usd(z["loss"] + ch) + share * (o / base * DEV[dev]["price"] - 1)
                out["money"][f"{n} {dev} {crit}"] = r and dict(smes=r["smes"] + r["vsi"], sc=r["sc"] + r["vsi"], diff=r["smes"] - r["sc"]); print(n, dev, crit, r and {k: round(v, 1) for k, v in out["money"][f"{n} {dev} {crit}"].items()})
    for n, (t, N, _) in cell.items():          # difference in the base model
        s = des[f"{n} T central 800"]["x"]["s"]; print(n, "base model loss difference SMES - supercapacitor $M %.2f" % usd(.00333 / s * math.sqrt(.5 * (1 + s * s)) - .005))
    json.dump(out, open_output("lim_converter.json", "w"), indent=1)

if __name__ == '__main__':
    main()
