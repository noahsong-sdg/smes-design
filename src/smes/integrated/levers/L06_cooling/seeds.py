"""Seed-noise check for the orbital_dc temperature result: DE seeds 2-4 at T = 20, 30, 40 K (cryocooler mode)."""
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = evidence_dir("L06_cooling")
from smes.integrated.levers.L06_cooling import cooling as C  # noqa: E402

if __name__ == "__main__":
    jobs = [("orbital_dc", T, "cryo", "-", s) for T in (20, 30, 40) for s in (2, 3, 4)]
    jobs += [("ai_smoothing", T, "cryo", "-", s) for T in (20, 25) for s in (2, 3)]
    with Pool(8) as p:
        res = p.map(C.run, jobs)
    (output_path(Path(HERE / "seeds.json").name)).write_text(json.dumps(res, indent=1, default=float))
