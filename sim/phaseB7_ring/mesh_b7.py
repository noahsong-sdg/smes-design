"""B7 mesh: forged U-channel (web at -y, fillets r=RF at the web/wall corners) + bolted flat cover at +y.
Cover and channel are separate meshes (frictionless contact on the seam) tied only through bolt plugs (dia DB):
the upper plug is part of the cover mesh, the lower plug (2 DB deep) part of the flange; their disks are tied in Code_Aster."""
from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import mesh_destinations, validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    import math, sys, json
    h = float(sys.argv[1]) if len(sys.argv) > 1 else 0.020
    mesh_name = sys.argv[2] if len(sys.argv) > 2 else "b7.msh"
    mesh_path, stats_path = mesh_destinations(run_dir, run_dir, mesh_name)
    import gmsh
    from geom3 import load_geometry
    geometry = load_geometry(run_dir / "design.json")
    DB, NB, NOSE_HALF_DEG, R, RF, RHO_BI, RHO_BO, SECT_DEG, Y_SEAM, Y_TOP, Y_WEB, a, bolt_psi, ct, h_b, pa, pr, r_bo, rho_k, t_b = (geometry[k] for k in ('DB', 'NB', 'NOSE_HALF_DEG', 'R', 'RF', 'RHO_BI', 'RHO_BO', 'SECT_DEG', 'Y_SEAM', 'Y_TOP', 'Y_WEB', 'a', 'bolt_psi', 'ct', 'h_b', 'pa', 'pr', 'r_bo', 'rho_k', 't_b'))
    out_name = str(mesh_path)
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    o = gmsh.model.occ; BIG = 10.0
    X = lambda rho: R + rho
    def rev(s):   # revolve a z=0 cross-section (x = R + rho, y) about the coil axis into z >= 0
        out = o.revolve([(2, s)], R, 0, 0, 0, 1, 0, -math.pi); return [t for d, t in out if d == 3]
    rect = lambda r0, r1, y0, y1, rr=0.: o.addRectangle(X(r0), y0, 0, r1 - r0, y1 - y0, roundedRadius=rr)
    slot = lambda: rect(a - pr / 2, a + pr / 2, -pa / 2, pa / 2 + RF + 0.02, RF)
    ch2 = o.cut([(2, rect(a - pr / 2 - ct, a + pr / 2 + ct, Y_WEB, Y_SEAM))], [(2, slot())])[0]
    b2 = [o.intersect([(2, rect(rho_k[k], rho_k[k + 1], -pa / 2, pa / 2))], [(2, slot())])[0] for k in range(NB)]
    OVH = 0.005                       # cover overhangs both flange edges (keeps seam contact pairing inside the master)
    cv2 = [rect(a - pr / 2 - ct - OVH, a - pr / 2, Y_SEAM, Y_TOP), rect(a - pr / 2, a + pr / 2, Y_SEAM, Y_TOP), rect(a + pr / 2, a + pr / 2 + ct + OVH, Y_SEAM, Y_TOP)]
    o.synchronize()
    chan = sum([rev(t) for d, t in ch2], []); bund = [sum([rev(t) for d, t in b], []) for b in b2]; cov = sum([rev(t) for t in cv2], [])
    # check revolve direction
    o.synchronize(); assert gmsh.model.getBoundingBox(3, chan[0])[5] > 0.1, gmsh.model.getBoundingBox(3, chan[0])
    # nose (inner-leg wedge, forged with the channel): y from web face to seam
    zn = (a + pr / 2 + ct) * math.sin(math.radians(NOSE_HALF_DEG))
    s1 = o.addCylinder(0, 0, 0, 0, 0, zn, r_bo + 0.15); s2 = o.addCylinder(0, 0, 0, 0, 0, zn, r_bo)
    shell = o.cut([(3, s1)], [(3, s2)])[0]
    shell = o.intersect(shell, [(3, o.addBox(0, Y_WEB, 0, BIG, Y_SEAM - Y_WEB, BIG))])[0]
    nose = o.cut(shell, [(3, o.addCylinder(R, Y_WEB, 0, 0, Y_SEAM - Y_WEB, 0, a + pr / 2 + ct))])[0]
    o.synchronize(); nose = [t for d, t in nose if o.getCenterOfMass(d, t)[0] < R]
    # bolt plugs
    plugU, plugL = [], []
    for rho in (RHO_BI, RHO_BO):
        for ps in bolt_psi(rho):
            xb, zb = R + rho * math.cos(ps), rho * math.sin(ps)
            plugU.append(o.addCylinder(xb, Y_SEAM, zb, 0, Y_TOP - Y_SEAM, 0, DB / 2))
            plugL.append(o.addCylinder(xb, Y_SEAM - 2 * DB, zb, 0, 2 * DB, 0, DB / 2))
    # fragment 1: channel + nose + B0 + lower plugs (bonded forging + wound-on first layer)
    _, m1 = o.fragment([(3, t) for t in chan + nose + bund[0] + plugL], [])
    o.synchronize()
    n1 = len(chan) + len(nose) + len(bund[0])
    idx = 0
    def take(cnt):
        nonlocal idx
        out = sorted({t for mm in m1[idx:idx + cnt] for d, t in mm}); idx += cnt; return out
    chan_ids = take(len(chan)); nose_ids = take(len(nose)); b0_ids = take(len(bund[0])); pl_ids = take(len(plugL))
    chan_ids = [t for t in chan_ids if t not in pl_ids]
    # fragment 2: cover strips + upper plugs
    _, m2 = o.fragment([(3, t) for t in cov + plugU], [])
    o.synchronize()
    pu_ids = sorted({t for mm in m2[len(cov):] for d, t in mm})
    cov_ids = sorted({t for mm in m2[:len(cov)] for d, t in mm} - set(pu_ids))
    b1_ids = bund[1]
    cyl = o.addCylinder(0, 0, 0, 0, 0, h_b / 2, r_bo, angle=math.radians(2 * SECT_DEG))
    cin = o.addCylinder(0, 0, 0, 0, 0, h_b / 2, r_bo - t_b, angle=math.radians(2 * SECT_DEG))
    bk = o.cut([(3, cyl)], [(3, cin)])[0]; o.rotate(bk, 0, 0, 0, 0, 0, 1, -math.radians(SECT_DEG)); buck_ids = [t for d, t in bk]
    o.synchronize()
    _pt = [1000]
    def pg(dim, tags, name):
        assert tags, name
        _pt[0] += 1; return gmsh.model.addPhysicalGroup(dim, tags, _pt[0], name=name)
    VOL = {"B0": b0_ids, "B1": b1_ids, "CHAN": chan_ids, "NOSE": nose_ids, "BUCK": buck_ids, "COVER": cov_ids, "PLUGU": pu_ids, "PLUGL": pl_ids}
    for g, l in VOL.items(): pg(3, l, g)
    def faces(ids): return sorted({abs(t) for d, t in gmsh.model.getBoundary([(3, i) for i in ids], oriented=False, combined=False)})
    def bb(t): return gmsh.model.getBoundingBox(2, t)
    def pt(t):
        lo, hi = gmsh.model.getParametrizationBounds(2, t); return gmsh.model.getValue(2, t, [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2])
    tol = 1e-6
    allv = sum(VOL.values(), [])
    pg(2, [t for t in faces(allv) if bb(t)[2] > -tol and bb(t)[5] < tol], "SYMZ")
    tp = math.tan(math.radians(SECT_DEG))
    pg(2, [t for t in faces(buck_ids) if abs(abs(pt(t)[1]) - tp * pt(t)[0]) < 1e-5 and bb(t)[4] - bb(t)[1] > 1e-3], "SYMPHI")
    rho = lambda p: math.hypot(p[0] - R, p[2])
    aty = lambda t, y: abs(bb(t)[1] - y) < tol and abs(bb(t)[4] - y) < tol
    def coincident(fa, fb):
        """faces in fa with the same bounding box as some face in fb (touching faces of separately meshed volumes)"""
        return [t for t in fa if any(max(abs(p - q) for p, q in zip(bb(t), bb(u))) < 1e-5 for u in fb)]
    zmax = lambda t: bb(t)[5]          # for y-plane half-annulus faces: outer rho
    G = {}
    G["I0_S"] = [t for t in faces(b0_ids) if abs(rho(pt(t)) - rho_k[1]) < 1e-6 and not aty(t, Y_SEAM)]
    G["I0_M"] = [t for t in faces(b1_ids) if abs(rho(pt(t)) - rho_k[1]) < 1e-6 and not aty(t, Y_SEAM)]
    b1f = [t for t in faces(b1_ids) if t not in G["I0_M"] and not aty(t, Y_SEAM) and not (bb(t)[2] > -tol and bb(t)[5] < tol)]
    chf = [t for t in faces(chan_ids) if not (bb(t)[2] > -tol and bb(t)[5] < tol)]
    G["CH_S"] = coincident(chf, b1f); G["CH_M"] = coincident(b1f, G["CH_S"])
    G["PC_S"] = [t for t in faces(b0_ids + b1_ids) if aty(t, Y_SEAM)]
    G["PC_M"] = [t for t in faces(cov_ids) if aty(t, Y_SEAM) and abs(zmax(t) - (a + pr / 2)) < 1e-6]
    G["SM_S"] = [t for t in faces(cov_ids) if aty(t, Y_SEAM) and t not in G["PC_M"]]
    G["SM_M"] = [t for t in faces(chan_ids) if aty(t, Y_SEAM) and min(abs(zmax(t) - (a - pr / 2)), abs(zmax(t) - (a + pr / 2 + ct))) < 1e-6]
    G["UPB"] = [t for t in faces(pu_ids) if aty(t, Y_SEAM)]
    G["SM_S"] = G["SM_S"] + G["UPB"]          # master surface without holes (plug disks are tied anyway)
    G["LPT"] = [t for t in faces(pl_ids) if aty(t, Y_SEAM)]
    # friction run (B7f): bolt head / nut bearing faces for the preload pair, and a seam slave surface that includes the
    # lower-plug disks (no tie there: the seam is held by preload + Coulomb friction only)
    G["PUT"] = [t for t in faces(pu_ids) if aty(t, Y_TOP)]
    G["PLB"] = [t for t in faces(pl_ids) if aty(t, Y_SEAM - 2 * DB)]
    G["SM_MF"] = G["SM_M"] + G["LPT"]
    cyl_pt = lambda t: math.hypot(pt(t)[0], pt(t)[1])
    G["NOSE_C"] = [t for t in faces(nose_ids) if abs(cyl_pt(t) - r_bo) < 1e-6]
    G["BUCK_C"] = [t for t in faces(buck_ids) if abs(cyl_pt(t) - r_bo) < 1e-6]
    G["FIL"] = [t for t in faces(chan_ids) if gmsh.model.getType(2, t) not in ("Plane", "Cylinder") and bb(t)[1] < -pa / 2 + RF + 1e-6 and bb(t)[4] < 0]
    for g, l in G.items(): pg(2, l, g)
    print({g: len(l) for g, l in G.items()}, "SM_S", G["SM_S"], "SM_M", G["SM_M"], "types fil", [gmsh.model.getType(2, t) for t in G["FIL"]])
    def vtx(p):
        for d, t in gmsh.model.getEntities(0):
            if math.dist(gmsh.model.getValue(0, t, []), p) < 1e-6: return t
    P1, P2 = (R + a + pr / 2 + ct, Y_WEB, 0.), (R - a - pr / 2 - ct, Y_WEB, 0.)
    sp = [vtx(P1), vtx(P2)]; print("spring", sp); pg(0, sp, "SPRING")
    # B7f: with no plug tie the cover is held in-plane only by friction, which needs closed contact; two weak ground springs
    # (DX, DY) at the cover's outer top corners on z = 0 remove the rigid mode before contact engages
    Q1, Q2 = (R + a + pr / 2 + ct + OVH, Y_TOP, 0.), (R - a - pr / 2 - ct - OVH, Y_TOP, 0.)
    cq = [vtx(Q1), vtx(Q2)]; print("cover springs", cq); pg(0, cq, "CSPR")
    json.dump({"P1": P1, "P2": P2, "Q1": Q1, "Q2": Q2}, open("springs.json", "w"))
    gmsh.option.setNumber("Mesh.MeshSizeMax", 1.6 * h); gmsh.option.setNumber("Mesh.MeshSizeMin", RF / 4)
    f = gmsh.model.mesh.field
    d1 = f.add("Distance"); f.setNumbers(d1, "SurfacesList", G["I0_S"] + G["CH_S"] + G["PC_S"] + G["SM_S"] + G["NOSE_C"])
    t1 = f.add("Threshold"); f.setNumber(t1, "InField", d1); f.setNumber(t1, "SizeMin", h / 2); f.setNumber(t1, "SizeMax", 1.6 * h)
    f.setNumber(t1, "DistMin", 0.004); f.setNumber(t1, "DistMax", 0.06)
    d2 = f.add("Distance"); f.setNumbers(d2, "SurfacesList", G["FIL"])
    t2 = f.add("Threshold"); f.setNumber(t2, "InField", d2); f.setNumber(t2, "SizeMin", RF / 2.5); f.setNumber(t2, "SizeMax", 1.6 * h)
    f.setNumber(t2, "DistMin", 0.003); f.setNumber(t2, "DistMax", 0.05)
    d3 = f.add("Distance"); f.setNumbers(d3, "SurfacesList", faces(pu_ids + pl_ids))
    t3 = f.add("Threshold"); f.setNumber(t3, "InField", d3); f.setNumber(t3, "SizeMin", DB / 2.5); f.setNumber(t3, "SizeMax", 1.6 * h)
    f.setNumber(t3, "DistMin", 0.002); f.setNumber(t3, "DistMax", 0.04)
    mn = f.add("Min"); f.setNumbers(mn, "FieldsList", [t1, t2, t3]); f.setAsBackgroundMesh(mn)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0); gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2); gmsh.write(out_name)
    st = {"h": h, "tet10": len(gmsh.model.mesh.getElementsByType(11)[0]), "nodes": len(gmsh.model.mesh.getNodes()[0]),
          "n_bolts_halfcoil": len(pu_ids), "groups": {g: len(l) for g, l in G.items()}}
    print(st); json.dump(st, open(stats_path, "w")); gmsh.finalize()


if __name__ == "__main__":
    main()
