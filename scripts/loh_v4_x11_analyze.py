"""Analyse loh_v4_x11_nimble_redshift.py. Usage: loh_v4_x11_analyze.py RUN_DIR"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

run = Path(sys.argv[1])
A = pd.read_csv(run / "partA.csv.gz"); B = pd.read_csv(run / "partB.csv.gz")
for X in (A, B):
    X["neo_top3"] = (X.p2 <= 3) * 100.0
lines = []
def say(*a):
    m = " ".join(str(x) for x in a); print(m); lines.append(m)
def ci(d):
    d = pd.Series(d, dtype=float).dropna(); se = d.std(ddof=1) / np.sqrt(len(d)); return d.mean(), d.mean() - 1.96 * se, d.mean() + 1.96 * se
fmt = lambda t, nd=2: f"{t[0]:+.{nd}f} [{t[1]:+.{nd}f}, {t[2]:+.{nd}f}]"
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
WA = {c: A.pivot(index="seed", columns="variant", values=c) for c in ("team_top3", "neo_top3", "points", "p2", "hp2", "fired")}
say(f"part A: {len(WA['team_top3'])} paired races per variant (seeds 206M); part B: {B.seed.nunique()} dense-frame races (206.5M)")
rows = []
for a, b, nm in (("base", "nn_null", "Nimble Navigator, holding value (real vs no-effect)"),
                 ("nn_accel", "nn_null", "  accel part only"), ("nn_lane", "nn_null", "  lane part only"),
                 ("rs", "rs_null", "Red Shift added, Condor's Fury present"),
                 ("rs_noC", "rs_noC_null", "Red Shift added, Condor's Fury absent"),
                 ("rs_null", "rs_noC_null", "Condor's Fury holding value (with Red Shift slot empty)")):
    dp = WA["p2"][a] - WA["p2"][b]
    rows.append({"comparison": nm, "team top-3": fmt(ci(WA["team_top3"][a] - WA["team_top3"][b])),
                 "Neo top-3": fmt(ci(WA["neo_top3"][a] - WA["neo_top3"][b])), "points": fmt(ci(WA["points"][a] - WA["points"][b])),
                 "fires %": 100 * WA["fired"][a].mean(), "Neo higher %": 100 * (dp < 0).mean(), "Neo lower %": 100 * (dp > 0).mean(),
                 "Neo HP-out %": 100 * WA["hp2"][a].mean()})
say(pd.DataFrame(rows).round(2).to_string(index=False))

say("\npart B, at the moment the skill fires (from the no-effect twin, i.e. the natural race):")
rows = []
for real, null, nm in (("base", "nn_null", "Nimble Navigator"), ("rs", "rs_null", "Red Shift (Condor's present)"),
                       ("rs_noC", "rs_noC_null", "Red Shift (no Condor's)")):
    x = B[B.variant == real].set_index("seed"); y = B[B.variant == null].set_index("seed").loc[x.index]
    f = x.fired.astype(bool)
    x, y = x[f], y[f]
    room = (y.v_peak_after - y.v0)
    rows.append({"skill": nm, "fires %": 100 * f.mean(), "median position m": y.pos0.median(), "speed at fire m/s": y.v0.mean(),
                 "room to accelerate m/s (peak after - now)": room.mean(), "% fires with < 0.3 m/s room": 100 * (room < 0.3).mean(),
                 "front-blocked at fire %": 100 * y.blocked_at_fire.mean(), "blocked s in window": y.blocked_s_window.mean(),
                 "changing lanes s in window": y.moving_s_window.mean(),
                 "Condor's active %": 100 * y.condor_active.mean(), "Moving Past active %": 100 * y.movingpast_active.mean(),
                 "metres gained by window end": fmt(ci(x.pos_end - y.pos_end), 2),
                 "metres gained +10 s": fmt(ci(x.pos_end10 - y.pos_end10), 2),
                 "speed gained at window end": fmt(ci(x.v_end - y.v_end), 3)})
say(pd.DataFrame(rows).set_index("skill").T.round(2).to_string())

say("\nNimble Navigator split by blocked-at-fire (part B, real vs twin):")
x = B[B.variant == "base"].set_index("seed"); y = B[B.variant == "nn_null"].set_index("seed").loc[x.index]
f = x.fired.astype(bool)
for lab, m in (("front-blocked when it fires", y.blocked_at_fire.astype(bool) & f), ("not blocked", ~y.blocked_at_fire.astype(bool) & f)):
    say(f"  {lab}: {100 * m.sum() / f.sum():.1f} % of firings; metres gained {fmt(ci(x.pos_end[m] - y.pos_end[m]))}, "
        f"room to accelerate {(y.v_peak_after[m] - y.v0[m]).mean():.2f} m/s, blocked {y.blocked_s_window[m].mean():.2f} s of the window")
for v in ("nn_accel", "nn_lane"):
    xa = B[B.variant == v].set_index("seed").loc[x.index]
    say(f"  {v}: metres gained by window end {fmt(ci(xa.pos_end[f] - y.pos_end[f]))}")
say("\nRed Shift split by whether Condor's Fury is already active (rs vs rs_null):")
x = B[B.variant == "rs"].set_index("seed"); y = B[B.variant == "rs_null"].set_index("seed").loc[x.index]
f = x.fired.astype(bool)
for lab, m in (("Condor's active", y.condor_active.astype(bool) & f), ("Condor's not active", ~y.condor_active.astype(bool) & f)):
    say(f"  {lab}: {100 * m.sum() / f.sum():.1f} % of firings; metres gained {fmt(ci(x.pos_end[m] - y.pos_end[m]))}, "
        f"room to accelerate {(y.v_peak_after[m] - y.v0[m]).mean():.2f} m/s")
(run / "analysis.txt").write_text("\n".join(lines) + "\n")
