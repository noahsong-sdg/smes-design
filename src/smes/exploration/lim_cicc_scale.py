from smes.exploration.files import open_output
import sys
from smes.exploration import lim_cicc as K
from smes.exploration import duty_map as D
import json

def main():
    o={}
    for P in (3e8,1e9):
      for nt in (.002,.01,.04):
        for t,N in ((.3,1e9),(1,1e8),(3,1e8)):
          r=[K.opt(k,E_u=P*t,P=P,N_yr=N/20,f=.5/t,ntau=nt) for k in (0,1)]; w=min((z for z in r if z["ok"]),key=lambda z:z["tco"],default=None); lo=min(D.OTH[k](P,t,N,True) for k in D.OTH)/1e6; ce=min(D.OTH[k](P,t,N,False) for k in D.OTH)/1e6
          o[f"{P/1e6:g} MW {t} s ntau {nt*1e3:g} ms"]=dict(tco=w and w["tco"]/1e6,low=lo,central=ce); print(P,nt,t,w and round(w["tco"]/1e6),round(lo),round(ce),flush=True)
    json.dump(o,open_output("lim_cicc_scale.json","w"),indent=1)

if __name__ == '__main__':
    main()
