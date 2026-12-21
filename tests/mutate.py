"""Mutation check: break one line at a time in a copy of the code, and require that the tests fail.   python tests/mutate.py"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]
COPY_ITEMS = ('src', 'studies', 'sim', 'tests', 'releases', 'data', 'talks', 'docs', 'hooks',
              'README.md', 'pyproject.toml', 'rebuild.sh', '.gitignore',
              'uv.lock')

MUT = [
    ("src/smes/integrated/model.py", "(300 - T) / T / min", "(300 - T) / 300 / min"),
    ("src/smes/integrated/model.py", "return fat * (2e6 / N) ** (1 / 3)", "return fat * (2e6 / N) ** (1 / 5)"),
    ("src/smes/integrated/model.py", "2 * math.log(math.cosh(x)) - x * math.tanh(x) if", "math.log(math.cosh(x)) - x * math.tanh(x) / 2 if"),
    ("src/smes/integrated/model.py", "8960 * _cp_cu", "7960 * _cp_cu"),
    ("src/smes/integrated/model.py", "PCS_USD_PER_KW * rating_VA / 1e3\n\n", "PCS_USD_PER_KW * P_W / 1e3\n\n"),
    ("src/smes/integrated/architectures/axisym.py", "np.log(8 * r / g) - 2.0", "np.log(8 * r / g) - 1.75"),
    ("src/smes/integrated/architectures/axisym.py", "(a * a - rho * rho - dz * dz)", "(a * a + rho * rho - dz * dz)"),
    ("src/smes/integrated/architectures/axisym.py", "0.2235 * (dr + dz)", "0.2235 * (dr + dr)"),
    ("src/smes/integrated/architectures/axisym.py", "pre * dz / rho *", "pre * dz / a *"),
    ("src/smes/integrated/architectures/archs.py", 'duty["E_u"] / (1 - S_MIN**2)', 'duty["E_u"] / (1 - S_MIN)'),
    ("src/smes/integrated/architectures/archs.py", "NI = math.sqrt(E_inst / E1)", "NI = E_inst / E1"),
    ("src/smes/integrated/economics/ai_smoothing.py", "E -= Ps[n] * dt", "E -= 0.5 * Ps[n] * dt"),
    ("src/smes/integrated/economics/ai_smoothing.py", "e = -np.cumsum(Ps) * dt", "e = -2 * np.cumsum(Ps) * dt"),
    ("src/smes/integrated/economics/wide_band.py", "l_b + math.log(p[\"ac_loss\"])", "l_b"),
    ("src/smes/integrated/model.py", 'inv = 0.0 if settings.PCS_BASIS == "dcbus" else', 'inv = 0.0 if settings.PCS_BASIS in ("dcbus", "whole") else'),
    ("src/smes/integrated/architectures/archs.py", "n_joints=len(coils) * (ns + 1)", "n_joints=2 * len(coils)"),
    ("src/smes/integrated/architectures/common.py", "(x * x if x < 1 else 1.0)", "(x if x < 1 else 1.0)"),
]


def _stage(dst: Path) -> None:
    for d in COPY_ITEMS:
        src = R / d
        target = dst / d
        target.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, target, ignore=shutil.ignore_patterns("node_modules", "*.html", "__pycache__", "*.pkl", "wheels", "cerngetdp"))
        else:
            shutil.copy(src, target)


    subprocess.run(['git', 'init', '-q', str(dst)], check=True)


# Baseline guard: unmutated copy MUST pass unittest, preventing false-positive kills from missing files.
with tempfile.TemporaryDirectory() as t:
    _stage(Path(t))
    base = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-f"], cwd=t, env=dict(os.environ, PYTHONPATH=str(Path(t) / "src")), capture_output=True, text=True)
    if base.returncode != 0:
        sys.stderr.write("BASELINE FAILED IN STAGED COPY (cannot trust mutation results):\n" + base.stderr + base.stdout)
        sys.exit(2)

surv = 0
for f, a, b in MUT:
    with tempfile.TemporaryDirectory() as t:
        _stage(Path(t))
        p = Path(t) / f; s = p.read_text(); assert a in s, (f, a); p.write_text(s.replace(a, b, 1))
        dead = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-f"], cwd=t, env=dict(os.environ, PYTHONPATH=str(Path(t) / "src")), capture_output=True).returncode != 0
    surv += not dead; print("killed  " if dead else "SURVIVED", f, a, flush=True)
sys.exit(surv)
