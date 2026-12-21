from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from smes.campaigns.aster_paths import validate_working_directory


def main():
    validate_working_directory(Path.cwd().resolve())
    import gmsh, math, sys
    from geom import load_geometry
    globals().update(load_geometry(Path.cwd() / "params.json"))
    h = float(sys.argv[1]) if len(sys.argv) > 1 else 0.010
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    o = gmsh.model.occ
    BIG = 2.0
    def ring(r_out, r_in, ylen):
        c1 = o.addCylinder(R, 0, 0, 0, ylen, 0, r_out); c2 = o.addCylinder(R, 0, 0, 0, ylen, 0, r_in)
        v, _ = o.cut([(3, c1)], [(3, c2)]); return v
    zpos = lambda: o.addBox(-BIG, -BIG, 0, 2 * BIG, 2 * BIG, BIG)
    pack = o.intersect(ring(a + pr / 2, a - pr / 2, pa / 2), [(3, zpos())])[0]
    case = o.intersect(ring(a + pr / 2 + ct, a - pr / 2 - ct, pa / 2 + ct), [(3, zpos())])[0]
    case = o.cut(case, pack, removeTool=False)[0]
    # bearing nose: shell r in [r_bo, r_bo+0.08] (machine radius), y in [0, pa/2+ct], z in [0, z_n], minus the coil's outer solid
    zn = (a + pr / 2 + ct) * math.sin(math.radians(NOSE_HALF_DEG))
    s1 = o.addCylinder(0, 0, 0, 0, 0, zn, r_bo + 0.08); s2 = o.addCylinder(0, 0, 0, 0, 0, zn, r_bo)
    shell = o.cut([(3, s1)], [(3, s2)])[0]
    yb = o.addBox(0, 0, 0, BIG, pa / 2 + ct, BIG)
    shell = o.intersect(shell, [(3, yb)])[0]
    coilsolid = o.addCylinder(R, 0, 0, 0, pa / 2 + ct, 0, a + pr / 2 + ct)
    nose = o.cut(shell, [(3, coilsolid)])[0]
    # keep only the piece near the inner leg (x < R)
    o.synchronize()
    nose = [v for v in nose if o.getCenterOfMass(*v)[0] < R]
    # fragment coil parts (bonded pack/case/nose)
    out, omap = o.fragment(case + pack + nose, [])
    o.synchronize()
    # bucking cylinder sector phi in [0, SECT_DEG], z in [0, h_b/2]
    cyl = o.addCylinder(0, 0, 0, 0, 0, h_b / 2, r_bo, angle=math.radians(SECT_DEG))
    cin = o.addCylinder(0, 0, 0, 0, 0, h_b / 2, r_bo - t_b, angle=math.radians(SECT_DEG))
    bc = o.cut([(3, cyl)], [(3, cin)])[0]
    o.synchronize()
    vols = gmsh.model.getEntities(3)
    def classify(t):
        x, y, z = o.getCenterOfMass(3, t)
        r = math.hypot(x, y); rho = math.hypot(x - R, z)
        if r < r_bo + 1e-6 and rho > a + pr: return "BUCK"
        if abs(rho - a) < pr / 2 + 1e-4 and y < pa / 2: return "PACK"
        if rho > a + pr / 2 + ct - 1e-4 or (x < R - a and rho > a + pr/2 + ct*0.9): return "NOSE"
        return "CASE"
    groups = {}
    for d, t in vols:
        # pack: test via mass/volume compare
        groups.setdefault(classify(t), []).append(t)
    # robust pack id: the fragment that came from the pack input
    pack_ids = [t for (d, t) in omap[len(case)]]
    nose_ids = sum([[t for (d, t) in omap[len(case) + len(pack) + k]] for k in range(len(nose))], [])
    buck_ids = [t for d, t in bc]
    case_ids = [t for d, t in vols if t not in pack_ids + nose_ids + buck_ids]
    print("vols", dict(PACK=pack_ids, CASE=case_ids, NOSE=nose_ids, BUCK=buck_ids))
    pg = gmsh.model.addPhysicalGroup
    pg(3, pack_ids, name="PACK"); pg(3, case_ids, name="CASE"); pg(3, nose_ids, name="NOSE"); pg(3, buck_ids, name="BUCK")
    def bfaces(ids, pred):
        res = []
        for d, t in gmsh.model.getBoundary([(3, i) for i in ids], oriented=False, combined=False):
            bb = gmsh.model.getBoundingBox(2, abs(t))
            if pred(bb, abs(t)) and abs(t) not in res: res.append(abs(t))
        return res
    tol = 1e-6
    allc = pack_ids + case_ids + nose_ids
    pg(2, bfaces(allc + buck_ids, lambda b, t: b[1] > -tol and b[4] < tol), name="SYMY")
    pg(2, bfaces(allc + buck_ids, lambda b, t: b[2] > -tol and b[5] < tol), name="SYMZ")
    pg(2, bfaces(buck_ids, lambda b, t: abs(o.getCenterOfMass(2, t)[1] / max(o.getCenterOfMass(2, t)[0], 1e-9) - math.tan(math.radians(SECT_DEG))) < 1e-4 and b[4] > 1e-3), name="SYMPHI")
    def on_r(rr):
        def f(b, t):
            x, y, z = o.getCenterOfMass(2, t)
            # sample a param point on surface
            return abs(math.hypot(x, y) - rr) < 0.004 and b[4] - b[1] > 1e-3 and b[5] - b[2] > 1e-3
        return f
    nose_in = [t for t in bfaces(nose_ids, on_r(r_bo)) if True]
    buck_out = bfaces(buck_ids, on_r(r_bo))
    pg(2, nose_in, name="NOSE_C"); pg(2, buck_out, name="BUCK_C")
    print("contact faces", nose_in, buck_out)
    # spring point: case outer leg, y=0, z=0
    pts = [t for d, t in gmsh.model.getEntities(0) if abs(gmsh.model.getValue(0, t, [])[0] - (R + a + pr / 2 + ct)) < 1e-6
           and abs(gmsh.model.getValue(0, t, [])[1]) < 1e-9 and abs(gmsh.model.getValue(0, t, [])[2]) < 1e-9]
    print("spring pt", pts); pg(0, pts[:1], name="SPRING")
    # mesh size: finer near contact
    f = gmsh.model.mesh.field
    d = f.add("Distance"); f.setNumbers(d, "SurfacesList", nose_in + buck_out)
    th = f.add("Threshold"); f.setNumber(th, "InField", d); f.setNumber(th, "SizeMin", h / 2); f.setNumber(th, "SizeMax", h)
    f.setNumber(th, "DistMin", 0.01); f.setNumber(th, "DistMax", 0.05); f.setAsBackgroundMesh(th)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0); gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2); gmsh.option.setNumber("Mesh.SaveAll", 0)
    gmsh.write("b2.msh")
    ntet = len(gmsh.model.mesh.getElementsByType(11)[0]); nn = len(gmsh.model.mesh.getNodes()[0])
    print("tet10", ntet, "nodes", nn)
    import json; json.dump({"h": h, "tet10": ntet, "nodes": nn}, open("mesh_stats.json", "w"))
    gmsh.finalize()


if __name__ == "__main__":
    main()
