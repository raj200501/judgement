"""Turn claims-audit workflow outputs (JSON) into a markdown record: per-section counts and every flag with its verdict."""
import json, sys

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

if __name__ == '__main__':
    main(*sys.argv[1:])
