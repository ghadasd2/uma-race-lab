"""Build docs/reports/stat_logic.pdf: the logic behind the ideal LoH stat lines, from saved results only (no new
simulations): the v3 stats study (data/loh/archive/20261119-013020-loh-v3-stats-study/exchange_rates.csv), the v4
rerun (data/loh/results/v4/A5/exchange_rates.csv), the v4 equal-cost stat swaps (X5 / X10 stage 2) and the engine
formulas (vendor/GlobalSim docs and source). Renders HTML + inline SVG and prints it with Node Playwright's Chromium.
Usage: make_stat_logic_pdf.py OUT.pdf"""
import html, math, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "docs/reports/stat_logic.pdf")
V3 = ROOT / "data/loh/archive/20261119-013020-loh-v3-stats-study/exchange_rates.csv"
V4 = ROOT / "data/loh/results/v4/A5/exchange_rates.csv"
SWAPS = [ROOT / "data/loh/results/v4/X5/stage2.csv", ROOT / "data/loh/results/v4/X10/part2/stage2.csv"]
STATS = [("spd", "Speed"), ("pow", "Power"), ("wit", "Wit"), ("guts", "Guts"), ("sta", "Stamina")]
UMAS = [("Kitasan Black", "Kitasan"), ("Ines Fujin", "Ines"), ("Neo Universe", "Neo")]


def rates(path):
    x = pd.read_csv(path)
    x["dir"] = x.delta.map(lambda d: "cut" if d < 0 else "add")
    return x.groupby(["stat", "dir", "uma"]).pp_per_100_cost.mean()


r3, r4 = rates(V3), rates(V4)
avg = lambda r, s, d: r[(s, d)].mean()

# ----------------------------------------------------------------------------- chart: pp per 100 cost, cut vs add
BLUE, ORANGE, INK, MUTED, GRID = "#2f6fb3", "#d9822b", "#1f2328", "#5b6470", "#e3e6ea"


def bars_svg(r, title, xmax=1.8, xmin=-0.2):
    W, H = 330, 266; left, right, top, row = 64, 14, 34, 40
    span = xmax - xmin; x = lambda v: left + (v - xmin) / span * (W - left - right)
    out = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg" font-family="Inter, DejaVu Sans, sans-serif">',
           f'<text x="{left}" y="16" font-size="12" font-weight="600" fill="{INK}">{html.escape(title)}</text>']
    for t in (0, 0.5, 1.0, 1.5):
        if xmin <= t <= xmax:
            out.append(f'<line x1="{x(t):.1f}" y1="{top - 6}" x2="{x(t):.1f}" y2="{top + row * 5 - 4}" stroke="{GRID if t else "#9aa3ad"}" stroke-width="1"/>')
            out.append(f'<text x="{x(t):.1f}" y="{top + row * 5 + 10}" font-size="9" fill="{MUTED}" text-anchor="middle">{t:g}</text>')
    out.append(f'<text x="{(left + W - right) / 2:.1f}" y="{H - 4}" font-size="9" fill="{MUTED}" text-anchor="middle">pp team top-3 per 100 cost points</text>')
    for i, (s, name) in enumerate(STATS):
        y0 = top + i * row
        out.append(f'<text x="{left - 8}" y="{y0 + 17}" font-size="10.5" fill="{INK}" text-anchor="end">{name}</text>')
        for j, (d, col) in enumerate((("cut", BLUE), ("add", ORANGE))):
            v = avg(r, s, d); yy = y0 + j * 15
            xa, xb = sorted((x(0), x(v)))
            out.append(f'<rect x="{xa:.1f}" y="{yy}" width="{max(xb - xa, 0.8):.1f}" height="12" fill="{col}" rx="1.5"/>')
            out.append(f'<text x="{max(x(v), x(0)) + 4:.1f}" y="{yy + 9.5}" font-size="9" fill="{INK}">{v:+.2f}</text>')
    out.append("</svg>")
    return "".join(out)


legend = (f'<div class="legend"><span><i style="background:{BLUE}"></i>last 100 points: cost of cutting them</span>'
          f'<span><i style="background:{ORANGE}"></i>next 100 points: gain from adding them</span></div>')

