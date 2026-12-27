"""Builds the whole thing from house.py. Run: python build.py            (or: python build.py another-house.py)
Prints what is wrong with the plan, then writes out/index.html: the 3D model, drawings and checks in one file you can open or send."""
import sys
from pathlib import Path
from kit import cost, plan, sheets, page

HERE = Path(__file__).parent

def main(spec, out):
    try: h = plan.solve(plan.load(spec)); rows = cost.lines(h)
    except plan.PlanError as e: print("STOP ", e); return 2
    res = plan.checks(h); bad = [r for r in res if not r[1]]
    for g, _, what, detail in bad: print(f"FAIL  {g}: {what}" + (f"  ({detail})" if detail not in ("", "[]", "set()") else ""))
    print(f"{len(res) - len(bad)} of {len(res)} checks passed." + (f" Not looked up: {', '.join(h.unknown)} rules." if h.unknown else ""))
    drawn = sheets.draw(h); out.mkdir(exist_ok=True); (out / "index.html").write_text(page.build(h, res, drawn), encoding="utf-8")
    pics = out / "sheets"; pics.mkdir(exist_ok=True)
    for x in drawn: (pics / f"{x['no']}.svg").write_text(x["svg"], encoding="utf-8")
    (out / "cost.csv").write_text(cost.sheet(h, rows), encoding="utf-8-sig", newline="")
    (out / "checks.txt").write_text("\n".join(f"{'pass' if r[1] else 'FAIL'}  {r[0]}: {r[2]}  {r[3]}" for r in res), encoding="utf-8")
    print(f"Wrote {out / 'index.html'}. Open it in a browser."); return 1 if bad else 0

if __name__ == "__main__":
    spec = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "house.py"
    sys.exit(main(spec, HERE / "out" if spec.resolve().parent == HERE else spec.resolve().parent / "out"))
