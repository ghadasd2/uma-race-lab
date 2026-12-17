"""v4 extra X13: value of one stat point for New Year Kitasan, below and above 1200, at her current line
(1380 / 1200 / 1230 / 1175 / 1200; team = fronts v4 champion + Neo X5 build). One stat moved at a time, others fixed
(not cost-neutral: the point is the value of the points themselves). Paired seeds 208M.
Variants: speed 1330 / 1430; power 1150 / 1200 / 1250 / 1300; wit 1150 / 1250; guts 1125 / 1200 / 1250; stamina 1250.
Usage: loh_v4_x13_kitasan_stat_values.py N [RUN_DIR]"""
import copy, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd
from umasim import mock, opt

N = int(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else opt.run_dir("v4-x13-kitasan-stat-values")
champ = json.loads(Path("data/loh/my_team_v4_champion.json").read_text())
champ[2] = json.loads(Path("data/loh/my_team_v4_neo_no_isw.json").read_text())[2]
base = list(champ[0]["stats"])
K = {"spd": 0, "sta": 1, "pow": 2, "guts": 3, "wit": 4}
MOVES = [("spd", 1330), ("spd", 1430), ("pow", 1150), ("pow", 1200), ("pow", 1250), ("pow", 1300), ("wit", 1150), ("wit", 1250),
         ("guts", 1125), ("guts", 1200), ("guts", 1250), ("sta", 1250)]
V, meta = {"base": champ}, {}
for st, val in MOVES:
    t = copy.deepcopy(champ); s = list(base); s[K[st]] = val; t[0]["stats"] = s
    name = f"{st} {val}"; V[name] = t; meta[name] = {"stat": st, "to": val, "stats": s, "cost": mock.stat_cost(s)}
t0 = time.time()
df = mock.evaluate(V, list(range(208_000_000, 208_000_000 + N)))
df.to_csv(out / "races.csv.gz", index=False)
json.dump({"base": base, "base_cost": mock.stat_cost(base), "moves": meta}, open(out / "variants.json", "w"), indent=1)
(out / "log.txt").write_text(f"{len(df)} races {time.time() - t0:.0f}s\n")
print(f"{len(df)} races {time.time() - t0:.0f}s\ndone {out}")
