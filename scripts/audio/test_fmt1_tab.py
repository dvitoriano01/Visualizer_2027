import json
r=json.load(open("F:/Projetos_2/Visualizer_2027/lab/fmt1/fmt1_resultados.json"))
import numpy as np
def S(x): return sum(x)
tot=lambda k,f: S(x[k][f] for x in r)
dur=S(x["dur"] for x in r)
print("dur total",dur)
for k,f in [("a","size"),("b","size"),("c_raw","size"),("c_cmp","size"),("d_bin","size"),("d_bin","gz"),("e_cmp50","size")]:
    print(k,f,tot(k,f)/1e6,"MB", tot(k,f)/dur/1e3,"KB/s")
for x in r: print(x["name"][:22],round(x["dur"]),x["ncurves"],"a %.2f b %.2f craw %.2f ccmp %.2f e %.2f MB"%(x["a"]["size"]/1e6,x["b"]["size"]/1e6,x["c_raw"]["size"]/1e6,x["c_cmp"]["size"]/1e6,x["e_cmp50"]["size"]/1e6),
  "tms a/b/c/cc %.0f %.0f %.0f %.0f"%(x["a"]["t_ms"],x["b"]["t_ms"],x["c_raw"]["t_ms"],x["c_cmp"]["t_ms"]),
  "b:%s emax %.3f emean %.4f (pick %.4f mean %.4f)"%(x["b"]["mode"],x["b"]["emax"],x["b"]["emean"],x["b"]["err_pick"][1],x["b"]["err_mean"][1]),
  "c emax %.4f emean %.5f"%(x["c_raw"]["emax"],x["c_raw"]["emean"]), "e emax %.3f emean %.4f"%(x["e_cmp50"]["emax"],x["e_cmp50"]["emean"]))
print("max b emax",max(x["b"]["emax"] for x in r),"mean emean",np.mean([x["b"]["emean"] for x in r]))
print("max c emax",max(x["c_raw"]["emax"] for x in r),"mean",np.mean([x["c_raw"]["emean"] for x in r]))
print("max e emax",max(x["e_cmp50"]["emax"] for x in r),"mean",np.mean([x["e_cmp50"]["emean"] for x in r]))
