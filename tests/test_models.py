"""Tests against results that do not come from this project's code (closed forms, published standards, independent integration).
python -m unittest discover -s tests       (approximately 30 s; no Docker)
`tests/mutate.py` breaks one line at a time and shows that a test fails."""
import math, sys, unittest
from pathlib import Path
import numpy as np
from scipy.integrate import quad, dblquad

R = Path(__file__).resolve().parents[1]
for p in (".", "integrated/economics", "integrated/architectures", "integrated"):   # integrated/model.py before the CAD model.py
    sys.path.insert(0, str(R / p))
from smes.integrated import model as M; from smes.integrated.architectures import axisym as X; from smes.integrated.economics import ai_smoothing as A; from smes.integrated.architectures import common as C; from smes.integrated.architectures import archs as AR
MU0 = 4e-7 * math.pi


class Physics(unittest.TestCase):
    def near(s, a, b, tol): s.assertLess(abs(a / b - 1), tol, f"{a} against {b}")

    def test_mutual_is_neumann_integral(s):
        a, b, d = 0.7, 1.1, 0.3
        v = quad(lambda t: math.cos(t) / math.sqrt(a*a + b*b + d*d - 2*a*b*math.cos(t)), 0, math.pi)[0] * MU0 * a * b
        s.near(float(X._mutual(a, b, d)), v, 1e-8)

    def test_field_is_biot_savart(s):
        c = dict(r=np.array([1.0]), z=np.array([0.2]), w=np.array([1e6])); p, z = 0.6, 0.5; h = z - 0.2
        k = MU0 * 1e6 / (4 * math.pi)
        Br = 2 * k * quad(lambda t: h * math.cos(t) / (1 + p*p + h*h - 2*p*math.cos(t))**1.5, 0, math.pi)[0]
        Bz = 2 * k * quad(lambda t: (1 - p*math.cos(t)) / (1 + p*p + h*h - 2*p*math.cos(t))**1.5, 0, math.pi)[0]
        br, bz = X.field([c], np.array([p]), np.array([z])); s.near(br[0], Br, 1e-8); s.near(bz[0], Bz, 1e-8)

    def test_thick_solenoid_centre(s):
        r1, r2, h, J = 1.0, 1.3, 0.8, 1e7
        want = MU0 * J * h * math.log((r2 + math.hypot(r2, h)) / (r1 + math.hypot(r1, h)))
        c = X.coil(r1, r2, -h, h, J * (r2 - r1) * 2 * h, 576); s.near(X.field([c], np.array([0.]), np.array([0.]))[1][0], want, 1e-3)

    def test_energy_is_flux_work(s):           # ring self term against the closed form of Maxwell/Weinstein in the small-section limit
        a, w = 1.0, 0.02; c = X.coil(a - w/2, a + w/2, -w/2, w/2, 1.0, 1)
        s.near(2 * X.energy([c]), MU0 * a * (math.log(8 * a / (0.2235 * 2 * w)) - 2), 1e-9)
        s.near(2 * X.energy([X.coil(a - w/2, a + w/2, -w/2, w/2, 1.0, 400)]), MU0 * a * (math.log(8 * a / (0.2235 * 2 * w)) - 2), 2e-3)

    def test_flat_cell_gmd(s):                 # section 0.04 x 0.02 m: the GMD must use both sides
        s.near(2 * X.energy([X.coil(.98, 1.02, -.01, .01, 1.0, 1)]), MU0 * (math.log(8 / (0.2235 * .06)) - 2), 1e-9)

    def test_brandt_limits(s):
        Ic, w = 100., 4e-3; Bd = MU0 * Ic / w / math.pi
        x = 50; s.near(M.brandt_q(Ic, w, x * Bd), Ic * w * Bd * (x - 2 * math.log(2)), 1e-9)                   # full penetration
        x = 0.01; s.near(M.brandt_q(Ic, w, x * Bd), w * Ic * Bd * x**4 / 6, 1e-3)                               # low field, x^4/6
        s.near(M.brandt_q(Ic, w, 299.9 * Bd), M.brandt_q(Ic, w, 300.1 * Bd), 2e-3)                               # no step at the branch

    def test_iiw(s):
        s.near(M.iiw_allow(2e6), 90, 1e-9); s.near(M.iiw_allow(1e7), 90 * 5 ** (-1/3), 1e-9); s.near(M.iiw_allow(1e8) / M.iiw_allow(1e7), 10 ** (-1/22), 1e-9)

    def test_copper_handbook(s):               # OFHC copper: cp(300 K) 385, cp(77 K) 195 J/kg K; rho(293 K) 1.68e-8, RRR by definition
        s.near(M._cp_cu(300), 385, .02); s.near(M._cp_cu(77), 195, .05); s.near(M._rho_cu(293.0), 1.71e-8, .03)
        s.near(M._rho_cu(293.0) / M._rho_cu(4.0), M.RRR, .12)

    def test_hot_spot_is_an_energy_balance(s):
        A_, m = 3.2e-6, 1e6; T = 20.0; n = 100000
        for _ in range(n): T += m / n * M._rho_cu(T) / (A_**2 * 8960 * M._cp_cu(T))
        s.near(M.t_hot(m, A_), T, 2e-3)

    def test_carnot_is_a_floor(s):
        for T in (4.2, 20, 60): s.assertGreater(M.cryo_wpw(1e6, T), (300 - T) / T)

    def test_converter(s):
        s.near(M.pcs_usd(20e6, 20e6), 250 * 20e3, 1e-9); s.near(M.pcs_usd(20e6, 40e6), 175 * 20e3 + 75 * 40e3, 1e-9)

    def test_coil_energy_matches_request(s):   # the solenoid evaluator must store E_u / (1 - s^2)
        d = dict(E_u=20e6, P=10e6, app=dict(M.APPS["ai_smoothing"], thru_kWh_yr=0, s_table_bean=(np.array([.3, .95]), np.zeros(2))), share=1)
        x = dict(r1=.9, alpha=1.3, beta=.5, I_kA=8, A_cu_mm2=20, n_sect=2, V_kV=5, n_fil=10, s_min=.6)
        r = AR.evaluate_solenoid(x, d, "NbTi_4K", "steel"); s.near(r["E_MJ"], 20 / (1 - .36), 1e-9)
        c = AR._geometry(x, False); c[0]["w"] *= r["NI_MA"] * 1e6; s.near(X.energy(c) / 1e6, r["E_MJ"], 1e-9)