# ----------------------------------------------------------------------------- per-uma tables
def uma_table(r):
    rows = ["<tr><th>Stat</th>" + "".join(f"<th>{n} cut</th><th>{n} add</th>" for _, n in UMAS) + "</tr>"]
    for s, name in STATS:
        cells = "".join(f"<td>{r[(s, 'cut', u)]:+.2f}</td><td>{r[(s, 'add', u)]:+.2f}</td>" for u, _ in UMAS)
        rows.append(f"<tr><td>{name}</td>{cells}</tr>")
    return "<table class='num'>" + "".join(rows) + "</table>"

# ----------------------------------------------------------------------------- v4 equal-cost swaps on Neo
swap_rows = []
labels = {"guts-50->spd": "50 guts into speed", "guts-100->spd": "100 guts into speed", "spd-50->wit": "50 speed into wit",
          "guts-50->wit": "50 guts into wit", "guts-100->wit": "100 guts into wit", "spd-50->guts": "50 speed into guts",
          "guts-50->sta": "50 guts into stamina", "spd-50->sta": "50 speed into stamina"}
S = [pd.read_csv(p) for p in SWAPS]
for key, lab in labels.items():
    cells = []
    for s in S:
        r = s[s.variant.str.contains(key, regex=False)].iloc[0]
        cells.append(f"{r.d_top3:+.2f} [{r.d_top3_lo:+.2f}, {r.d_top3_hi:+.2f}]")
    st = s[s.variant.str.contains(key, regex=False)].iloc[0].variant.split(" ", 2)[2]
    swap_rows.append(f"<tr><td>{lab}</td><td>{st.replace(',', ' /').strip('[]')}</td><td>{cells[0]}</td><td>{cells[1]}</td></tr>")

# ----------------------------------------------------------------------------- mechanics numbers
eff = lambda s: s if s <= 1200 else 1200 + (s - 1200) / 2
spurt = lambda S_: 2.05 * 0.002 * math.sqrt(500 * S_)
sp_above = spurt(eff(1530)) - spurt(eff(1430)); sp_below = spurt(1200) - spurt(1100)
act = lambda W: 100 * max(0.2, 1 - 90 / W)
acc = lambda P: 0.0006 * math.sqrt(500 * P)
cpr = lambda P, c: math.sqrt(max(0, P - 1200) * 130) * 0.001 * c
gs = lambda G: 0.0001 * (450 * G) ** 0.597
gd = lambda G: 0.0001 * (200 * G) ** 0.708

v3a = {s: avg(r3, s, "add") for s, _ in STATS}; v3c = {s: avg(r3, s, "cut") for s, _ in STATS}
v4a = {s: avg(r4, s, "add") for s, _ in STATS}; v4c = {s: avg(r4, s, "cut") for s, _ in STATS}

CSS = """
@page { size: Letter; margin: 0.62in 0.7in 0.65in 0.7in; }
body { font-family: Inter, 'DejaVu Sans', sans-serif; color: #1f2328; font-size: 10pt; line-height: 1.42; }
h1 { font-size: 20pt; margin: 0 0 2pt 0; letter-spacing: -0.2pt; }
.sub { color: #5b6470; font-size: 9pt; margin-bottom: 10pt; }
h2 { font-size: 13pt; margin: 16pt 0 5pt 0; padding-top: 4pt; border-top: 1px solid #e3e6ea; }
h3 { font-size: 10.5pt; margin: 10pt 0 3pt 0; }
p { margin: 4pt 0 6pt 0; }
.lead { font-size: 11pt; background: #f3f6fa; border-left: 3px solid #2f6fb3; padding: 7pt 10pt; margin: 8pt 0 10pt 0; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0 8pt 0; font-size: 9pt; page-break-inside: avoid; }
th, td { border-bottom: 1px solid #e3e6ea; padding: 3.5pt 6pt; text-align: left; vertical-align: top; }
th { background: #f6f7f9; font-weight: 600; }
table.num td:not(:first-child), table.num th:not(:first-child) { text-align: right; font-variant-numeric: tabular-nums; }
.figs { display: flex; gap: 8pt; justify-content: space-between; page-break-inside: avoid; }
.legend { font-size: 8.5pt; color: #5b6470; display: flex; gap: 14pt; margin: 2pt 0 6pt 64px; }
.legend i { display: inline-block; width: 10px; height: 10px; margin-right: 4px; vertical-align: -1px; border-radius: 2px; }
.note { color: #5b6470; font-size: 8.5pt; }
ul, ol { margin: 3pt 0 6pt 0; padding-left: 16pt; } li { margin: 2pt 0; }
.formula { font-family: 'DejaVu Sans Mono', monospace; font-size: 8.6pt; color: #333; }
.keep { page-break-inside: avoid; }
"""

doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>Ideal LoH stat lines</title><style>{CSS}</style></head><body>
<h1>Ideal LoH stat lines: the logic</h1>
<div class="sub">Tokyo 2400 m (LoH), GlobalSim. Built from saved results only: the v3 stats study (6,000 paired races per change), the v4 rerun (4,000 per change) and v4 equal-cost swap tests (9,000 per change). No new simulations.</div>
<div class="lead"><b>The rule:</b> fill power, wit and guts to 1200; set stamina to what the HP floor and your skills need; put everything left into speed. The one exception is Neo, who takes power to 1250 before speed.</div>

<h2>1. Points above 1200 are worth a quarter as much</h2>
<p>Two things happen at 1200. Training a point above 1200 costs 2 instead of 1, and the race engine counts raw stats above 1200 at half value: 1300 raw races as 1250. Together that is 4 times less race stat per point spent.</p>
<table class="num keep"><tr><th>Step</th><th>Training cost</th><th>Race stat gained</th><th>Race stat per 100 cost</th></tr>
<tr><td>1100 → 1200</td><td>100</td><td>+100</td><td>100</td></tr>
<tr><td>1200 → 1300</td><td>200</td><td>+50</td><td>25</td></tr></table>
<p>So a point that brings a stat up to 1200 is the cheapest race stat you can buy. A stat sitting below 1200 should only stay there if it does nothing useful (stamina past the HP need is the main case).</p>
<p><b>Budget example (6,400):</b> power, wit and guts at 1200 cost 3,600; stamina at 1000 costs 1,000. That leaves 1,800 for speed: 1,200 to reach 1200, then 600 buys 300 more, so speed 1500. Neo moves 50 of those speed points into power (100 cost), which gives her line 1450 / 1000 / 1250 / 1200 / 1200.</p>

<h2>2. What the tests measured</h2>
<p>Each change moved one stat by ±50 or ±100 on one uma, others fixed, and recorded team top-3. Below, the cost of cutting the last 100 cost points of each stat (blue) next to the gain from adding the next 100 (orange), averaged over the three umas. In v3 the base was 1430 / 1100 / 1200 / 1200 / 1200, so power, wit and guts cuts go below 1200 and adds go above it.</p>
<div class="figs">{bars_svg(r3, "v3: stronger mock field")}{bars_svg(r4, "v4: weaker mock field (CN 96 %)")}</div>
{legend}
<ul>
<li><b>v3, the cliff at 1200:</b> cutting power, wit or guts below 1200 cost {v3c['pow']:.2f}, {v3c['wit']:.2f} and {v3c['guts']:.2f} pp per 100 cost. Adding above 1200 returned {v3a['pow']:+.2f}, {v3a['wit']:+.2f} and {v3a['guts']:+.2f}: wit and guts above 1200 were worth nothing measurable.</li>
<li><b>v3, speed is a straight line:</b> {v3c['spd']:.2f} per 100 cost to cut and {v3a['spd']:.2f} to add, at every level tested (all above 1200). On the fronts it was the best place for points above 1200 (speed {r3[('spd', 'add', 'Kitasan Black')]:.2f} / {r3[('spd', 'add', 'Ines Fujin')]:.2f} vs power {r3[('pow', 'add', 'Kitasan Black')]:.2f} / {r3[('pow', 'add', 'Ines Fujin')]:.2f}, Kitasan / Ines); on Neo, power beat it ({r3[('pow', 'add', 'Neo Universe')]:.2f} vs {r3[('spd', 'add', 'Neo Universe')]:.2f}).</li>
<li><b>Stamina</b> past the HP need returned almost nothing in both studies ({v3a['sta']:+.2f} in v3, {v4a['sta']:+.2f} in v4).</li>
<li><b>v4 shrank everything</b> because the team sits near 96 % against weaker mocks: speed {v4a['spd']:.2f}, power {v4a['pow']:.2f}, wit {v4a['wit']:.2f} per 100 cost added. Section 4 covers what that changes.</li>
</ul>

