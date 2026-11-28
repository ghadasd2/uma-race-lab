"""v4 extra X10 part 1: clean value of every inherited unique on Neo's current build (X5 kit), for the "6 inherited"
question. Each skill is compared with its own no-effect clone (same lottery / condition / duration, all effect
modifiers 0), so the two races are identical until the skill fires.
  held (Moving Past, Into High Gear!, Condor's Fury): base vs the build with that skill replaced by its clone in place
  not held (Red Shift, Triumphant Pulse, Barcarole, OMG!, Operation Cacao, Bring on the Banquet!, Angling and Scheming):
    build + skill vs build + clone (both on top of the full kit)
Kitasan/Ines = v4 champion. Paired seeds 203M. Per race: placings, points, HP, whether / where the skill fired for Neo.
Usage: loh_v4_x10_neo_uniques.py N [RUN_DIR]"""
import copy, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pandas as pd
from umasim import catalog as C, engine, loh, mock, opt

N = int(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else opt.run_dir("v4-x10-neo-uniques")
logf = open(out / "log.txt", "a")
def log(*a):
    m = " ".join(str(x) for x in a); print(m, flush=True); logf.write(m + "\n"); logf.flush()
HELD = ["Moving Past, and Beyond", "Into High Gear!", "Condor's Fury"]
NEW = ["Red Shift/LP1211-M", "Triumphant Pulse", "Barcarole of Blessings", "OMG! (ﾟ∀ﾟ)  The Final Sprint! ☆", "Operation Cacao",
       "Bring on the Banquet!", "Angling and Scheming"]
T = C.skill_table(); NULL = {}
for k, n in enumerate(HELD + NEW):
    sid = C.resolve_skill(n); e = copy.deepcopy(T[sid])
    for a in e["alternatives"]:
        for f in a["effects"]:
            f["modifier"] = 0
    T[str(299300 + k)] = e; NULL[n] = str(299300 + k)
champ = json.loads(Path("data/loh/my_team_v4_champion.json").read_text())
champ[2] = json.loads(Path("data/loh/my_team_v4_neo_no_isw.json").read_text())[2]
sk = champ[2]["skills"]
def team(skills):
    t = copy.deepcopy(champ); t[2]["skills"] = skills; return t
V = {"base": (team(sk), None)}
for n in HELD:
    V[f"held {n} -> null"] = (team([NULL[n] if s == n else s for s in sk]), NULL[n])
for n in NEW:
    sid = C.resolve_skill(n)
    V[f"add {n}"] = (team(sk + [sid]), sid); V[f"add {n} null"] = (team(sk + [NULL[n]]), NULL[n])
json.dump({"held": HELD, "new": NEW, "null": NULL}, open(out / "skills.json", "w"), ensure_ascii=False, indent=1)
seeds = list(range(203_000_000, 203_000_000 + N))
csv = out / "races.csv.gz"
done = set(pd.read_csv(csv).variant.unique()) if csv.exists() else set()
t0 = time.time()
for var, (tm, sid) in V.items():
    if var in done:
        continue
    track = sid or C.resolve_skill(HELD[0])
    mm = mock.MockMatchup(tm); rows = []
    for k in range(0, N, 1000):
        part = seeds[k:k + 1000]; reqs = [mm.request(s) for s in part]
        for s, q, rp in zip(part, reqs, engine.run_requests(reqs)):
            if "error" in rp:
                raise engine.EngineError(rp["error"])
            res = rp["results"]; pl = [res[i]["finishOrder"] + 1 for i in range(3)]
            ev = [e for e in rp.get("skillEvents", []) if e["horseIndex"] == 2 and str(e["skillId"]) == track]
            gi = q["horses"][2]["gateIndex"]
            pos = [e["pos"] for e in rp.get("skillPosLog", []) if e["horseIndex"] == gi and str(e["skillId"]) == track]
            rows.append({"variant": var, "seed": s, "p0": pl[0], "p1": pl[1], "p2": pl[2],
                         "team_top3": 100 * sum(p <= 3 for p in pl) / 3, "points": sum(loh.points(p) for p in pl),
                         **{f"hp{i}": bool(res[i].get("hpEmptyOnRace")) for i in range(3)},
                         "neo_t": res[2]["finishTimeRaw"], "fired": bool(ev), "fire_pos": pos[0] if pos else None})
    pd.DataFrame(rows).to_csv(csv, mode="a", header=not csv.exists(), index=False)
    log(f"{var}: {N} races {time.time() - t0:.0f}s")
log("done", out)
