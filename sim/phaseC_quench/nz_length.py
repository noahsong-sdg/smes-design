"""Normal-zone length vs time from FiQuS Temperature-DefaultFormat.pos (MSH 4.2 with ElementNodeData).
NZ length = winding volume with T > T_cs, divided by the turn cross-section (thickness x 4 mm).
usage (host): python nz_length.py <Solution dir> <turn thickness m> <out.csv>"""
import sys, numpy as np
D, th, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; H = 4e-3; TCS = 30.8
L = open(f"{D}/Temperature-DefaultFormat.pos", errors="replace").read().split("\n"); i = 0
def nxt():
    global i; i += 1; return L[i - 1]
P = {}; E = {}; steps = []
while i < len(L):
    s = nxt().strip()
    if s == "$Nodes":
        nb = int(nxt().split()[0])
        for _ in range(nb):
            n = int(nxt().split()[3]); tags = [int(nxt()) for _ in range(n)]
            for t in tags: P[t] = np.array(nxt().split(), float)
    elif s == "$Elements":
        nb = int(nxt().split()[0])
        for _ in range(nb):
            dim, _, et, n = map(int, nxt().split())
            for _ in range(n):
                a = list(map(int, nxt().split()))
                if dim == 3: E[a[0]] = a[1:]
    elif s == "$ElementNodeData":
        ns = int(nxt()); [nxt() for _ in range(ns)]; nr = int(nxt()); t = float(nxt()); [nxt() for _ in range(nr - 1)]
        ni = int(nxt()); ints = [int(nxt()) for _ in range(ni)]; ne = ints[2]
        T = {}
        for _ in range(ne):
            a = nxt().split(); T[int(a[0])] = np.mean(np.array(a[2:], float))
        steps.append((t, T))
def vol(nodes):
    x = np.array([P[n] for n in nodes])
    if len(nodes) == 4: return abs(np.linalg.det((x[1:] - x[0]).T)) / 6
    # hexahedron/prism: convex hull volume approximation via 5-tet split of bounding points
    from scipy.spatial import ConvexHull; return ConvexHull(x).volume
V = {e: vol(nd) for e, nd in E.items()}
with open(out, "w") as f:
    f.write("time,Tmax,nz_length_m\n")
    for t, T in steps:
        hot = sum(V.get(e, 0) for e, v in T.items() if v > TCS)
        f.write(f"{t},{max(T.values())},{hot / (th * H)}\n")
print(out, len(steps), "steps")
