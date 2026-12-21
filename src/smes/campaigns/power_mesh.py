"""Shared quarter-sector meshing for explicit B3–B6 geometry snapshots."""
import json
import math


def generate_mesh(args, geometry):
    import gmsh
    h = args.size
    out_name = str(args.mesh_path)
    R = geometry["R"]
    a = geometry["a"]
    pr = geometry["pr"]
    pa = geometry["pa"]
    ct = geometry["ct"]
    rho_k = geometry["rho_k"]
    NB = geometry["NB"]
    NOSE_HALF_DEG = geometry["NOSE_HALF_DEG"]
    r_bo = geometry["r_bo"]
    h_b = geometry["h_b"]
    t_b = geometry["t_b"]
    SECT_DEG = geometry["SECT_DEG"]
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    o = gmsh.model.occ; BIG = 10.0
    def ring(r_out, r_in, ylen):
        c1 = o.addCylinder(R, 0, 0, 0, ylen, 0, r_out); c2 = o.addCylinder(R, 0, 0, 0, ylen, 0, r_in)
        return o.cut([(3, c1)], [(3, c2)])[0]
    zpos = lambda: o.addBox(-BIG, -BIG, 0, 2 * BIG, 2 * BIG, BIG)
    bund = [o.intersect(ring(rho_k[k + 1], rho_k[k], pa / 2), [(3, zpos())])[0] for k in range(NB)]
    packsolid = o.intersect(ring(a + pr / 2, a - pr / 2, pa / 2), [(3, zpos())])[0]
    case = o.intersect(ring(a + pr / 2 + ct, a - pr / 2 - ct, pa / 2 + ct), [(3, zpos())])[0]
    case = o.cut(case, packsolid)[0]
    zn = (a + pr / 2 + ct) * math.sin(math.radians(NOSE_HALF_DEG))
    s1 = o.addCylinder(0, 0, 0, 0, 0, zn, r_bo + 0.15); s2 = o.addCylinder(0, 0, 0, 0, 0, zn, r_bo)
    shell = o.cut([(3, s1)], [(3, s2)])[0]
    shell = o.intersect(shell, [(3, o.addBox(0, 0, 0, BIG, pa / 2 + ct, BIG))])[0]
    nose = o.cut(shell, [(3, o.addCylinder(R, 0, 0, 0, pa / 2 + ct, 0, a + pr / 2 + ct))])[0]
    o.synchronize(); nose = [v for v in nose if o.getCenterOfMass(*v)[0] < R]
    # bonded: case + nose + innermost bundle (wound on the case inner wall)
    outv, omap = o.fragment(case + nose + bund[0], [])
    o.synchronize()
    case_ids = [t for d, t in omap[0]]; nose_ids = [t for d, t in omap[1]]; b0_ids = [t for d, t in omap[2]]
    cyl = o.addCylinder(0, 0, 0, 0, 0, h_b / 2, r_bo, angle=math.radians(SECT_DEG))
    cin = o.addCylinder(0, 0, 0, 0, 0, h_b / 2, r_bo - t_b, angle=math.radians(SECT_DEG))
    buck_ids = [t for d, t in o.cut([(3, cyl)], [(3, cin)])[0]]
    o.synchronize()
    bids = [b0_ids] + [[t for d, t in b] for b in bund[1:]]
    _pt = [1000]
    def pg(dim, tags, name):
        # physical tags >= 1000 so they never collide with elementary tags (Code_Aster's msh2 reader mixes them)
        _pt[0] += 1; return gmsh.model.addPhysicalGroup(dim, tags, _pt[0], name=name)
    for k in range(NB): pg(3, bids[k], name=f"B{k}")
    pg(3, case_ids, name="CASE"); pg(3, nose_ids, name="NOSE"); pg(3, buck_ids, name="BUCK")
    def pt(t):
        lo, hi = gmsh.model.getParametrizationBounds(2, t); return gmsh.model.getValue(2, t, [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2])
    def faces(ids):
        return sorted({abs(t) for d, t in gmsh.model.getBoundary([(3, i) for i in ids], oriented=False, combined=False)})
    def bb(t): return gmsh.model.getBoundingBox(2, t)
    tol = 1e-6
    allv = sum(bids, []) + case_ids + nose_ids + buck_ids
    pg(2, [t for t in faces(allv) if bb(t)[1] > -tol and bb(t)[4] < tol], name="SYMY")
    pg(2, [t for t in faces(allv) if bb(t)[2] > -tol and bb(t)[5] < tol], name="SYMZ")
    tp = math.tan(math.radians(SECT_DEG))
    pg(2, [t for t in faces(buck_ids) if abs(pt(t)[1] - tp * pt(t)[0]) < 1e-5 and bb(t)[4] > 1e-3], name="SYMPHI")
    rho = lambda p: math.hypot(p[0] - R, p[2])
    def on_rho(ids, r): return [t for t in faces(ids) if abs(rho(pt(t)) - r) < 1e-6 and bb(t)[4] - bb(t)[1] > 1e-3]
    groups = {}
    for k in range(NB - 1):
        groups[f"I{k}_S"] = on_rho(bids[k], rho_k[k + 1]); groups[f"I{k}_M"] = on_rho(bids[k + 1], rho_k[k + 1])
    groups["IO_S"] = on_rho(bids[NB - 1], rho_k[NB]); groups["IO_M"] = on_rho(case_ids, rho_k[NB])
    # side faces y = pa/2 of bundles 1..NB-1 vs case side wall
    groups["SD_S"] = sum([[t for t in faces(bids[k]) if abs(bb(t)[1] - pa / 2) < tol and abs(bb(t)[4] - pa / 2) < tol] for k in range(1, NB)], [])
    groups["SD_M"] = [t for t in faces(case_ids) if abs(bb(t)[1] - pa / 2) < tol and abs(bb(t)[4] - pa / 2) < tol and t not in faces(bids[0])]
    cyl_pt = lambda t: math.hypot(pt(t)[0], pt(t)[1])
    groups["NOSE_C"] = [t for t in faces(nose_ids) if abs(cyl_pt(t) - r_bo) < 1e-6]
    groups["BUCK_C"] = [t for t in faces(buck_ids) if abs(cyl_pt(t) - r_bo) < 1e-6]
    for g, l in groups.items(): pg(2, l, name=g)
    print({g: l for g, l in groups.items()})
    pts = [t for d, t in gmsh.model.getEntities(0) if abs(gmsh.model.getValue(0, t, [])[0] - (R + a + pr / 2 + ct)) < 1e-6
           and abs(gmsh.model.getValue(0, t, [])[1]) < 1e-9 and abs(gmsh.model.getValue(0, t, [])[2]) < 1e-9]
    pg(0, pts[:1], "SPRING"); print("spring", pts)
    gmsh.option.setNumber("Mesh.MeshSizeMax", h); gmsh.option.setNumber("Mesh.MeshSizeMin", h / 3)
    f = gmsh.model.mesh.field
    d = f.add("Distance"); f.setNumbers(d, "SurfacesList", sum([groups[g] for g in groups if g.startswith(("I", "S"))], []))
    th = f.add("Threshold"); f.setNumber(th, "InField", d); f.setNumber(th, "SizeMin", h / 2); f.setNumber(th, "SizeMax", 1.6 * h)
    f.setNumber(th, "DistMin", 0.004); f.setNumber(th, "DistMax", 0.06); f.setAsBackgroundMesh(th)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0); gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2); gmsh.write(out_name)
    st = {"h": h, "tet10": len(gmsh.model.mesh.getElementsByType(11)[0]), "nodes": len(gmsh.model.mesh.getNodes()[0])}
    print(st); args.stats_path.write_text(json.dumps(st)); gmsh.finalize()