<h2>3. Why speed is the best place for points above 1200</h2>
<p>Each stat feeds different parts of the race engine. Speed is the only one whose extra points keep paying in every tick of the part of the race that decides placings.</p>
<table class="keep"><tr><th style="width:12%">Stat</th><th style="width:36%">What the engine uses it for</th><th style="width:34%">What 100 raw points above 1200 buy</th><th style="width:18%">v3 value above 1200</th></tr>
<tr><td><b>Speed</b></td><td>Late-race target speed and top spurt speed: <span class="formula">0.002·√(500·S)</span>, counted in both</td><td>+{sp_above:.3f} m/s top speed for the whole final ~800 m (+{sp_below:.3f} m/s for 100 below 1200); no ceiling</td><td>{v3a['spd']:+.2f} pp per 100 cost</td></tr>
<tr><td><b>Power</b></td><td>Acceleration <span class="formula">0.0006·√(500·P)</span>, used only while below target speed; above 1200 also a late "conserve power" release</td><td>Acceleration {acc(1200):.3f} → {acc(1250):.3f} m/s² (+2 %); release {cpr(1250, 0.875):.3f} for a late surger vs {cpr(1250, 0.75):.3f} for a front</td><td>{v3a['pow']:+.2f} (Neo {r3[('pow', 'add', 'Neo Universe')]:+.2f}, fronts {r3[('pow', 'add', 'Kitasan Black')]:+.2f} / {r3[('pow', 'add', 'Ines Fujin')]:+.2f})</td></tr>
<tr><td><b>Wit</b></td><td>Skill activation <span class="formula">1 − 90/W</span>, rushing and position-keep lotteries</td><td>Activation {act(1200):.1f} % → {act(1250):.1f} %; the lotteries move by tenths of a percent</td><td>{v3a['wit']:+.2f}</td></tr>
<tr><td><b>Guts</b></td><td>A small spurt-speed term <span class="formula">0.0001·(450·G)^0.597</span> and the duel boost</td><td>+{gs(1250) - gs(1200):.3f} m/s spurt, +{gd(1250) - gd(1200):.3f} m/s while dueling</td><td>{v3a['guts']:+.2f}</td></tr>
<tr><td><b>Stamina</b></td><td>HP only: <span class="formula">distance + 0.8·T·style</span></td><td>Nothing, unless HP runs out before the finish</td><td>{v3a['sta']:+.2f}</td></tr></table>
<ul>
<li><b>Speed never saturates.</b> Every extra point raises the speed she can hold in the last 800 m, where placings are decided, so its value is a straight line.</li>
<li><b>Power saturates.</b> Acceleration only matters until she reaches her target speed; after that extra power does nothing. The exception is the late release that power above 1200 switches on. It is weighted 0.875 for late surgers against 0.75 for fronts and grows with the square root, so the first 50 points buy the most. That is why Neo takes power to 1250 and the fronts do not.</li>
<li><b>Wit and guts are nearly flat by 1200.</b> Their formulas are curves that have mostly levelled off there, which is why their v3 value drops from about 1.4 and 0.9 pp per 100 below 1200 to zero above it.</li>
<li><b>Green skills dodge the halving.</b> A ◎ green's +60 is added after the 1200 halving, so it equals 120 raw points above 1200 (240 training cost). That is why matching ◎ greens are strong buys.</li>
</ul>

