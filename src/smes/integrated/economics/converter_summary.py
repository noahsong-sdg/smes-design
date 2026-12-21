"""Pure postprocessing shared by the two converter comparison studies."""
import numpy as np


def summarize(rows, variants, sc_cases):
    """Summarize each explicitly selected variant/case in caller order.

    Preserve the studies' sampled linear interpolation and their zero/infinity
    sentinels when SMES loses at the first sample or wins at the last sample.
    """
    summary = {}
    for variant in variants:
        for sc_case in sc_cases:
            samples = sorted(
                (r["mf"], r["diff"], r["smes"], r["sc"])
                for r in rows
                if r["variant"] == variant and r["sc_case"] == sc_case
            )
            factors = np.array([r[0] for r in samples])
            differences = np.array([r[1] for r in samples])
            breakeven = (0.0 if differences[0] >= 0 else
                         float("inf") if differences[-1] < 0 else
                         float(np.interp(0, differences, factors)))
            summary[f"{variant}|{sc_case}"] = dict(
                smes_mf1=samples[0][2], sc=samples[0][3],
                diff_mf1=samples[0][1], breakeven=breakeven,
            )
    return summary
