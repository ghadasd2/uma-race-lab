"""Analyse X10 part 1 (loh_v4_x10_neo_uniques.py): clean value of each inherited unique on Neo (real vs no-effect clone),
firing rate / position, hurt-help rates, HP. Writes values.json (team pp: held -> holding value, new -> add value)
for the part-2 kit search. Usage: loh_v4_x10_analyze.py RUN_DIR"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd
from umasim import mock

run = Path(sys.argv[1])
cfg = json.load(open(run / "skills.json"))
X = pd.read_csv(run / "races.csv.gz", keep_default_na=False, na_values=[""])
X["neo_top3"] = (X.p2 <= 3) * 100.0
W = {c: X.pivot(index="seed", columns="variant", values=c) for c in ("team_top3", "neo_top3", "points", "p2", "hp2")}
def ci(d):
    d = d.dropna(); se = d.std(ddof=1) / np.sqrt(len(d)); return d.mean(), d.mean() - 1.96 * se, d.mean() + 1.96 * se
fmt = lambda t: f"{t[0]:+.2f} [{t[1]:+.2f}, {t[2]:+.2f}]"
rows, values = [], {}
for n in cfg["held"] + cfg["new"]:
    held = n in cfg["held"]
    a, b = ("base", f"held {n} -> null") if held else (f"add {n}", f"add {n} null")
    x = X[X.variant == a]
    if held:     # firing of a held skill is tracked in its null variant (same lottery)
        x = X[X.variant == b]
    t = ci(W["team_top3"][a] - W["team_top3"][b]); dp = W["p2"][a] - W["p2"][b]
    rows.append({"skill": n, "status": "held" if held else "not held", "team top-3": fmt(t),
                 "Neo top-3": fmt(ci(W["neo_top3"][a] - W["neo_top3"][b])), "points": fmt(ci(W["points"][a] - W["points"][b])),
                 "fires %": 100 * x.fired.mean(), "where (median m)": x.fire_pos.median(),
                 "Neo higher %": 100 * (dp < 0).mean(), "Neo lower %": 100 * (dp > 0).mean(),
                 "Neo HP-out % with": 100 * W["hp2"][a].mean()})
    values[n] = {"kind": "hold" if held else "add", "team_pp": t[0], "lo": t[1], "hi": t[2]}
R = pd.DataFrame(rows)
pd.set_option("display.width", 250)
txt = f"{len(W['team_top3'])} paired races per comparison (seeds 203M); Neo = X5 build; real vs no-effect clone\n" + \
      R.round(2).to_string(index=False)
print(txt)
(run / "analysis.txt").write_text(txt + "\n"); json.dump(values, open(run / "values.json", "w"), ensure_ascii=False, indent=1)