class Duty(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.d = A.make_duty(rack=True)

    def test_ramp_and_power_balance(s):        # a constant load needs no storage
        d = A.make_duty(rack=True, trace=np.full(len(A.T), .7)); s.assertLess(d["E_range_MJ"], .5)

    def test_step_response(s):                 # linear controller: E(t) = -P/(k-w) (exp(-wt) - exp(-kt)) for a small load step
        u = np.where(A.T < 600, .5, .55); d = A.make_duty(trace=u); w = 2 * math.pi * .2; k = A.SOC_GAIN_PER_HZ * .2
        t = np.linspace(0, 20, 20001); want = np.ptp(1e6 / (k - w) * (np.exp(-w * t) - np.exp(-k * t))) / 1e6
        s.assertLess(abs(d["E_range_MJ"] / want - 1), .02)

    def test_bigger_ramp_needs_less(s):
        s.assertLess(A.make_duty(rack=True, fc=.4, ramp=40e6)["E_range_MJ"], s.d["E_range_MJ"])

    def test_sine_storage(s):                  # store energy of a sine load of amplitude P at f >> fc: peak-to-peak P / (pi f)
        f = 2.0; d = A.make_duty(trace=.5 + .2 * np.sin(2 * np.pi * f * A.T)); e = d["_e"][-60000:] / 1e6
        s.assertLess(abs(np.ptp(e) / (4.0 / (math.pi * f)) - 1), .03)

    def test_supercap_life_moves_with_depth(s):
        a = A.supercap(s.d, 12000, "k1"); b = A.supercap(s.d, 12000, "Vonly"); s.assertLessEqual(b["tco_musd"], a["tco_musd"] + 1e-9)


class Corners(unittest.TestCase):
    def test_rectangle_gmd(s):                 # 0.2235(a+b) against direct integration for a square
        f = lambda y, x: 4 * (1 - x) * (1 - y) * .5 * math.log(x * x + y * y + 1e-300)
        s.assertLess(abs(math.exp(dblquad(f, 0, 1, 0, 1)[0]) / .447 - 1), 2e-3)


if __name__ == "__main__": unittest.main()
