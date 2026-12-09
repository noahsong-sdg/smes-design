"""Seam submodel mesh (global-local check of the fe_update slip-critical cover seam at the B7 geometry).

Local axes: x along the seam, y normal (seam plane y = 0, cover above), z across the flange (pack side z < 0).
  wall  : flange/lip  x[0,L] y[-t,0]  z[0,W]   (W = rows * 2.5 d, L01 lip rule) + web x[0,L] y[-H,-t] z[0,t]
  cover : x[0,L] y[0,t] z[-E,W+OVH]   (E: part over the pack, loaded by the prying pressure)
  bolts : 2 rows at z = W/4, 3W/4, pitch P, NP pitches. Clearance holes (no bearing): cover r = d/2 + 0.5 mm (master),
          flange r = d/2 + 1.5 mm (slave, larger so every slave point projects onto the master). Head annulus (r to 0.75 d)
          imprinted on the cover top; hole wall split at y = -t/2 (thread engagement on the lower half).
  python ss_mesh.py [h_seam] -> ss.msh, ss_geom.json"""
from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    import gmsh, json, math, sys
    from geom3 import load_geometry
    geometry = load_geometry(run_dir / "design.json")
    DB, ct = (geometry[k] for k in ('DB', 'ct'))
    TOP = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(TOP / "integrated/levers/L01_weldfree")); sys.path.insert(0, str(TOP / "integrated"))
    import weldfree as WF

    hs = float(sys.argv[1]) if len(sys.argv) > 1 else 0.005
    d, t = DB, ct
    ROWS = 2
    FP_NOM = 0.7 * WF.BOLT_RP02 * 1e6 * 0.78 * math.pi / 4 * d ** 2
    FP = 0.85 * FP_NOM                                   # after the 15 % cold preload loss the rule allows for
    Q_I0, Q_HALF = 101.98463307223527e3 / 0.11771721064961766, (101.98463307223527e3 - 71.91156268922616e3) / 0.11771721064961766
    PRY_I0, PRY_HALF = 25.80117679861563e3 / 0.11771721064961766, (25.80117679861563e3 - 19.550526080615096e3) / 0.11771721064961766
    MU = 0.3
    nb_m = 1.25 * Q_I0 / (MU * FP)                       # fe_update.slip_joint rule (bolts per metre of seam)
    P = ROWS / nb_m                                      # pitch per row
    W = ROWS * 2.5 * d
    NP, H, E, OVH = 3, 0.15, 0.06, 0.005
    L = NP * P
    rm, rs, rh = d / 2 + 0.0005, d / 2 + 0.0015, 0.75 * d
    ZR = [W / 4, 3 * W / 4]
    geo = dict(d=d, t=t, FP=FP, FP_nom=FP_NOM, P=P, W=W, L=L, NP=NP, H=H, E=E, OVH=OVH, rm=rm, rs=rs, rh=rh, ZR=ZR, MU=MU,
               Q_I0=Q_I0, Q_HALF=Q_HALF, PRY_I0=PRY_I0, PRY_HALF=PRY_HALF, ROWS=ROWS, h_seam=hs,
               capacity_over_q=MU * FP * nb_m / Q_I0)
    print(json.dumps(geo, indent=1))

    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    o = gmsh.model.occ
    wall = o.fuse([(3, o.addBox(0, -t, 0, L, t, W))], [(3, o.addBox(0, -H, 0, L, H - t, t))])[0]
    cov = [(3, o.addBox(-OVH, 0, -E, L + 2 * OVH, t, W + 2 * OVH + E))]   # master overhangs the slave on every side
    bx = [(k + 0.5) * P for k in range(NP)]
    wall = o.cut(wall, [(3, o.addCylinder(x, -t, z, 0, t, 0, rs)) for x in bx for z in ZR])[0]
    cov = o.cut(cov, [(3, o.addCylinder(x, 0, z, 0, t, 0, rm)) for x in bx for z in ZR])[0]
    # imprint the head annulus (fragment with rings) and split the flange at y = -t/2 (thread zone)
    rings = [o.cut([(3, o.addCylinder(x, 0, z, 0, t, 0, rh))], [(3, o.addCylinder(x, 0, z, 0, t, 0, rm))])[0][0] for x in bx for z in ZR]
    _, mc = o.fragment(cov, rings + [(3, o.addBox(-1, -0.5, -E - 1, L + 2, t + 1, E + 1 - OVH))])   # split the cover at z = -OVH (over pack | seam master)
    _, mw = o.fragment(wall, [(3, o.addBox(-1, -H - 1, -1, L + 2, H + 1 - t / 2, W + 2))])
    o.synchronize()
    vols = gmsh.model.getEntities(3)
    cov_ids, wall_ids = [], []
    for dd, tg in vols:
        c = o.getCenterOfMass(3, tg)
        if not (-OVH < c[0] < L + OVH and -H < c[1] < t and -E < c[2] < W + 2 * OVH):
            continue
        (cov_ids if c[1] > 0 else wall_ids).append(tg)
    # drop fragment leftovers outside the bodies
    keep = set(cov_ids + wall_ids)
    o.remove([(3, tg) for dd, tg in vols if tg not in keep], recursive=True)
    o.synchronize()


    def faces(ids):
        return sorted({t_ for v in ids for dd, t_ in gmsh.model.getBoundary([(3, v)], oriented=False)})


    def bb(f):
        return gmsh.model.getBoundingBox(2, f)


    eps = 1e-5          # OCC bounding boxes carry a tolerance
    G = {}
    G["SEAM_S"] = [f for f in faces(wall_ids) if abs(bb(f)[1]) < eps and abs(bb(f)[4]) < eps]                          # flange top
    G["SEAM_M"] = [f for f in faces(cov_ids) if abs(bb(f)[1]) < eps and abs(bb(f)[4]) < eps and bb(f)[2] > -OVH - eps]      # cover bottom over flange
    G["PRY"] = [f for f in faces(cov_ids) if abs(bb(f)[1]) < eps and abs(bb(f)[4]) < eps and bb(f)[5] < -OVH + eps]        # cover bottom over pack
    G["HEAD"] = [f for f in faces(cov_ids) if abs(bb(f)[1] - t) < eps and abs(bb(f)[4] - t) < eps
                 and min(math.hypot(o.getCenterOfMass(2, f)[0] - x, o.getCenterOfMass(2, f)[2] - z) for x in bx for z in ZR) < 1e-4]
    G["THREAD"] = [f for f in faces(wall_ids) if gmsh.model.getType(2, f) == "Cylinder" and bb(f)[4] < -t / 2 + eps]
    G["BOT"] = [f for f in faces(wall_ids) if abs(bb(f)[1] + H) < eps and abs(bb(f)[4] + H) < eps]
    assert len(G["HEAD"]) == NP * ROWS and len(G["THREAD"]) >= NP * ROWS, {k: len(v) for k, v in G.items()}
    for k, v in G.items():
        assert v, k
    # spring points on the cover (rigid modes before contact / friction engage): three non-collinear top corners
    # (two collinear points left the rotation about their joining line free -> singular with DISCRETE contact)
    pts = {}
    for dd, tg in gmsh.model.getEntities(0):
        c = gmsh.model.getValue(0, tg, [])
        for nm, q in (("C1", (-OVH, t, -E)), ("C2", (L + OVH, t, -E)), ("C3", (-OVH, t, W + 2 * OVH))):
            if math.dist(c, q) < 1e-7:
                pts[nm] = tg
    assert len(pts) == 3, pts
    pid = [1000]


    def pg(dim, tags, name):
        pid[0] += 1; gmsh.model.addPhysicalGroup(dim, tags, pid[0], name=name)


    pg(3, cov_ids, "COVER"); pg(3, wall_ids, "WALL")
    for k, v in G.items():
        pg(2, v, k)
    pg(0, [pts["C1"], pts["C2"], pts["C3"]], "CSPR")
    # mesh size: fine on the seam faces and hole edges
    f = gmsh.model.mesh.field
    d1 = f.add("Distance"); f.setNumbers(d1, "SurfacesList", G["SEAM_S"] + G["SEAM_M"]); f.setNumber(d1, "Sampling", 60)
    t1 = f.add("Threshold"); f.setNumber(t1, "InField", d1); f.setNumber(t1, "SizeMin", hs); f.setNumber(t1, "SizeMax", 4 * hs)
    f.setNumber(t1, "DistMin", 0.004); f.setNumber(t1, "DistMax", 0.05)
    f.setAsBackgroundMesh(t1)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0); gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 14)
    gmsh.option.setNumber("Mesh.ElementOrder", 2); gmsh.option.setNumber("Mesh.HighOrderOptimize", 1)
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2); gmsh.option.setNumber("Mesh.SaveAll", 0)
    gmsh.model.mesh.generate(3)
    nn = len(gmsh.model.mesh.getNodes()[0]); print("nodes", nn, {k: len(v) for k, v in G.items()})
    gmsh.write("ss.msh"); gmsh.finalize()
    geo["nodes"] = nn
    json.dump(geo, open("ss_geom.json", "w"), indent=1)


if __name__ == "__main__":
    main()
