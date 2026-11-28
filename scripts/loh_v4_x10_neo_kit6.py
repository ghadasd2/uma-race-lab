"""v4 extra X10 part 2: best Neo kit when the inherited-unique limit is raised from 3 to 6 (user what-if).
Start = Neo's current build (X5 kit); Kitasan/Ines = v4 champion. Same rules as X5 otherwise: <= 23 skills incl. unique,
one skill per tier group, ESP 4500-4600, no position-risk lane skills (Ignited Spirit WIT, Prudent Positioning, OMG!),
no stamina-drain skills, no Pedal to the Metal; Angling and Scheming never fires for Neo (X10 part 1) so it is left out.
Priors: X10 part-1 clean values for every inherited unique (values.json), X5 priors for the rest.
Stages (reference 'base' = current X5 build):
  1 kits: removals of low-value held skills x adds (incl. inherited uniques), ranked by prior with family discounts and a
    diversity cap; the best kits that stay within 3 inherited are carried through every round (to isolate the limit);
    halving 2,000 -> 6,000 -> 17,500 races (seeds 204.0M / 204.1M / 204.2M)
  2 stats: winning kit x cost-neutral stat moves, 9,000 races (204.4M)
  3 validation: 17,500 unseen races (205M): current build, best overall, best with <= 3 inherited, best with 4+ inherited
Usage: loh_v4_x10_neo_kit6.py VALUES_JSON [RUN_DIR] [K]"""
import copy, itertools, json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd
from umasim import buildgen as G, catalog as C, esp, mock, opt

VALUES = json.load(open(sys.argv[1]))
out = Path(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].isdigit() else opt.run_dir("v4-x10-neo-kit6")
K = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 48
MAX_INH = 6
SCALE = float(os.environ.get("X10_SCALE", "1")); sz = lambda n: max(50, int(n * SCALE))
logf = open(out / "log.txt", "a")
def log(*a):
    m = " ".join(str(x) for x in a); print(m, flush=True); logf.write(m + "\n"); logf.flush()
RES = Path("data/loh/results/v4")
NEO = 2
champ = json.loads(Path("data/loh/my_team_v4_champion.json").read_text())
champ[NEO] = json.loads(Path("data/loh/my_team_v4_neo_no_isw.json").read_text())[NEO]
neo0 = champ[NEO]
EVOLVED = set(G.EVOLVED["Neo Universe"])
EXCLUDE = {"Ignited Spirit WIT", "Prudent Positioning", "Keep Going!", "Full Throttle", "Racing Spirit: Stamina",
           "Pedal to the Metal", "Mad Dash", "OMG! (ﾟ∀ﾟ)  The Final Sprint! ☆", "Angling and Scheming"}
EXTRA = ["Condor's Fury", "Latch On", "Break the Mold", "Triumphant Pulse", "Barcarole of Blessings",
         "Racing Spirit: Power", "Straightaway Acceleration", "Red Shift/LP1211-M", "Operation Cacao", "Bring on the Banquet!"]
BOX = [(1350, 1500), (950, 1300), (1100, 1250), (1000, 1250), (1100, 1250)]
STAT = ["spd", "sta", "pow", "guts", "wit"]

sv = pd.read_csv(RES / "A6" / "skill_values.csv"); sv = sv[sv.uma == "Neo Universe"]
HOLD = {r.skill: -r.d_team_top3 for r in sv[sv.test == "drop"].itertuples()}
ADDV = {r.skill: r.d_team_top3 for r in sv[sv.test == "add"].itertuples()}
HOLD.update({"Slick Surge": 0.26, "Into High Gear!": 0.73})
ADDV.update({"Latch On": 0.43, "Break the Mold": 0.40, "Racing Spirit: Power": 0.25, "Straightaway Acceleration": 0.16})
for s, v in VALUES.items():                                   # clean X10 values for the inherited uniques
    (HOLD if v["kind"] == "hold" else ADDV)[s] = v["team_pp"]
