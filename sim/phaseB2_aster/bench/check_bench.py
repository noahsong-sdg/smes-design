from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from smes.campaigns.aster_paths import analysis_publication


def main():
    with analysis_publication() as ANALYSIS:
        import numpy as np, json
        d=np.load("bench_out.npz"); x=d["xyz"]; u=d["u"]; s=d["s"]
        a,b,p,E,nu=0.1,0.2,100e6,200e9,0.3
        r=np.hypot(x[:,0],x[:,1]); c=x[:,0]/r; sn=x[:,1]/r
        ur=u[:,0]*c+u[:,1]*sn
        sxx,syy,szz,sxy=s[:,0],s[:,1],s[:,2],s[:,3]
        st=sxx*sn**2+syy*c**2-2*sxy*sn*c
        A=p*a*a/(b*b-a*a)
        st_an=A*(1+b*b/r**2); ur_an=(1+nu)*A/E*((1-2*nu)*r+b*b/r)
        i=np.isclose(r,a,atol=1e-6); o=np.isclose(r,b,atol=1e-6)
        res={"sigma_theta_inner_FE_MPa":float(st[i].mean()/1e6),"sigma_theta_inner_analytic_MPa":float(st_an[i].mean()/1e6),
         "ur_inner_FE_um":float(ur[i].mean()*1e6),"ur_inner_analytic_um":float(ur_an[i].mean()*1e6),
         "sigma_theta_outer_FE_MPa":float(st[o].mean()/1e6),"sigma_theta_outer_analytic_MPa":float(st_an[o].mean()/1e6),
         "max_abs_rel_err_sigma_theta_all_nodes_pct":float(np.max(np.abs(st-st_an)/st_an.max())*100),
         "max_rel_err_ur_all_nodes_pct":float(np.max(np.abs(ur-ur_an)/ur_an)*100)}
        res["err_sigma_theta_inner_pct"]=abs(res["sigma_theta_inner_FE_MPa"]/res["sigma_theta_inner_analytic_MPa"]-1)*100
        res["err_ur_inner_pct"]=abs(res["ur_inner_FE_um"]/res["ur_inner_analytic_um"]-1)*100
        print(json.dumps(res,indent=1)); json.dump(res,open(ANALYSIS / "bench_results.json","w"),indent=1)


if __name__ == "__main__":
    main()
