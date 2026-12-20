import pandas as pd, numpy as np, glob, os
B="tests/baseline/tables"; rep=[]
for f in sorted(glob.glob(B+"/*.tsv")):
    n=os.path.basename(f); src="results/tables/"+n
    if not os.path.exists(src): print("MISSING", n); continue
    o=pd.read_csv(f,sep="\t"); w=pd.read_csv(src,sep="\t")
    added=[c for c in w.columns if c not in o.columns]; gone=[c for c in o.columns if c not in w.columns]
    changed=[]
    if len(o)!=len(w): changed.append(f"rows {len(o)}->{len(w)}")
    else:
        for c in o.columns:
            if c not in w.columns: continue
            a,b=o[c],w[c]
            if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
                d=~np.isclose(a.astype(float),b.astype(float),rtol=1e-6,atol=1e-9,equal_nan=True)
            else:
                d=(a.astype(object).where(a.notna(),"NA").astype(str)!=b.astype(object).where(b.notna(),"NA").astype(str))
            if d.any(): changed.append(f"{c}({int(d.sum())})")
    if added or gone or changed: print(f"{n}: +{added} -{gone} changed:{changed}")