for s in ("Groundwork", "Medium Straightaways ◎", "Straightaway Adept"):   # added in X5: hold prior = their add prior
    HOLD.setdefault(s, ADDV.get(s, 0.3))
pool = sorted({p["skill"] for p in G.candidates(neo0)} | set(EXTRA))
cand_add = [s for s in pool if s not in neo0["skills"] and s not in EXCLUDE and ADDV.get(s, 0) > 0.05]
held = list(neo0["skills"])
removable = [s for s in held if s not in EVOLVED and HOLD.get(s, 0) <= 0.3]
kind = lambda s: esp.kind(C.resolve_skill(s))
COST = {s: G.build_esp([s]) for s in set(pool) | set(held)}
GRP = {s: G._group(s) for s in COST}
INH = {s: kind(s) == "inherited" for s in COST}
log("candidate adds (prior):", {s: round(ADDV[s], 2) for s in sorted(cand_add, key=lambda s: -ADDV[s])})
log("removable held (hold prior):", {s: round(HOLD.get(s, 0), 2) for s in sorted(removable, key=lambda s: HOLD.get(s, 0))})
FAMILY = {"Medium Straightaways ◎": "straight", "Medium Straightaways ○": "straight", "Late Surger Straightaways ○": "straight",
          "Straightaway Adept": "straight", "Straightaway Acceleration": "straight", "Professor of Curvature": "corner",
          "Corner Adept ○": "corner", "Late Surger Corners ◎": "corner"}
DISCOUNT = [1.0, 0.6, 0.4, 0.3]


def add_prior(A):
    tot, seen = 0.0, {}
    for s in sorted(A, key=lambda x: -ADDV[x]):
        f = FAMILY.get(s); k = seen.get(f, 0) if f else 0
        tot += ADDV[s] * DISCOUNT[min(k, 3)]
        if f:
            seen[f] = k + 1
    return tot


def legal(sk, max_inh=MAX_INH):
    if len(sk) + 1 > G.MAX_SKILLS or any(s in EXCLUDE for s in sk):
        return False
    gr = [GRP[s] for s in sk]
    if len(gr) != len(set(gr)) or sum(INH[s] for s in sk) > max_inh:
        return False
    return 4500 <= sum(COST[s] for s in sk) <= 4600


def team_with(skills, stats=None):
    t = copy.deepcopy(champ); t[NEO]["skills"] = list(skills)
    if stats:
        t[NEO]["stats"] = list(stats)
    return t


def name_of(sk):
    rem = [s for s in held if s not in sk]; add = [s for s in sk if s not in held]
    return "-" + "/".join(rem) + (" +" + "/".join(add) if add else "")


def evaluate(teams, seeds):
    df = mock.evaluate(teams, seeds); s = mock.summarize(df)
    w = df.assign(neo=(df.p2 <= 3) * 100.0).pivot(index="seed", columns="variant", values="neo")
    s["neo_top3"] = s.variant.map(w.mean())
    d = w.sub(w["base"], axis=0); se = d.std(ddof=1) / np.sqrt(len(d))
    s["d_neo"] = s.variant.map(d.mean()); s["d_neo_lo"] = s.variant.map(d.mean() - 1.96 * se)
    s["neo_hp_ub%"] = [100 * mock.wilson_ub(int(df[df.variant == v].hp2.sum()), int((df.variant == v).sum())) for v in s.variant]
    return df, s


