"""v4 extra X11: why Nimble Navigator and Red Shift/LP1211-M add little for Neo (mechanism study, X5 build).
Nimble Navigator (200492, held): +0.2 m/s^2 accel and +0.005 lane speed for 7.2 s in the last spurt after the runner
directly ahead has been within 2.5 m and ~1 lane for 1 s. Red Shift/LP1211-M (900041, inherited): +0.2 m/s^2 for
5.8 s in the final corner while in the top 5 (Condor's Fury 910141: same effect, final corner, overtaking, 4th-9th).
No-effect / partial clones keep each skill's lottery and condition, so races are identical until it fires.
Variants (Kitasan/Ines = v4 champion):
  base (NN real), nn_null, nn_accel (accel part only), nn_lane (lane part only);
  rs (+Red Shift), rs_null; rs_noC (+Red Shift, Condor's Fury -> no-effect clone), rs_noC_null.
Part A: outcomes, N races per variant, no frames (seeds 206M). Part B: dense frames, M races (seeds 206.5M): at the
skill's firing, Neo's speed, whether she is front-blocked, the speed she reaches afterwards (room to accelerate),
lane movement, metres gained vs the twin, and which of her other accel skills are active.
Usage: loh_v4_x11_nimble_redshift.py N M [RUN_DIR]"""
import copy, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd
from umasim import catalog as C, engine, loh, mock, opt

N, M = int(sys.argv[1]), int(sys.argv[2])
out = Path(sys.argv[3]) if len(sys.argv) > 3 else opt.run_dir("v4-x11-nimble-redshift")
logf = open(out / "log.txt", "a")
def log(*a):
    m = " ".join(str(x) for x in a); print(m, flush=True); logf.write(m + "\n"); logf.flush()
NN, RS, CF, MP = "200492", "900041", "910141", "900591"
T = C.skill_table()
def clone(src, new_id, keep=()):
    e = copy.deepcopy(T[src])
    for a in e["alternatives"]:
        for f in a["effects"]:
            if f["type"] not in keep:
                f["modifier"] = 0
    T[new_id] = e; return new_id
NN0, NNA, NNL = clone(NN, "299401"), clone(NN, "299402", (31,)), clone(NN, "299403", (28,))
RS0, CF0 = clone(RS, "299404"), clone(CF, "299405")
champ = json.loads(Path("data/loh/my_team_v4_champion.json").read_text())
champ[2] = json.loads(Path("data/loh/my_team_v4_neo_no_isw.json").read_text())[2]
sk = champ[2]["skills"]
def team(skills):
    t = copy.deepcopy(champ); t[2]["skills"] = skills; return t
rep_ = lambda a, b: [b if s == a else s for s in sk]
noC = [CF0 if s == "Condor's Fury" else s for s in sk]
V = {"base": (team(sk), NN), "nn_null": (team(rep_("Nimble Navigator", NN0)), NN0),
     "nn_accel": (team(rep_("Nimble Navigator", NNA)), NNA), "nn_lane": (team(rep_("Nimble Navigator", NNL)), NNL),
     "rs": (team(sk + [RS]), RS), "rs_null": (team(sk + [RS0]), RS0),
     "rs_noC": (team(noC + [RS]), RS), "rs_noC_null": (team(noC + [RS0]), RS0)}
DT = 1 / 15


def outcome(rp, var, s, sid):
    res = rp["results"]; pl = [res[i]["finishOrder"] + 1 for i in range(3)]
    ev = [e for e in rp.get("skillEvents", []) if e["horseIndex"] == 2 and str(e["skillId"]) == sid]
    return {"variant": var, "seed": s, "p0": pl[0], "p1": pl[1], "p2": pl[2], "team_top3": 100 * sum(p <= 3 for p in pl) / 3,
            "points": sum(loh.points(p) for p in pl), "hp2": bool(res[2].get("hpEmptyOnRace")), "neo_t": res[2]["finishTimeRaw"],
            "fired": bool(ev), "fire_t": ev[0]["t"] if ev else None, "dur": ev[0]["duration"] if ev else None}


def mechanism(rp, row):
    if not row["fired"]:
        return row
    fr = rp["frames"]; t = np.array([f["t"] for f in fr])
    pos = np.array([f["horses"][2]["pos"] for f in fr]); v = np.array([f["horses"][2]["speed"] for f in fr])
    lane = np.array([f["horses"][2]["lane"] for f in fr]); blk = np.array([f["horses"][2]["blockFrontHorseIndex"] >= 0 for f in fr])
    t0, du = row["fire_t"], row["dur"]; k0 = int(np.searchsorted(t, t0)); k1 = int(np.searchsorted(t, t0 + du))
    k2 = int(np.searchsorted(t, t0 + du + 5))
    w = slice(k0, max(k1, k0 + 1))
    acts = {str(e["skillId"]): (e["t"], e["t"] + e["duration"]) for e in rp.get("skillEvents", []) if e["horseIndex"] == 2}
    row.update({"pos0": float(np.interp(t0, t, pos)), "v0": float(np.interp(t0, t, v)),
                "v_peak_after": float(v[k0:k2].max()) if k2 > k0 else None,
                "blocked_at_fire": bool(blk[min(k0, len(blk) - 1)]), "blocked_s_window": float(blk[w].sum() * DT),
                "moving_s_window": float((np.abs(np.diff(lane[max(k0 - 1, 0):k1])) > 1e-7).sum() * DT),
                "pos_end": float(np.interp(t0 + du, t, pos)), "pos_end10": float(np.interp(t0 + du + 10, t, pos)),
                "v_end": float(np.interp(t0 + du, t, v)),
                "condor_active": CF in acts and acts[CF][0] <= t0 + du and acts[CF][1] >= t0,
                "movingpast_active": MP in acts and acts[MP][0] <= t0 + du and acts[MP][1] >= t0})
    return row


t0 = time.time()
for part, n, seed0, frames in (("A", N, 206_000_000, False), ("B", M, 206_500_000, True)):
    csv = out / f"part{part}.csv.gz"
    done = set(pd.read_csv(csv).variant.unique()) if csv.exists() else set()
    for var, (tm, sid) in V.items():
        if var in done:
            continue
        mm = mock.MockMatchup(tm); rows = []; step = 40 if frames else 1000
        for k in range(0, n, step):
            part_seeds = list(range(seed0 + k, seed0 + min(k + step, n)))
            reqs = []
            for s in part_seeds:
                q = mm.request(s)
                if frames:
                    q["omitFrames"] = False; q["retainAllFrames"] = True
                reqs.append(q)
            for s, rp in zip(part_seeds, engine.run_requests(reqs)):
                if "error" in rp:
                    raise engine.EngineError(rp["error"])
                r = outcome(rp, var, s, sid)
                rows.append(mechanism(rp, r) if frames else r)
        pd.DataFrame(rows).to_csv(csv, mode="a", header=not csv.exists(), index=False)
        log(f"part {part} {var}: {n} races {time.time() - t0:.0f}s")
log("done", out)
