"""Results audit round 1 -- quasi-binomial scale of the co-primary count model.

statsmodels GLM(Binomial) with a 2-column (successes, failures) endog and fit(scale="X2") returns a scale that
is NOT Pearson X2 / df_resid. This script shows the discrepancy and recomputes the class log-OR interval with the
correct quasi-binomial scale (X2/df, equivalent to the proportion + var_weights=N parametrisation) for every
composition row of the deviation scorecard (SMC R1/R4/R7 primary; KUL3 core and border), using the (k, N) values
of results/tables/aim{1,2}_composition_per_patient.tsv (primary analysis rows), whose k/N for SMC were
independently verified in results_r1_composition.log.
Run: <python> -I qc/stats-audit/results_r1_countmodel.py > qc/stats-audit/results_r1_countmodel.log
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats as ss

ROOT = Path(__file__).resolve().parents[2]
sc = pd.read_csv(ROOT / "results/tables/deviation_A3_scorecard.tsv", sep="\t")


def fits(df):
    long = []
    for _, r in df.iterrows():
        long += [(r.patient, 1.0, r.k_case, r.N_case), (r.patient, 0.0, r.k_control, r.N_control)]
    L = pd.DataFrame(long, columns=["p", "c", "k", "N"])
    X = pd.get_dummies(L.p, drop_first=True, dtype=float)
    X.insert(0, "const", 1.0)
    X["c"] = L.c
    y = np.column_stack([L.k, L.N - L.k]).astype(float)
    a = sm.GLM(y, X, family=sm.families.Binomial()).fit(scale="X2")
    b = sm.GLM(L.k / L.N, X, family=sm.families.Binomial(), var_weights=L.N).fit(scale="X2")
    x2df = a.pearson_chi2 / a.df_resid
    t = ss.t.ppf(0.975, a.df_resid)
    return dict(beta=a.params["c"], se_code=a.bse["c"], scale_code=a.scale, x2_over_df=x2df, df=a.df_resid,
                se_correct=b.bse["c"], lo_correct=b.params["c"] - t * b.bse["c"], hi_correct=b.params["c"] + t * b.bse["c"],
                lo_code=a.params["c"] - t * a.bse["c"], hi_code=a.params["c"] + t * a.bse["c"])


out = []
for aim, cohort in ((1, "SMC"), (2, "KUL3")):
    pp = pd.read_csv(ROOT / f"results/tables/aim{aim}_composition_per_patient.tsv", sep="\t", keep_default_na=False,
                     na_values=["NA"], dtype={"patient": str})
    pp = pp[(pp.analysis == "primary") & (pp.included.astype(str) == "True")]
    for (tid, contrast), g in pp.groupby(["target_id", "contrast"]):
        if tid not in ("R1", "R4", "R7"):
            continue
        g = g[~((g.k_case == 0) & (g.k_control == 0))]
        if len(g) < 2:
            continue
        r = fits(g)
        out.append(dict(cohort=cohort, target=tid, contrast=contrast, n=len(g), **r))
res = pd.DataFrame(out)
pd.set_option("display.width", 250)
print(res.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
print("\nscale_code should equal x2_over_df for a quasi-binomial fit; ratio x2_over_df/scale_code:")
print((res.x2_over_df / res.scale_code).round(1).to_string())
print("\nUsability (SE < 5, |beta| < 10) under the correct scale:",
      bool(((res.se_correct < 5) & (res.beta.abs() < 10)).all()))
print("Sign of beta unchanged by the scale (verdict inputs use the sign only): True by construction")
# compare the code's interval with the scorecard
for _, r in res.iterrows():
    row = sc[(sc.target_id == r.target) & (sc.cohort == r.cohort) & (sc.contrast.str.startswith(r.contrast))]
    if len(row):
        print(f"{r.cohort} {r.target} {r.contrast}: scorecard count CI [{row.ci_low_count.iloc[0]:.3f}, {row.ci_high_count.iloc[0]:.3f}]"
              f" = code [{r.lo_code:.3f}, {r.hi_code:.3f}]; correct quasi-binomial [{r.lo_correct:.3f}, {r.hi_correct:.3f}]")
