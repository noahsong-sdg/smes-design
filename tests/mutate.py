"""Mutation check: break one line at a time in a copy of the code, and require that the tests fail.   python tests/mutate.py"""
import shutil, subprocess, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]
MUT = [("integrated/model.py", "(300 - T) / T / min", "(300 - T) / 300 / min"), ("integrated/model.py", "return fat * (2e6 / N) ** (1 / 3)", "return fat * (2e6 / N) ** (1 / 5)"),
       ("integrated/model.py", "2 * math.log(math.cosh(x)) - x * math.tanh(x) if", "math.log(math.cosh(x)) - x * math.tanh(x) / 2 if"), ("integrated/model.py", "8960 * _cp_cu", "7960 * _cp_cu"),
       ("integrated/model.py", "PCS_USD_PER_KW * rating_VA / 1e3\n\n", "PCS_USD_PER_KW * P_W / 1e3\n\n"), ("integrated/architectures/axisym.py", "np.log(8 * r / g) - 2.0", "np.log(8 * r / g) - 1.75"),
       ("integrated/architectures/axisym.py", "(a * a - rho * rho - dz * dz)", "(a * a + rho * rho - dz * dz)"), ("integrated/architectures/axisym.py", "0.2235 * (dr + dz)", "0.2235 * (dr + dr)"),
       ("integrated/architectures/axisym.py", "pre * dz / rho *", "pre * dz / a *"), ("integrated/architectures/archs.py", "duty[\"E_u\"] / (1 - S_MIN**2)", "duty[\"E_u\"] / (1 - S_MIN)"),
       ("integrated/architectures/archs.py", "NI = math.sqrt(E_inst / E1)", "NI = E_inst / E1"), ("integrated/economics/ai_smoothing.py", "E -= Ps[n] * dt", "E -= 0.5 * Ps[n] * dt"),
       ("integrated/economics/ai_smoothing.py", "e = -np.cumsum(Ps) * dt", "e = -2 * np.cumsum(Ps) * dt")]
surv = 0
for f, a, b in MUT:
    with tempfile.TemporaryDirectory() as t:
        for d in ("integrated", "tests", "reliability.py", "out/tape_band.json"):
            (Path(t) / d).parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(R / d, Path(t) / d, ignore=shutil.ignore_patterns("node_modules", "*.html")) if (R / d).is_dir() else shutil.copy(R / d, Path(t) / d)
        p = Path(t) / f; s = p.read_text(); assert a in s, (f, a); p.write_text(s.replace(a, b, 1))
        dead = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-f"], cwd=t, capture_output=True).returncode != 0
    surv += not dead; print("killed  " if dead else "SURVIVED", f, a, flush=True)
sys.exit(surv)
