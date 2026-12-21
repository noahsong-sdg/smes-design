"""Line-by-line 20-yr cost of the central SMES (mf 1) and supercap ($12k, k1.5); both totals must reconcile.  python decomp.py"""

from smes.paths import PROJECT_ROOT
from pathlib import Path
import warnings; warnings.filterwarnings("ignore")
import sys; pass
from smes.integrated.economics import global_sensitivity as G; from smes.integrated.economics import crossover as X; from smes.integrated.architectures import archs as A; from smes.integrated.economics import ai_smoothing as AS; from smes.integrated import model as M
HERE = PROJECT_ROOT / "studies/economics/evidence"


from smes.integrated.parameters import DEFAULTS
from functools import partial


def main(*, output_dir, settings=DEFAULTS):
    output_dir = Path(output_dir)
    o=G.one((0,{**X.CEN,"magnet_factor":1.0},"central",80), return_evaluation=True, settings=settings)
    settings=G.parameters(X.CEN, base=settings)
    mult=settings.MULT; ann=M.annuity(settings=settings)
    sm_cap=o["capex_musd"]; sm_op=o["opex_musd_yr"]*ann; c=o["cost_musd"]
    sm_rep=mult*c["pcs"]*M.pv_replacements(M.PCS_LIFE, settings=settings)
    mag=sum(c[k] for k in ("conductor","winding","copper","structure","cryostat","land"))
    sm_salv=-(mult*(mag+c["cryo"])*M.salvage(M.MAGNET_LIFE, settings=settings)+mult*c["pcs"]*M.salvage(M.PCS_LIFE, settings=settings))
    print(f"MULT {mult:.3f} annuity {ann:.2f}")
    print(f"SMES  capex {sm_cap:.2f} (magnet {mult*mag:.2f} pcs {mult*c['pcs']:.2f} controls {mult*c['controls']:.2f} cryocooler {mult*c['cryo']:.2f})  opex PV {sm_op:.2f} ({o['opex_musd_yr']:.3f}/yr; cryo {o['wallplug_kW']:.0f} kW, conv loss {o['conv_loss_kW']:.0f} kW)  pcs repl {sm_rep:.2f}  salvage {sm_salv:.2f}  TCO {o['tco_musd']:.2f}")
    d=G.base("central"); s=AS.supercap(d,12000,"k1.5",settings=settings); L=s["life_yr"]/AS.SC_LIFE_MARGIN if hasattr(AS,"SC_LIFE_MARGIN") else s["life_yr"]
    rep=mult*(s["bank_usd"]*M.pv_replacements(L, settings=settings)+s["pcs_usd"]*M.pv_replacements(M.PCS_LIFE, settings=settings))/1e6
    salv=-mult*((s["bank_usd"]+s["thermal_usd"])*M.salvage(L, settings=settings)+s["pcs_usd"]*M.salvage(M.PCS_LIFE, settings=settings))/1e6
    print(f"SC    capex {s['capex_usd']/1e6:.2f} (bank {mult*s['bank_usd']/1e6:.2f} thermal {mult*s['thermal_usd']/1e6:.2f} pcs {mult*s['pcs_usd']/1e6:.2f})  opex PV {s['opex_usd_yr']*ann/1e6:.2f} ({s['opex_usd_yr']/1e6:.3f}/yr)  repl {rep:.2f}  salvage {salv:.2f}  TCO {s['tco_musd']:.2f}  life {s['life_yr']:.1f} X {s['X']:.1f}")


if __name__ == "__main__":
    raise SystemExit("Use smes study run decomp --output-dir /absolute/new-run")
