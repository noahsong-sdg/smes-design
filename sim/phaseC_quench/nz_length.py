"""Normal-zone length, per-turn spread, and azimuthal NZPV from FiQuS Temperature-DefaultFormat.pos (MSH 4.2).

Parses Gmsh MSH 4.2 $Entities, $Nodes, $Elements and block-structured $ElementNodeData.
Counts only winding hexahedra (physical groups 1000000..1000003 = DOM_allWindings when present;
otherwise all 8-node hexahedra), excluding the 104 mm copper terminal sleeves and transition notches.

Usage (host): python nz_length.py <Solution dir> <turn thickness m> <out.csv> [T_cs_K] [heater_off_s]
"""
import json
import math
import sys
from pathlib import Path
import numpy as np

WINDING_PHYS = {1000000, 1000001, 1000002, 1000003}
H = 4e-3


def hex_volume(coords: np.ndarray) -> float:
    """Exact volume of an 8-node hexahedron (Gmsh ordering) via 6-tetrahedron decomposition."""
    tets = (
        (0, 1, 2, 6), (0, 2, 3, 6), (0, 3, 7, 6),
        (0, 7, 4, 6), (0, 4, 5, 6), (0, 5, 1, 6),
    )
    vol = 0.0
    for a, b, c, d in tets:
        v = np.linalg.det(np.stack([coords[b] - coords[a], coords[c] - coords[a], coords[d] - coords[a]], axis=1))
        vol += abs(float(v)) / 6.0
    return vol


def parse_pos(pos_path: Path):
    """Parse MSH 4.2 Temperature-DefaultFormat.pos -> (volumes, radii, steps).

    volumes: dict[elem_tag, float] for winding hexahedra only.
    radii: dict[elem_tag, float] mean cylindrical radius r of each winding hexahedron.
    steps: list of (time_s, dict[elem_tag, np.ndarray of 8 nodal temperatures]).
    """
    lines = pos_path.read_text(errors="replace").splitlines()
    nlines = len(lines)
    i = 0

    vol_phys = {}
    nodes = {}
    winding_elems = {}
    steps = []

    while i < nlines:
        s = lines[i].strip()
        i += 1
        if s == "$Entities":
            np_, nc_, ns_, nv_ = map(int, lines[i].split()); i += 1
            i += np_ + nc_ + ns_
            for _ in range(nv_):
                a = lines[i].split(); i += 1
                etag = int(a[0]); nphys = int(a[7])
                vol_phys[etag] = [int(a[8 + k]) for k in range(nphys)]
        elif s == "$Nodes":
            nb = int(lines[i].split()[0]); i += 1
            for _ in range(nb):
                n = int(lines[i].split()[3]); i += 1
                tags = [int(lines[i + k]) for k in range(n)]; i += n
                for k, tag in enumerate(tags):
                    nodes[tag] = np.fromstring(lines[i + k], sep=" ")
                i += n
        elif s == "$Elements":
            nb = int(lines[i].split()[0]); i += 1
            for _ in range(nb):
                dim, etag, etype, n = map(int, lines[i].split()); i += 1
                phys = vol_phys.get(etag, [])
                is_winding = (dim == 3 and etype == 5 and (not vol_phys or any(p in WINDING_PHYS for p in phys)))
                if is_winding:
                    for k in range(n):
                        parts = list(map(int, lines[i + k].split()))
                        winding_elems[parts[0]] = parts[1:]
                i += n
        elif s == "$ElementNodeData":
            ns = int(lines[i]); i += 1 + ns
            nr = int(lines[i]); t = float(lines[i + 1]); i += 1 + nr
            ni = int(lines[i]); ints = [int(lines[i + 1 + k]) for k in range(ni)]; i += 1 + ni
            ne_total = ints[2]
            hdr = lines[i].split()
            temps = {}
            if len(hdr) == 4 and int(hdr[1]) == ne_total:
                nb = int(hdr[0]); i += 1
                for _ in range(nb):
                    etype, nn, ne = map(int, lines[i].split()); i += 1
                    tags = [int(lines[i + k]) for k in range(ne)]; i += ne
                    if etype == 5:
                        for k, tag in enumerate(tags):
                            if tag in winding_elems:
                                temps[tag] = np.fromstring(lines[i + k], sep=" ")
                    i += ne
            else:
                for _ in range(ne_total):
                    parts = lines[i].split(); i += 1
                    tag = int(parts[0])
                    if tag in winding_elems:
                        temps[tag] = np.array(parts[2:], dtype=float)
            steps.append((t, temps))

    volumes = {}
    radii = {}
    for e, nds in winding_elems.items():
        pts = np.array([nodes[nd] for nd in nds])
        volumes[e] = hex_volume(pts)
        radii[e] = float(np.hypot(pts[:, 0], pts[:, 1]).mean())
    return volumes, radii, steps


