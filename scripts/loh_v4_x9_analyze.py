"""Analyse a loh_v4_x9_neo_omg.py run. Usage: loh_v4_x9_analyze.py RUN_DIR"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd
from umasim import mock

run = Path(sys.argv[1])
X = pd.read_csv(run / "races.csv.gz", keep_default_na=False, na_values=[""])
X["neo_top3"] = (X.p2 <= 3) * 100.0
W = {c: X.pivot(index="seed", columns="variant", values=c) for c in ("team_top3", "neo_top3", "points", "p2", "neo_t", "fired")}
lines = []
def say(*a):
    m = " ".join(str(x) for x in a); print(m); lines.append(m)
def ci(d):
    d = d.dropna(); se = d.std(ddof=1) / np.sqrt(len(d)); return d.mean(), d.mean() - 1.96 * se, d.mean() + 1.96 * se
def fmt(t, nd=2):
    return f"{t[0]:+.{nd}f} [{t[1]:+.{nd}f}, {t[2]:+.{nd}f}]"
pd.set_option("display.width", 250)
say(f"{len(W['team_top3'])} paired races per variant (seeds 202M); Neo = X5 build, Kitasan/Ines = v4 champion")
rows = []
for a, b, nm in (("top", "top-null", "added on top: real vs no-effect twin (clean)"),
                 ("top-speed", "top-null", "on top, speed part only vs twin"),
                 ("top", "top-speed", "on top, lane part (real - speed only)"),
                 ("top", "base", "added on top vs base"),
                 ("swap", "swap-null", "swap for Moving Past: real vs twin (clean)"),
                 ("swap", "base", "swap for Moving Past vs base (net, incl. losing Moving Past)"),
                 ("swap-null", "base", "Moving Past replaced by nothing vs base (= -value of Moving Past + RNG)")):
    rows.append({"comparison": nm, "team top-3": fmt(ci(W["team_top3"][a] - W["team_top3"][b])),
                 "Neo top-3": fmt(ci(W["neo_top3"][a] - W["neo_top3"][b])), "points": fmt(ci(W["points"][a] - W["points"][b]))})
say(pd.DataFrame(rows).to_string(index=False))
say("\nlevels: " + ", ".join(f"{v} {W['team_top3'][v].mean():.2f} % (Neo {W['neo_top3'][v].mean():.2f})" for v in W["team_top3"].columns))
for v in ("top", "swap"):
    x = X[X.variant == v]
    say(f"{v}: fires {100 * x.fired.mean():.1f} % of races at {x.fire_pos.quantile(.1):.0f} / {x.fire_pos.median():.0f} / "
        f"{x.fire_pos.quantile(.9):.0f} m (p10 / median / p90)")
say("\nHP-out % (Kitasan / Ines / Neo) and Neo floor:")
for v in X.variant.unique():
    x = X[X.variant == v]; k = int(x.hp2.sum()); n = len(x); ub = 100 * mock.wilson_ub(k, n)
    st = "ok" if ub <= 100 * mock.HP_FLOOR else ("marginal" if 100 * k / n <= 100 * mock.HP_FLOOR else "fail")
    say(f"  {v}: {100 * x.hp0.mean():.2f} / {100 * x.hp1.mean():.2f} / {100 * x.hp2.mean():.2f} (ub {ub:.2f}, {st})")

say("\nhurt vs help (Neo's place, real vs twin, same race until it fires):")
for a, b in (("top", "top-null"), ("top-speed", "top-null"), ("swap", "swap-null")):
    dp = W["p2"][a] - W["p2"][b]; nt = W["p2"][b] <= 3; ft = W["p2"][a] <= 3; f = W["fired"][a].astype(bool)
    say(f"  {a}: Neo higher {100 * (dp < 0).mean():.2f} %, lower {100 * (dp > 0).mean():.2f} %, same {100 * (dp == 0).mean():.2f} %; "
        f"top-3 gained {100 * (~nt & ft).mean():.2f} %, lost {100 * (nt & ~ft).mean():.2f} %; "
        f"in races where it fired: higher {100 * (dp[f] < 0).mean():.2f} %, lower {100 * (dp[f] > 0).mean():.2f} %; "
        f"finish time {fmt(ci(W['neo_t'][a][f] - W['neo_t'][b][f]), 3)} s")
(run / "analysis.txt").write_text("\n".join(lines) + "\n")
