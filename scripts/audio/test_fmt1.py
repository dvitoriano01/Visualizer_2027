"""FMT1: mede 3 formatos de exportacao (so medicao; nao altera exportador).
Uso: blender -b --factory-startup --python test_fmt1.py -- <scratch_dir>"""
import sys, json, glob, os, time, gzip, io
import numpy as np
scr = sys.argv[sys.argv.index("--")+1]
os.makedirs(scr, exist_ok=True)
OUT = "F:/Projetos_2/Visualizer_2027/lab/fmt1/fmt1_resultados.json"
ATTACK = ["kick_env","snare_env","hat_env"]
DISCRETE = ["bass_midi","bass_active","vocal_active"]
def dumps(o): return json.dumps(o, separators=(",",":"))
def tread(f, n=3):
    ts=[]
    for _ in range(n):
        t=time.perf_counter(); f(); ts.append(time.perf_counter()-t)
    return min(ts)*1000
def up(y, n, factor=2):
    # y amostrado a 50 qps (indice k <-> t=k/50); volta a 100 qps por interpolacao linear
    x = np.arange(n)/factor
    return np.interp(x, np.arange(len(y)), y)
rows=[]
for p in sorted(glob.glob("F:/Projetos_2/Visualizer_2027/lab/export/*.full.v02.json")):
    name=os.path.basename(p).replace(".full.v02.json","")
    raw=open(p,"rb").read(); d=json.loads(raw)
    dur=d["source"]["duration_s"]; C=d["curves"]
    floats=[k for k,v in C.items() if isinstance(v,list) and k not in DISCRETE and k!="leads_chroma" and v and not isinstance(v[0],list)]
    slow=[k for k in floats if k not in ATTACK]
    n=len(C["energy"])
    # (a)
    sa=len(raw); ta=tread(lambda: json.loads(raw))
    # (b)
    # decimacao: 'pick' (x[::2]) vs 'mean' (media de pares, colocada em t=(2k+0.5)/100)
    errs={}; Cb=dict(C); 
    for mode in ("pick","mean"):
        e_max=0; e_sum=0; e_cnt=0
        for k in slow:
            x=np.array(C[k],float)
            if mode=="pick": y=x[::2]; r=up(y,n)
            else:
                m=len(x)//2*2; y=x[:m].reshape(-1,2).mean(1)
                r=np.interp(np.arange(n), np.arange(len(y))*2+0.5, y)
            e=np.abs(r-x); e_max=max(e_max,e.max()); e_sum+=e.sum(); e_cnt+=len(e)
        errs[mode]=(e_max,e_sum/e_cnt)
    mode="pick" if errs["pick"][1]<=errs["mean"][1] else "mean"
    for k in slow:
        x=np.array(C[k],float)
        y=x[::2] if mode=="pick" else x[:len(x)//2*2].reshape(-1,2).mean(1)
        Cb[k]=[round(float(v),3) for v in y]
    db=dict(d); db["curves"]=Cb; db["curves"]["fps_slow"]=50
    rb=dumps(db).encode(); sb=len(rb); tb=tread(lambda: json.loads(rb))
    # (c) meta+eventos JSON; curvas npz
    dm=dict(d); dm["curves"]={"fps":C["fps"],"leads_chroma_fps":C.get("leads_chroma_fps"),"npz":os.path.basename(name)+".curves.npz"}
    rm=dumps(dm).encode()
    arrs={}
    for k in floats: arrs[k]=np.array(C[k],np.float16)
    for k in [q for q in DISCRETE if q in C]: arrs[k]=np.array(C[k]).astype(np.uint8 if k!="bass_midi" else np.float16)
    arrs["leads_chroma"]=np.array(C["leads_chroma"],np.float16)
    f_raw=os.path.join(scr,name+".npz"); f_cmp=os.path.join(scr,name+"_c.npz")
    np.savez(f_raw,**arrs); np.savez_compressed(f_cmp,**arrs)
    sc_raw=len(rm)+os.path.getsize(f_raw); sc_cmp=len(rm)+os.path.getsize(f_cmp)
    def rd_c(f):
        def g():
            json.loads(rm); z=np.load(f); [z[k] for k in z.files]
        return g
    tc=tread(rd_c(f_raw)); tcc=tread(rd_c(f_cmp))
    # erro (c): float16 reconstruido vs original
    e_max=0;e_sum=0;e_cnt=0
    for k in floats:
        x=np.array(C[k],float); r=arrs[k].astype(float); e=np.abs(r-x)
        e_max=max(e_max,e.max()); e_sum+=e.sum(); e_cnt+=len(e)
    # (d) binario simples: header 'FMT1' + n_curvas + n + fps; float16 little-endian, curvas em ordem; gzip tambem
    bio=io.BytesIO()
    for k in floats: bio.write(arrs[k].astype("<f2").tobytes())
    sd=len(rm)+bio.tell(); sdg=len(rm)+len(gzip.compress(bio.getvalue(),6))
    # (e) combinacao: npz float16 com lentas a 50 qps, comprimido
    arr2=dict(arrs)
    for k in slow: arr2[k]=np.array(C[k],float)[::2].astype(np.float16)
    f2=os.path.join(scr,name+"_e.npz"); np.savez_compressed(f2,**arr2); se=len(rm)+os.path.getsize(f2)
    e_max2=0;e_sum2=0;e_cnt2=0
    for k in slow:
        r=up(arr2[k].astype(float),n); x=np.array(C[k],float); e=np.abs(r-x)
        e_max2=max(e_max2,e.max()); e_sum2+=e.sum(); e_cnt2+=len(e)
    for k in ATTACK:
        e=np.abs(arrs[k].astype(float)-np.array(C[k],float)); e_max2=max(e_max2,e.max()); e_sum2+=e.sum(); e_cnt2+=len(e)
    row=dict(name=name,dur=dur,n=n,ncurves=len(floats),
      a=dict(size=sa,t_ms=ta),
      b=dict(size=sb,t_ms=tb,mode=mode,emax=errs[mode][0],emean=errs[mode][1],err_pick=errs["pick"],err_mean=errs["mean"]),
      c_raw=dict(size=sc_raw,t_ms=tc,emax=e_max,emean=e_sum/e_cnt),
      c_cmp=dict(size=sc_cmp,t_ms=tcc,emax=e_max,emean=e_sum/e_cnt),
      d_bin=dict(size=sd,gz=sdg),
      e_cmp50=dict(size=se,emax=e_max2,emean=e_sum2/e_cnt2),
      meta_json=len(rm))
    rows.append(row); print(name, sa, sb, sc_raw, sc_cmp, sd, se, flush=True)
json.dump(rows,open(OUT,"w"),indent=1)
