"""Analyse X13: per-point value of each Kitasan stat below / above 1200, and the hypothetical stamina waste
(if 1050 stamina were enough, the 150 points to 1200 are worth what they would buy elsewhere).
Usage: loh_v4_x13_analyze.py RUN_DIR"""
import json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd

run = Path(sys.argv[1])
X = pd.read_csv(run / "races.csv.gz"); X["k_top3"] = (X.p0 <= 3) * 100.0
W = {c: X.pivot(index="seed", columns="variant", values=c) for c in ("top3", "k_top3", "points", "hp0")}
W["top3"] = W["top3"] * 100
def ci(d):
    se = d.std(ddof=1) / np.sqrt(len(d)); return d.mean(), d.mean() - 1.96 * se, d.mean() + 1.96 * se
lines = []
def say(*a):
    m = " ".join(str(x) for x in a); print(m); lines.append(m)
say(f"{len(W['top3'])} paired races per variant (seeds 208M); Kitasan base 1380/1200/1230/1175/1200; "
    f"base team top-3 {W['top3']['base'].mean():.2f} %, Kitasan HP-out {100 * W['hp0']['base'].mean():.2f} %")
# (label, stat, from-variant, to-variant, from value, to value)
SEG = [("Speed above 1200", "spd", "spd 1330", "base", 1330, 1380), ("Speed above 1200", "spd", "base", "spd 1430", 1380, 1430),
       ("Power below 1200", "pow", "pow 1150", "pow 1200", 1150, 1200), ("Power above 1200", "pow", "pow 1200", "pow 1250", 1200, 1250),
       ("Power above 1200", "pow", "pow 1250", "pow 1300", 1250, 1300),
       ("Wit below 1200", "wit", "wit 1150", "base", 1150, 1200), ("Wit above 1200", "wit", "base", "wit 1250", 1200, 1250),
       ("Guts below 1200", "guts", "guts 1125", "guts 1200", 1125, 1200), ("Guts above 1200", "guts", "guts 1200", "guts 1250", 1200, 1250),
       ("Stamina above need (real)", "sta", "base", "sta 1250", 1200, 1250)]
cost = lambda a, b: sum(1 if v < 1200 else 2 for v in range(a, b))
rows = []
for lab, st, a, b, va, vb in SEG:
    d = W["top3"][b] - W["top3"][a]; t = ci(d); k = ci(W["k_top3"][b] - W["k_top3"][a]); p = ci(W["points"][b] - W["points"][a])
    pts = vb - va; c = cost(va, vb)
    rows.append({"segment": lab, "range": f"{va}-{vb}", "points": pts, "cost": c, "team_pp": t[0], "lo": t[1], "hi": t[2],
                 "per_point": t[0] / pts, "per_100_cost": 100 * t[0] / c, "kitasan_pp": k[0], "lp_points": p[0],
                 "hp_out_%": 100 * W["hp0"][b].mean()})
R = pd.DataFrame(rows)
pd.set_option("display.width", 250)
say(R.round(4).to_string(index=False))
# pooled per segment type
G = R.groupby("segment").apply(lambda g: pd.Series({"points": g.points.sum(), "cost": g.cost.sum(), "team_pp": g.team_pp.sum()}),
                               include_groups=False)
G["per_point"] = G.team_pp / G.points; G["per_100_cost"] = 100 * G.team_pp / G.cost
say("\npooled:"); say(G.round(4).to_string())
# speed below 1200, derived from the engine: no halving + slightly steeper sqrt
eff = lambda s: s if s <= 1200 else 1200 + (s - 1200) / 2
slope = lambda S: 0.5 / math.sqrt(S)      # d sqrt(S) / dS
ratio_pt = (slope(1175) * 1.0) / (slope(eff(1380)) * 0.5)
sp = G.loc["Speed above 1200"]
say(f"\nspeed below 1200 (derived): {ratio_pt:.2f} x the above-1200 value per stat point -> {sp.per_point * ratio_pt:.4f} pp per point, "
    f"{100 * sp.per_point * ratio_pt:.2f} pp per 100 cost")
# hypothetical waste: 150 stamina points (1050 -> 1200, cost 150) moved elsewhere
alt = {"speed (+75 above 1200)": 75 * sp.per_point,
       "power (+75 above 1200)": 75 * G.loc["Power above 1200"].per_point,
       "wit (+75 above 1200)": 75 * G.loc["Wit above 1200"].per_point,
       "guts to 1200 (+25) then speed (+62)": 25 * G.loc["Guts below 1200"].per_point + 62.5 * sp.per_point}
say("\nhypothetical: 150 stamina points (1050 -> 1200, 150 cost) are worth 0; the same 150 cost elsewhere is worth (team pp):")
for k, v in alt.items():
    say(f"  {k}: {v:+.3f}")
(run / "analysis.txt").write_text("\n".join(lines) + "\n"); R.to_csv(run / "segments.csv", index=False)
