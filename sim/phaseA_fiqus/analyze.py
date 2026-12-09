"""Compute Q (J/m/cycle) from FiQuS power.txt and compare with Norris thin strip."""
import numpy as np, glob, os
from campaign_paths import arguments
ARGS = arguments(analysis=True)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
mu0=4e-7*np.pi; Ic=120.0; f=50.0; T=1/f
def norris(F): return mu0*Ic**2/np.pi*((1-F)*np.log(1-F)+(1+F)*np.log(1+F)-F**2)
rows=[]
for A in [36,60,84,108]:
    p=ARGS.campaign_dir / f"runs/I{A}/Geometry_1/Mesh_1/Solution_{A}/txt_files/power.txt"
    if not os.path.exists(p): continue
    t,P=np.loadtxt(p,unpack=True)
    m=(t>=T/4-1e-9)&(t<=1.25*T+1e-9)          # one full cycle after the virgin quarter
    if t.max()<1.25*T-1e-6: continue
    Q=np.trapezoid(P[m],t[m]); F=A/Ic; Qn=norris(F)
    rows.append((F,A,Q,Qn,100*(Q-Qn)/Qn))
with (ARGS.output_dir / "results_table.md").open("w") as fh:
    fh.write("| Ia/Ic | Ia (A) | Q FiQuS (J/m/cycle) | Q Norris (J/m/cycle) | error |\n|---|---|---|---|---|\n")
    for F,A,Q,Qn,e in rows: fh.write(f"| {F:.1f} | {A} | {Q:.4e} | {Qn:.4e} | {e:+.1f} % |\n")
print((ARGS.output_dir / "results_table.md").read_text())
Fs=np.linspace(0.05,0.99,200)
plt.figure(figsize=(6,4.5)); plt.loglog(Fs,norris(Fs),'k-',label='Norris thin strip')
plt.loglog([r[0] for r in rows],[r[2] for r in rows],'o',ms=8,label='FiQuS CACCC (n=30, d=1 µm)')
plt.xlabel('Ia/Ic'); plt.ylabel('Q (J/m/cycle)'); plt.title('4 mm REBCO, Ic=120 A, 50 Hz, self-field')
plt.grid(True,which='both',alpha=.3); plt.legend(); plt.tight_layout(); plt.savefig(ARGS.output_dir / 'fiqus_vs_norris.png',dpi=150)