f1 = out / "stage1_final.csv"
if not f1.exists():
    kits = {}
    e0 = sum(COST[s] for s in held)
    adds_by_n = {a: [(A, sum(COST[x] for x in A)) for A in itertools.combinations(cand_add, a)
                     if len({GRP[x] for x in A}) == a] for a in range(1, 5)}
    for r in range(1, 5):
        for R in itertools.combinations(removable, r):
            base = [s for s in held if s not in R]; eb = e0 - sum(COST[x] for x in R)
            for a in range(1, min(r + 1, 4) + 1):
                for A, ca in adds_by_n[a]:
                    if not 4500 <= eb + ca <= 4600:
                        continue
                    sk = base + list(A)
                    if legal(sk):
                        prior = add_prior(A) - sum(HOLD.get(s, 0) for s in R)
                        if prior > kits.get(frozenset(A), (None, -9))[1]:
                            kits[frozenset(A)] = (tuple(sk), prior)
    kits = dict(kits.values())
    ninh = lambda k: sum(INH[s] for s in k)
    log(f"{len(kits)} legal kits; with > 3 inherited: {sum(ninh(k) > 3 for k in kits)}")
    ranked = sorted(kits.items(), key=lambda kv: -kv[1])
    chosen, uses = [], {}
    for k, _ in ranked:
        A = [s for s in k if s not in held]
        if any(uses.get(a, 0) >= K // 2 for a in A):
            continue
        chosen.append(k)
        for a in A:
            uses[a] = uses.get(a, 0) + 1
        if len(chosen) == K:
            break
    le3 = [k for k, _ in ranked if ninh(k) <= 3 and k not in chosen][:8]
    gt3 = [k for k, _ in ranked if ninh(k) > 3 and k not in chosen + le3][:12]     # the limit's whole point
    chosen += le3 + gt3
    teams = {"base": champ}; meta = {}
    for k in chosen:
        nm = name_of(k); teams[nm] = team_with(k)
        meta[nm] = {"skills": list(k), "prior": kits[k], "esp": G.build_esp(list(k)), "inherited": ninh(k)}
    json.dump(meta, open(out / "stage1_kits.json", "w"), ensure_ascii=False, indent=1)
    log("chosen kits by inherited count:", pd.Series([m["inherited"] for m in meta.values()]).value_counts().sort_index().to_dict())
    keep = list(teams)
    for rnd, (n, top, seed0) in enumerate(((2000, 12, 204_000_000), (6000, 5, 204_100_000), (17500, None, 204_200_000))):
        t0 = time.time()
        df, s = evaluate({k: teams[k] for k in keep}, list(range(seed0, seed0 + sz(n))))
        s["prior"] = s.variant.map(lambda v: meta.get(v, {}).get("prior")); s["inherited"] = s.variant.map(lambda v: meta.get(v, {}).get("inherited"))
        s = s.sort_values("top3", ascending=False); s.to_csv(out / f"stage1_round{rnd}.csv", index=False)
        log(f"stage 1 round {rnd}: {len(keep)} x {n} races {time.time() - t0:.0f}s")
        log(s[["variant", "inherited", "top3", "d_top3", "d_top3_lo", "d_top3_hi", "neo_top3", "d_neo", "hp2%", "neo_hp_ub%", "prior"]].head(16).round(2).to_string(index=False))
        if top is None:
            break
        lenient = s[(s["hp2%"] <= 2.5) & (s.variant != "base")]
        nxt = list(lenient.variant[:top])
        best_le3 = lenient[lenient.inherited <= 3].variant[:2].tolist()
        best_gt3 = lenient[lenient.inherited > 3].variant[:3].tolist()
        keep = ["base"] + nxt + [v for v in best_le3 + best_gt3 if v not in nxt]
    s.to_csv(f1, index=False)
s1 = pd.read_csv(f1); meta = json.load(open(out / "stage1_kits.json"))
ok = s1[(s1.variant != "base") & (s1["hp2%"] <= 100 * mock.HP_FLOOR)]
win = ok.iloc[0].variant
win3 = ok[ok.inherited <= 3].iloc[0].variant if (ok.inherited <= 3).any() else None
win4 = ok[ok.inherited > 3].iloc[0].variant if (ok.inherited > 3).any() else None
log("stage 1 winner:", win, f"({meta[win]['inherited']} inherited) | best with <= 3 inherited:", win3, "| best with 4+:", win4)

f2 = out / "stage2.csv"
if not f2.exists():
    sk = meta[win]["skills"]; st0 = list(neo0["stats"])
    def move(frm, to, step):
        st = list(st0); before = mock.stat_cost(st); st[frm] -= step; freed = before - mock.stat_cost(st)
        while True:
            t = list(st); t[to] += 5
            if mock.stat_cost(t) - mock.stat_cost(st) > freed or t[to] > BOX[to][1]:
                break
            freed -= mock.stat_cost(t) - mock.stat_cost(st); st = t
        return st
    teams = {"base": team_with(sk, st0)}
    for frm, to, step in ((3, 4, 50), (3, 4, 100), (3, 0, 50), (3, 0, 100), (0, 1, 50), (0, 4, 50), (3, 1, 50), (0, 3, 50)):
        st = move(frm, to, step)
        if all(lo <= v <= hi for v, (lo, hi) in zip(st, BOX)) and mock.stat_cost(st) <= mock.COST_BUDGET and st != st0:
            teams[f"kit, {STAT[frm]}-{step}->{STAT[to]} {st}"] = team_with(sk, st)
    t0 = time.time()
    df, s = evaluate(teams, list(range(204_400_000, 204_400_000 + sz(9000))))
    s = s.sort_values("top3", ascending=False); s.to_csv(f2, index=False)
    log(f"stage 2 (stats, reference = winning kit with current stats): {len(teams)} x 9000 races {time.time() - t0:.0f}s")
    log(s[["variant", "top3", "d_top3", "d_top3_lo", "d_top3_hi", "neo_top3", "d_neo", "hp2%", "neo_hp_ub%"]].round(2).to_string(index=False))
s2 = pd.read_csv(f2)
cand = s2[(s2.variant != "base") & (s2.d_top3_lo > 0) & (s2["hp2%"] <= 100 * mock.HP_FLOOR)]
final_stats = json.loads(cand.iloc[0].variant.split(" ", 2)[2]) if len(cand) else list(neo0["stats"])
log("final stats:", final_stats)

f3 = out / "stage3.csv"
if not f3.exists():
    teams = {"base": champ, "best overall": team_with(meta[win]["skills"], final_stats)}
    if win3 and win3 != win:
        teams["best, up to 3 inherited"] = team_with(meta[win3]["skills"], final_stats)
    if win4 and win4 != win:
        teams["best, 4+ inherited"] = team_with(meta[win4]["skills"], final_stats)
    t0 = time.time()
    df, s = evaluate(teams, list(range(205_000_000, 205_000_000 + sz(17500))))
    df.to_csv(out / "stage3_races.csv.gz", index=False); s.to_csv(f3, index=False)
    log(f"stage 3 validation: {len(teams)} x 17500 races {time.time() - t0:.0f}s")
    log(s[["variant", "top3", "d_top3", "d_top3_lo", "d_top3_hi", "points", "neo_top3", "d_neo", "d_neo_lo", "hp0%", "hp1%", "hp2%", "neo_hp_ub%"]].round(2).to_string(index=False))
    w = df.pivot(index="seed", columns="variant", values="top3") * 100
    names = {v: meta[k]["inherited"] for v, k in (("best overall", win), ("best, up to 3 inherited", win3), ("best, 4+ inherited", win4)) if k}
    for a in w.columns:
        for b in w.columns:
            if a < b and a != "base" and b != "base":
                d = w[a] - w[b]; se = d.std(ddof=1) / np.sqrt(len(d))
                log(f"{a} ({names.get(a)} inh.) - {b} ({names.get(b)} inh.): {d.mean():+.2f} [{d.mean() - 1.96 * se:+.2f}, {d.mean() + 1.96 * se:+.2f}]")
opt.save_team(out / "neo_inh6_team.json", team_with(meta[win]["skills"], final_stats))
if win3:
    opt.save_team(out / "neo_inh3_team.json", team_with(meta[win3]["skills"], final_stats))
if win4:
    opt.save_team(out / "neo_inh4plus_team.json", team_with(meta[win4]["skills"], final_stats))
log("FINAL Neo:", final_stats, "ESP", G.build_esp(meta[win]["skills"]), f"{meta[win]['inherited']} inherited", meta[win]["skills"])
log("done", out)