def assign_turns(radii: dict, n_turns: int = 6) -> dict:
    """Assign each winding element to turn index 0..n_turns-1 by radial position."""
    if not radii:
        return {}
    rmin, rmax = min(radii.values()), max(radii.values())
    span = max(rmax - rmin, 1e-12)
    return {e: min(n_turns - 1, int((r - rmin) / span * n_turns)) for e, r in radii.items()}


def summarize(pos_path: Path, th: float, tcs: float = 30.8, heater_off_s: float = 5.55, n_turns: int = 6):
    volumes, radii, steps = parse_pos(pos_path)
    turns = assign_turns(radii, n_turns=n_turns)
    total_vol = sum(volumes.values())
    area = th * H
    # Per-turn total volume for exact arc-length scaling (2 * pi * r_turn)
    turn_r = [float(np.mean([radii[e] for e, ti in turns.items() if ti == k])) if any(ti == k for ti in turns.values()) else 0.0 for k in range(n_turns)]
    turn_vol = [sum(volumes[e] for e, ti in turns.items() if ti == k) for k in range(n_turns)]

    rows = []
    init_turn = None
    for t, temps in steps:
        if not temps:
            continue
        tmax = max(float(v.max()) for v in temps.values())
        hot_mean = sum(volumes[e] for e, v in temps.items() if float(v.mean()) > tcs)
        hot_node = sum(volumes[e] * (float(np.count_nonzero(v > tcs)) / len(v)) for e, v in temps.items())
        turn_hot_frac = [0.0] * n_turns
        for e, v in temps.items():
            ti = turns[e]
            turn_hot_frac[ti] += volumes[e] * (float(np.count_nonzero(v > tcs)) / len(v))
        turn_arcs = [
            (turn_hot_frac[k] / turn_vol[k]) * (2.0 * math.pi * turn_r[k]) if turn_vol[k] > 0 else 0.0
            for k in range(n_turns)
        ]
        if init_turn is None and sum(turn_arcs) > 0:
            init_turn = int(np.argmax(turn_arcs))
        active_turns = sum(1 for a in turn_arcs if a > 1e-4)
        rows.append((t, tmax, hot_mean / area, hot_node / area, active_turns, turn_arcs))

    # Compute two-sided azimuthal NZPV strictly on the initiated turn (separating radial turn-to-turn spread)
    az_nzpv_ms = None
    equiv_nzpv_ms = None
    fit_window = None
    if init_turn is not None:
        post = [(r[0], r[3], r[5][init_turn]) for r in rows if r[0] >= heater_off_s and r[5][init_turn] > 0.0]
        if len(post) >= 3 and post[-1][2] > post[0][2] and post[-1][0] > post[0][0]:
            ts = np.array([p[0] for p in post])
            equiv_ls = np.array([p[1] for p in post])
            turn_ls = np.array([p[2] for p in post])
            az_nzpv_ms = 0.5 * float(np.polyfit(ts, turn_ls, 1)[0])
            equiv_nzpv_ms = 0.5 * float(np.polyfit(ts, equiv_ls, 1)[0])
            fit_window = [float(ts[0]), float(ts[-1])]

    return {
        "winding_elements": len(volumes),
        "winding_volume_cm3": total_vol * 1e6,
        "winding_length_m": total_vol / area,
        "t_cs_K": tcs,
        "steps": len(rows),
        "initiated_turn_1based": (init_turn + 1) if init_turn is not None else None,
        "max_T_K": max(r[1] for r in rows) if rows else None,
        "max_active_turns": max(r[4] for r in rows) if rows else 0,
        "max_nz_length_mean_m": max(r[2] for r in rows) if rows else 0.0,
        "max_nz_length_node_m": max(r[3] for r in rows) if rows else 0.0,
        "max_initiated_turn_arc_m": max(r[5][init_turn] for r in rows) if (rows and init_turn is not None) else 0.0,
        "azimuthal_nzpv_two_sided_m_s": az_nzpv_ms,
        "total_volume_equiv_nzpv_m_s": equiv_nzpv_ms,
        "nzpv_fit_window_s": fit_window,
        "rows": rows,
    }


def main():
    D, th, out = Path(sys.argv[1]), float(sys.argv[2]), Path(sys.argv[3])
    from campaign_paths import is_retained
    if is_retained(out.resolve()):
        raise SystemExit("retained evidence is read-only; choose a separate analysis output")
    tcs = float(sys.argv[4]) if len(sys.argv) > 4 else 30.8
    heater_off = float(sys.argv[5]) if len(sys.argv) > 5 else 5.55
    info = summarize(D / "Temperature-DefaultFormat.pos", th, tcs, heater_off_s=heater_off)
    with out.open("w") as f:
        f.write("time,Tmax,nz_length_m,nz_length_node_m,active_turns,init_turn_arc_m\n")
        it = (info["initiated_turn_1based"] - 1) if info["initiated_turn_1based"] is not None else 0
        for t, tmax, lm, ln, nt, arcs in info["rows"]:
            f.write(f"{t:.6f},{tmax:.4f},{lm:.6f},{ln:.6f},{nt},{arcs[it]:.6f}\n")
    meta = {k: v for k, v in info.items() if k != "rows"}
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
