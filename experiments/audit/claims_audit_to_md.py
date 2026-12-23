"""Turn claims-audit workflow outputs (JSON) into a markdown record: per-section counts and every flag with its verdict.

    python claims_audit_to_md.py OUT.md "Title" WAVE1_OUTPUT.json ...            # waves 1-3 (issues schema)
    python claims_audit_to_md.py --wave4 OUT.md "Title" OUTPUT.json STATUS.json   # wave 4 (flags/verdicts schema)
    python claims_audit_to_md.py --wave5 OUT.md "Title" OUTPUT.json STATUS.json   # wave 5 (verdicts inside each audit)

STATUS.json maps section key -> flag id -> what was done, for flags not fixed with the verifier's text as given.
"""
import json, re, sys

def load(path):
    raw = open(path).read()
    obj = json.loads(raw[raw.find('{'):]) if raw.lstrip().startswith('{') or '"result"' in raw[:200] else json.loads(raw)
    return obj['result'] if isinstance(obj, dict) and 'result' in obj else obj

def main(out, title, *paths):
    secs = [s for p in paths for s in load(p)]
    tot = [0, 0, 0]
    L = [f"# {title}", "",
         "One auditor per section checked every claim against committed files and returned the claims it could not verify",
         "(MISMATCH, UNSOURCED or OVERSTATED). An independent verifier then tried to refute each flag. Upheld flags were",
         "fixed in REPORT.md; rejected flags were left as written.", "",
         "| Section | Claims checked | Flagged | Upheld |", "|---|---|---|---|"]
    for s in secs:
        up = sum(1 for i in s['issues'] if (i.get('verify') or {}).get('upheld'))
        L.append(f"| {s['section']} | {s['n_checked']} | {len(s['issues'])} | {up} |")
        tot[0] += s['n_checked']; tot[1] += len(s['issues']); tot[2] += up
    L.append(f"| **Total** | **{tot[0]}** | **{tot[1]}** | **{tot[2]}** |")
    for s in secs:
        L += ["", f"## {s['section']}"]
        for i in s['issues']:
            v = i.get('verify') or {}
            L += ["", f"- **{'UPHELD' if v.get('upheld') else 'Rejected'}** ({i['verdict']}, {i['severity']}): \"{i['quote'].strip()}\"",
                  f"  - Source: {i['source']}",
                  f"  - Auditor: {i['source_says'].strip()}",
                  f"  - Verifier: {v.get('evidence', '').strip()[:1500]}"]
            if v.get('upheld') and v.get('corrected_text'):
                L.append(f"  - Fix: {v['corrected_text'].strip()}")
    open(out, 'w').write("\n".join(L) + "\n")
    print(tot)

SECTIONS4 = {
    "front": "REPORT.md: title block, Summary, TL;DR, section 1, section 7 and section 8",
    "s35": "REPORT.md section 3.5 (Exp 9-9d)",
    "back": "REPORT.md sections 9-11, the page header (page/build_page.py) and the figure labels",
    "results": "experiments/frontier/RESULTS.md and the PREREG.md Deviations note",
    "readme": "README.md",
}

SECTIONS5 = {
    "readme-findings": "README.md from the top through 'What is new here', with the text drawn in the figures",
    "readme-rest": "README.md from 'What to change' to the end; CITATION.cff; the research, ideas, raw-outputs and red-team READMEs",
    "report-diffs": "Lines changed since wave 4 in REPORT.md, frontier RESULTS.md and the toolkit README; the red-team results; the social card",
}

def main4(out, title, path, status_path):
    obj = json.load(open(path))
    secs = obj["result"] if isinstance(obj, dict) else obj
    render4(out, title, secs, json.load(open(status_path)), SECTIONS4)

def main5(out, title, path, status_path):
    raw = open(path).read()
    obj = json.loads(raw[raw.find('{'):])
    res = obj.get("result", obj)
    secs = [{"key": a["key"], "audit": {"claims_checked": a["claims_checked"], "flags": a["flags"]},
             "verify": {"verdicts": a.get("verdicts") or []}} for a in res["audits"]]
    render4(out, title, secs, json.load(open(status_path)), SECTIONS5)

def render4(out, title, secs, status, SECTIONS4):
    order = [k for k in SECTIONS4 if any(s["key"] == k for s in secs)]
    secs = sorted(secs, key=lambda s: order.index(s["key"]))
    tot = [0, 0, 0]
    L = [f"# {title}", "",
         "One auditor per section extracted every checkable claim and checked it against the committed results, code and",
         "data, flagging claims that were wrong, unsupported, stronger than the evidence, inconsistent with another place in",
         "the repository, or missing a caveat that changes how they read. An independent verifier then tried to refute each",
         "flag. Upheld flags were fixed; rejected flags were left as written. \"Status\" says how an upheld flag was fixed",
         "when the fix differs from the verifier's text.", "",
         "| Section | Claims checked | Flagged | Upheld |", "|---|---|---|---|"]
    for s in secs:
        vs = {v["id"]: v for v in (s.get("verify") or {}).get("verdicts", [])}
        up = sum(1 for v in vs.values() if v["upheld"])
        n = s["audit"]["claims_checked"]
        L.append(f"| {SECTIONS4[s['key']]} | {n} | {len(s['audit']['flags'])} | {up} |")
        tot[0] += n; tot[1] += len(s["audit"]["flags"]); tot[2] += up
    L.append(f"| **Total** | **{tot[0]:,}** | **{tot[1]}** | **{tot[2]}** |")
    for s in secs:
        vs = {v["id"]: v for v in (s.get("verify") or {}).get("verdicts", [])}
        st = status.get(s["key"], {})
        L += ["", f"## {SECTIONS4[s['key']]}"]
        for f in s["audit"]["flags"]:
            v = vs.get(f["id"], {})
            up = v.get("upheld")
            L += ["", f"- **{'UPHELD' if up else 'Rejected'}** {f['id']} ({f['location'].strip()}): \"{f['claim'].strip()}\"",
                  f"  - Auditor: {f['problem'].strip()}",
                  f"  - Evidence: {f['evidence'].strip()[:1500]}",
                  f"  - Verifier: {v.get('reason', '').strip()[:1500]}"]
            if up:
                L.append(f"  - Fix: {(v.get('fix') or f.get('fix') or '').strip()[:1500]}")
                if f["id"] in st:
                    L.append(f"  - Status: {st[f['id']]}")
    # judges are named by family only in this repository
    text = re.sub(r" \(claude-(?:haiku|sonnet|opus)-\d+(?:-\d+)*\)", "", "\n".join(L) + "\n")
    # the auditors' scratch folders were ephemeral; name them generically
    text = re.sub(r"/tmp/claude-0/s/\d+/scratchpad", "<scratchpad>", text)
    text = text.replace("/tmp/claude-0/...", "<scratchpad>/...")
    text = text.replace("git -C /home/user/judgement ", "git ").replace("/home/user/judgement/", "")  # repo-relative paths
    # quoted markdown links are relative to the quoted file, not to this record: show them as text
    text = re.sub(r"\]\((?!https?:)", "]\\(", text)
    open(out, "w").write(text)
    print(tot)

if __name__ == '__main__':
    if sys.argv[1] == "--wave4":
        main4(*sys.argv[2:])
    elif sys.argv[1] == "--wave5":
        main5(*sys.argv[2:])
    else:
        main(*sys.argv[1:])
