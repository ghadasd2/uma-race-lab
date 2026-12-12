"""Analyse X12: clean holding value of each Kitasan skill (base vs that skill replaced by its no-effect clone).
Ranks by value per 100 SP (purchase priority) and by absolute value. Usage: loh_v4_x12_analyze.py RUN_DIR"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd
from umasim import catalog as C, esp, mock

run = Path(sys.argv[1])
cfg = json.load(open(run / "skills.json"))
X = pd.read_csv(run / "races.csv.gz")
X["k_top3"] = (X.p0 <= 3) * 100.0
W = {c: X.pivot(index="seed", columns="variant", values=c) for c in ("team_top3", "k_top3", "points", "p0", "hp0", "fired")}
def ci(d):
    se = d.std(ddof=1) / np.sqrt(len(d)); return d.mean(), d.mean() - 1.96 * se, d.mean() + 1.96 * se
REQUIRED = {"Solid Preparation", "Introducing the Victor!"}     # front start-accel rule
rows = []
for s in cfg["skills"]:
    v = f"null {s}"; sid = C.resolve_skill(s)
    t = ci(W["team_top3"]["base"] - W["team_top3"][v]); k = ci(W["k_top3"]["base"] - W["k_top3"][v])
    p = ci(W["points"]["base"] - W["points"][v]); dp = W["p0"]["base"] - W["p0"][v]
    sp = esp.esp(sid, True)
    rows.append({"skill": s, "type": esp.kind(sid), "SP": sp, "team_pp": t[0], "lo": t[1], "hi": t[2],
                 "kitasan_pp": k[0], "points": p[0], "pp_per_100SP": 100 * t[0] / sp if sp else None,
                 "fires%": 100 * W["fired"][v].mean(), "higher%": 100 * (dp < 0).mean(), "lower%": 100 * (dp > 0).mean(),
                 "hp_out_without%": 100 * W["hp0"][v].mean(), "required": s in REQUIRED})
R = pd.DataFrame(rows).sort_values("pp_per_100SP", ascending=False)
pd.set_option("display.width", 250)
txt = (f"{len(W['team_top3'])} paired races per skill (seeds 207M); Kitasan/Ines v4 champion, Neo X5 build; "
       f"base team top-3 {W['team_top3']['base'].mean():.2f} %, Kitasan HP-out {100 * W['hp0']['base'].mean():.2f} %\n"
       + R.round(2).to_string(index=False)
       + f"\nsum of holding values {R.team_pp.sum():.2f} pp over {R.SP.sum()} SP")
print(txt)
(run / "analysis.txt").write_text(txt + "\n"); R.to_csv(run / "skill_values.csv", index=False)
