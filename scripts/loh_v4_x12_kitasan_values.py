"""v4 extra X12: clean holding value of every skill in New Year Kitasan's kit (for a skill purchase priority).
Each skill is replaced in place by its no-effect clone (same lottery, condition, duration; all effect modifiers 0), so
the race is identical to the base race until that skill would fire. Team = Kitasan/Ines v4 champion + Neo X5 build.
Per race: placings, points, HP-out, and whether the skill fired for Kitasan. Paired seeds 207M.
Usage: loh_v4_x12_kitasan_values.py N [RUN_DIR]"""
import copy, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pandas as pd
from umasim import catalog as C, engine, loh, mock, opt

N = int(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else opt.run_dir("v4-x12-kitasan-values")
logf = open(out / "log.txt", "a")
def log(*a):
    m = " ".join(str(x) for x in a); print(m, flush=True); logf.write(m + "\n"); logf.flush()
champ = json.loads(Path("data/loh/my_team_v4_champion.json").read_text())
champ[2] = json.loads(Path("data/loh/my_team_v4_neo_no_isw.json").read_text())[2]
sk = champ[0]["skills"]; T = C.skill_table(); NULL = {}
for k, s in enumerate(sk):
    sid = C.resolve_skill(s); e = copy.deepcopy(T[sid])
    for a in e["alternatives"]:
        for f in a["effects"]:
            f["modifier"] = 0
    T[str(299500 + k)] = e; NULL[s] = str(299500 + k)
def team(skills):
    t = copy.deepcopy(champ); t[0]["skills"] = skills; return t
V = {"base": (team(sk), None)}
for s in sk:
    V[f"null {s}"] = (team([NULL[s] if x == s else x for x in sk]), NULL[s])
json.dump({"skills": sk, "null": NULL}, open(out / "skills.json", "w"), ensure_ascii=False, indent=1)
seeds = list(range(207_000_000, 207_000_000 + N))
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
            fired = sid is not None and any(e["horseIndex"] == 0 and str(e["skillId"]) == sid for e in rp.get("skillEvents", []))
            rows.append({"variant": var, "seed": s, "p0": pl[0], "p1": pl[1], "p2": pl[2],
                         "team_top3": 100 * sum(p <= 3 for p in pl) / 3, "points": sum(loh.points(p) for p in pl),
                         **{f"hp{i}": bool(res[i].get("hpEmptyOnRace")) for i in range(3)}, "fired": fired})
    pd.DataFrame(rows).to_csv(csv, mode="a", header=not csv.exists(), index=False)
    log(f"{var}: {N} races {time.time() - t0:.0f}s")
log("done", out)
