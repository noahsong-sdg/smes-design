"""Value of information on the SMES-vs-supercap choice (REBCO, central and compliant duties).

Reads the retained global-sensitivity samples (no optimizer runs). Decision with today's information: pick the option
with the lower expected 20-yr cost. Expected value of perfect information (EVPI) = E[max(0, chosen - other)] over the
samples: the most it is worth paying to resolve every uncertainty before choosing. Per-input EVPPI: bin the samples by
that input (equal-count bins); within each bin choose the better option; EVPPI = mean over bins of the saving. With 200
samples, EVPPI below ~0.05 $M is noise; the bin count is reported with a split-half check.
  smes study run voi --output-dir /absolute/new-run -> voi.json, voi.log
"""
import json
from pathlib import Path

import numpy as np

from smes.paths import PROJECT_ROOT
from smes.integrated.parameters import DEFAULTS

SOURCE = PROJECT_ROOT / "studies/economics/evidence/global_sensitivity.json"
BINS = 8


def evppi(x, diff, bins=BINS):
    """diff = smes - sc. Default choice is the option with lower mean cost."""
    base = min(diff.mean(), 0.0)                       # expected cost of SMES relative to SC under the default choice
    edges = np.quantile(x, np.linspace(0, 1, bins + 1))
    idx = np.clip(np.searchsorted(edges, x, side="right") - 1, 0, bins - 1)
    best = sum(min(diff[idx == b].mean(), 0.0) * np.mean(idx == b) for b in range(bins) if np.any(idx == b))
    return float(base - best)


def main(*, output_dir, settings=DEFAULTS, upstream=None):
    output_dir = Path(output_dir)
    source = Path(upstream) if upstream is not None else SOURCE
    G = json.loads(source.read_text())
    out, lines = {}, []
    for tag in ("central", "compliant"):
        rows = [r for r in G["rows"] if r["tag"] == tag and r["i"] >= 0 and np.isfinite(r["smes"])]
        names = list(rows[0]["p"])
        X = {k: np.array([r["p"][k] for r in rows], float) for k in names}
        diff = np.array([r["smes"] - r["sc"] for r in rows])
        choose_sc = diff.mean() > 0
        evpi = float(np.mean(np.maximum(0, -diff)) if choose_sc else np.mean(np.maximum(0, diff)))
        per = {k: evppi(X[k], diff) for k in names}
        half = np.arange(len(rows)) % 2 == 0                # split-half stability of the ranking
        per_a = {k: evppi(X[k][half], diff[half], BINS // 2) for k in names}
        per_b = {k: evppi(X[k][~half], diff[~half], BINS // 2) for k in names}
        out[tag] = dict(n=len(rows), mean_smes_minus_sc=float(diff.mean()), default="supercap" if choose_sc else "smes",
                        P_smes_cheaper=float(np.mean(diff < 0)), evpi_musd=evpi, evppi_musd=per,
                        evppi_split_halves=dict(a=per_a, b=per_b))
        lines += [f"{tag}: n {len(rows)}, mean SMES - SC {diff.mean():+.2f} $M, P(SMES cheaper) {np.mean(diff < 0):.3f}, "
                  f"default {'supercap' if choose_sc else 'SMES'}",
                  f"  EVPI (resolve everything) {evpi:.3f} $M; per input (EVPPI, $M; split halves):"]
        for k in sorted(per, key=lambda k: -per[k])[:10]:
            lines.append(f"    {k:18s} {per[k]:.3f}   ({per_a[k]:.3f}, {per_b[k]:.3f})")
        lines.append("")
    text = "\n".join(lines)
    print(text)
    (output_dir / "voi.log").write_text(text)
    (output_dir / "voi.json").write_text(json.dumps(dict(source=str(source), source_status="selected-complete" if upstream is not None else "historical-fixed", bins=BINS, results=out), indent=1))


if __name__ == "__main__":
    raise SystemExit("Use smes study run voi --output-dir /absolute/new-run")
