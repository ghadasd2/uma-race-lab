"""v4 extra X9: OMG! (ﾟ∀ﾟ) The Final Sprint! ☆ (inherited, 900191) on Neo's current build (X5 kit).
Skill: +0.15 m/s target speed and +0.015 lane move speed for 7.2 s when change_order_up_end_after >= 2 (gained 2+
places late in the race); wit-checked, 200 SP. The lane part also triggers the engine's moving-lane target-speed bonus
(+sqrt(0.0002 * power) while changing lanes), the same mechanism as Ignited Spirit WIT.
Variants (Kitasan/Ines = v4 champion):
  base; top = added on top (24 skills, 4 inherited: over the limits); top-null = no-effect twin (same lottery /
  condition, identical race until it fires); top-speed = speed part only (no lane effect);
  swap = replaces Moving Past, and Beyond (inherited 200 <-> 200, legal); swap-null = its no-effect twin.
Per race: placings, points, HP, whether / where / when it fired for Neo. Paired seeds 202M.
Usage: loh_v4_x9_neo_omg.py N [RUN_DIR]"""
import copy, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pandas as pd
from umasim import catalog as C, engine, loh, mock, opt

N = int(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else opt.run_dir("v4-x9-neo-omg")
logf = open(out / "log.txt", "a")
def log(*a):
    m = " ".join(str(x) for x in a); print(m, flush=True); logf.write(m + "\n"); logf.flush()
OMG = "900191"; T = C.skill_table()
def clone(new_id, keep_types):
    e = copy.deepcopy(T[OMG])
    for a in e["alternatives"]:
        for f in a["effects"]:
            if f["type"] not in keep_types:
                f["modifier"] = 0
    T[new_id] = e; return new_id
NULL, SPEED = clone("299201", ()), clone("299202", (27,))
log("effects:", {k: [(f["type"], f["modifier"]) for f in T[k]["alternatives"][0]["effects"]] for k in (OMG, NULL, SPEED)})
champ = json.loads(Path("data/loh/my_team_v4_champion.json").read_text())
champ[2] = json.loads(Path("data/loh/my_team_v4_neo_no_isw.json").read_text())[2]
sk = champ[2]["skills"]
def team(skills):
    t = copy.deepcopy(champ); t[2]["skills"] = skills; return t
swap = lambda sid: [sid if s == "Moving Past, and Beyond" else s for s in sk]
V = {"base": (team(sk), None), "top": (team(sk + [OMG]), OMG), "top-null": (team(sk + [NULL]), NULL),
     "top-speed": (team(sk + [SPEED]), SPEED), "swap": (team(swap(OMG)), OMG), "swap-null": (team(swap(NULL)), NULL)}
seeds = list(range(202_000_000, 202_000_000 + N))
csv = out / "races.csv.gz"
done = set(pd.read_csv(csv).variant.unique()) if csv.exists() else set()
t0 = time.time()
for var, (tm, sid) in V.items():
    if var in done:
        continue
    mm = mock.MockMatchup(tm); rows = []
    for k in range(0, N, 1000):
        part = seeds[k:k + 1000]; reqs = [mm.request(s) for s in part]
        for s, q, rp in zip(part, reqs, engine.run_requests(reqs)):
            if "error" in rp:
                raise engine.EngineError(rp["error"])
            res = rp["results"]; pl = [res[i]["finishOrder"] + 1 for i in range(3)]
            ev = [e for e in rp.get("skillEvents", []) if e["horseIndex"] == 2 and sid and str(e["skillId"]) == sid]
            gi = q["horses"][2]["gateIndex"]
            pos = [e["pos"] for e in rp.get("skillPosLog", []) if e["horseIndex"] == gi and sid and str(e["skillId"]) == sid]
            rows.append({"variant": var, "seed": s, "p0": pl[0], "p1": pl[1], "p2": pl[2],
                         "team_top3": 100 * sum(p <= 3 for p in pl) / 3, "points": sum(loh.points(p) for p in pl),
                         **{f"hp{i}": bool(res[i].get("hpEmptyOnRace")) for i in range(3)},
                         "neo_t": res[2]["finishTimeRaw"], "fired": bool(ev), "fire_t": ev[0]["t"] if ev else None,
                         "fire_pos": pos[0] if pos else None, "gate": gi + 1})
    pd.DataFrame(rows).to_csv(csv, mode="a", header=not csv.exists(), index=False)
    log(f"{var}: {N} races {time.time() - t0:.0f}s")
log("done", out)
