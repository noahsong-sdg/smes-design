"""Benchmark: 2D magnetostatics A_z of a round wire (radius a, current I) inside a
grounded outer shell (radius b). Analytic:
  A(r) = mu0 I/(2pi) [ (1 - r^2/a^2)/2 + ln(b/a) ]  for r<a ;  mu0 I/(2pi) ln(b/r)  for a<r<b.
Solved with dolfinx P2 on gmsh meshes; checks L2 error convergence."""
import numpy as np, ufl, gmsh
from mpi4py import MPI
from dolfinx import fem, io
from dolfinx.fem.petsc import LinearProblem
mu0, I, a, b = 4e-7*np.pi, 1000.0, 0.01, 0.05
def run(h):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.add("c")
    d_out = gmsh.model.occ.addDisk(0,0,0,b,b); d_in = gmsh.model.occ.addDisk(0,0,0,a,a)
    gmsh.model.occ.fragment([(2,d_out)],[(2,d_in)]); gmsh.model.occ.synchronize()
    surfs = gmsh.model.getEntities(2)
    for dim,tag in surfs:
        m = gmsh.model.occ.getMass(dim,tag)
        gmsh.model.addPhysicalGroup(2,[tag], 1 if abs(m-np.pi*a*a)<1e-9 else 2)
    outer = [t for d,t in gmsh.model.getBoundary(surfs, oriented=False) if abs(np.hypot(*gmsh.model.occ.getCenterOfMass(1,t)[:2])) < 1e-9 and gmsh.model.occ.getMass(1,t) > 2*np.pi*a*1.5]
    gmsh.model.addPhysicalGroup(1, outer, 3)
    gmsh.option.setNumber("Mesh.MeshSizeMax", h); gmsh.model.mesh.generate(2); gmsh.model.mesh.setOrder(1)
    md = io.gmsh.model_to_mesh(gmsh.model, MPI.COMM_WORLD, 0, gdim=2); mesh, ct, ft = md.mesh, md.cell_tags, md.facet_tags; gmsh.finalize()
    V = fem.functionspace(mesh, ("Lagrange", 2))
    J = fem.Function(fem.functionspace(mesh, ("DG", 0)))
    J.x.array[:] = 0.0; J.x.array[ct.find(1)] = I/(np.pi*a*a)
    u, v = ufl.TrialFunction(V), ufl.TestFunction(V)
    dofs = fem.locate_dofs_topological(V, 1, ft.find(3))
    bc = fem.dirichletbc(0.0, dofs, V)
    A = LinearProblem(ufl.inner(ufl.grad(u), ufl.grad(v))/mu0*ufl.dx, J*v*ufl.dx, bcs=[bc],
                      petsc_options={"ksp_type":"preonly","pc_type":"lu"}, petsc_options_prefix="c").solve()
    x = ufl.SpatialCoordinate(mesh); r = ufl.sqrt(x[0]**2+x[1]**2)
    Aex = ufl.conditional(r < a, mu0*I/(2*np.pi)*((1-r**2/a**2)/2+np.log(b/a)), mu0*I/(2*np.pi)*ufl.ln(b/r))
    err = np.sqrt(fem.assemble_scalar(fem.form((A-Aex)**2*ufl.dx)))
    nrm = np.sqrt(fem.assemble_scalar(fem.form(Aex**2*ufl.dx)))
    return err/nrm, V.dofmap.index_map.size_global
import dolfinx; print("dolfinx", dolfinx.__version__)
prev=None
for h in (0.008, 0.004, 0.002, 0.001):
    e, n = run(h)
    rate = "" if prev is None else f"  rate {np.log(prev/e)/np.log(2):.2f}"
    print(f"h={h:.3f} dofs={n:7d} rel L2 err={e:.3e}{rate}"); prev=e
