"""Compact index of all generated ideas (for tournament judges that cannot read 20 x 35KB JSON files)."""
import json, glob, os
rows = []
for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "gen_*.json"))):
    lens = os.path.basename(f)[4:-5]
    try:
        ideas = json.load(open(f))
    except Exception as e:
        print("skip", f, e); continue
    for i, d in enumerate(ideas):
        s = d.get("self_scores", {})
        rows.append(f"### [{lens}#{i+1}] {d.get('title','?')}\n"
                    f"- one-liner: {d.get('one_liner','')}\n"
                    f"- headline-if-works: {str(d.get('headline_result_if_it_works',''))[:500]}\n"
                    f"- novelty claim: {str(d.get('novelty',''))[:500]}\n"
                    f"- self-scores (novelty/impact/feasibility): {s.get('novelty')}/{s.get('impact_for_judgment')}/{s.get('feasibility_here')}\n")
open(os.path.join(os.path.dirname(__file__), "..", "INDEX.md"), "w").write(
    f"# Idea index ({len(rows)} ideas)\nFull details: ideas/gen_<lens>.json, item number in brackets.\n\n" + "\n".join(rows))
print(len(rows), "ideas indexed")