<h2>4. What changed in the weaker v4 field</h2>
<p>Against the v4 mocks the team already places top-3 about 96 % of the time, so every stat change moves less. Per 100 cost added above 1200, power ({v4a['pow']:.2f}) and wit ({v4a['wit']:.2f}) measured slightly ahead of speed ({v4a['spd']:.2f}), with overlapping confidence ranges. Moving the same cost directly between stats on Neo settled it: no move beat her line.</p>
<table class="num keep"><tr><th>Equal-cost move on Neo</th><th>Stat line</th><th>Test 1 (pp team top-3)</th><th>Test 2</th></tr>{''.join(swap_rows)}</table>
<ul>
<li><b>Speed stays the default sink.</b> At v4 margins it barely matters whether the last 100 points go into speed, power or wit above 1200, and no move out of speed measured as a gain.</li>
<li><b>The 1200 floor still matters for wit and power.</b> Cutting wit below 1200 cost {abs(r4[('wit', 'cut', 'Neo Universe')]):.2f} (Neo) and {abs(r4[('wit', 'cut', 'Ines Fujin')]):.2f} (Ines) pp per 100 cost points; cutting Neo's power cost {abs(r4[('pow', 'cut', 'Neo Universe')]):.2f}. Guts below 1200 no longer measured as a loss, so it is the stat to shave first if points run short.</li>
<li><b>Stamina is set by the HP floor,</b> not by value: speed into stamina lost placings in both tests, but each uma must run out of HP in at most 3 of 175 races. That is why Kitasan and Ines run 1200 stamina and Neo 1000.</li>
</ul>

<h2>5. The resulting stat lines</h2>
<table class="keep"><tr><th>Uma</th><th>Speed / Stamina / Power / Guts / Wit</th><th>Cost</th><th>Why</th></tr>
<tr><td>Kitasan Black</td><td>1380 / 1200 / 1230 / 1175 / 1200</td><td>6,395</td><td>Stamina 1200 for the HP floor; the rest to speed, power a little above 1200</td></tr>
<tr><td>Ines Fujin</td><td>1355 / 1200 / 1245 / 1200 / 1200</td><td>6,400</td><td>Stamina 1200 for the HP floor (1150 sat on it); power 1245</td></tr>
<tr><td>Neo Universe</td><td>1450 / 1000 / 1250 / 1200 / 1200</td><td>6,400</td><td>Power 1250 for the late release; stamina 1000 is enough HP; the rest to speed</td></tr></table>
<p class="note">Costs: speed 1450 = 1200 + 250 × 2 = 1,700; power 1250 = 1,300; stamina, guts and wit at or below 1200 cost their value. Neo's optional safety line 1450 / 1050 / 1250 / 1150 / 1200 moves 50 guts into stamina for extra HP margin at no measurable cost.</p>

<h2 style="page-break-before: always">Per-uma numbers</h2>
<h3>v3 stats study: pp team top-3 per 100 cost (base 1430 / 1100 / 1200 / 1200 / 1200)</h3>{uma_table(r3)}
<h3>v4 rerun: pp team top-3 per 100 cost (each uma's v4 base line)</h3>{uma_table(r4)}
<p class="note">Sources: data/loh/archive/20261119-013020-loh-v3-stats-study/exchange_rates.csv; data/loh/results/v4/A5/exchange_rates.csv; data/loh/results/v4/X5/stage2.csv and X10/part2/stage2.csv (equal-cost moves); docs/reports/v3_research_report.md; engine formulas from GlobalSim's RACE-MECHANICS.md, MATHEMATICS.md and race_solver_builder.rs (stat halving above 1200, conserve-power release). "Cut" averages the −50 and −100 steps, "add" the +50 and +100 steps; one point = one in-game training cost point.</p>
</body></html>"""

tmp = OUT.with_suffix(".html"); tmp.parent.mkdir(parents=True, exist_ok=True); tmp.write_text(doc)
import json, subprocess
footer = '<div style="font-size:7.5pt;color:#8a929c;width:100%;text-align:right;padding-right:0.7in">Page <span class="pageNumber"></span> of <span class="totalPages"></span></div>'
js = """const {chromium} = require('playwright');
(async () => { const b = await chromium.launch(); const pg = await b.newPage();
  await pg.goto(%s); await pg.waitForTimeout(300);
  await pg.pdf({path: %s, format: 'Letter', printBackground: true, preferCSSPageSize: true, displayHeaderFooter: true,
    headerTemplate: '<span></span>', footerTemplate: %s});
  await b.close(); })();""" % (json.dumps(tmp.resolve().as_uri()), json.dumps(str(OUT)), json.dumps(footer))
subprocess.run(["node", "-e", js], check=True)
tmp.unlink()
print("wrote", OUT)
