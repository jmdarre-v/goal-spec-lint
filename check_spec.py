#!/usr/bin/env python3
"""Goal spec linter, project-agnostic. Reads spec-rules.json from the spec's folder.
Usage: check_spec.py <spec.md> | --sent <spec.md> | --sent-all <dir>"""
import hashlib, json, os, re, sys
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def rules_for(folder):
    p = os.path.join(folder, "spec-rules.json")
    if not os.path.exists(p): sys.exit(f"FAIL  no spec-rules.json in {folder}")
    return json.load(open(p, encoding="utf-8"))
def registry(folder):
    out, p = {}, os.path.join(folder, "sent-specs.txt")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            parts = line.strip().split("  ")
            if len(parts) == 2: out[parts[1]] = parts[0]
    return out
def record(path):
    folder, name = os.path.dirname(os.path.abspath(path)), os.path.basename(path)
    reg = registry(folder)
    if name in reg and reg[name] != sha(path):
        print(f"FAIL  {name} already recorded as sent with another hash; write a new file"); return 1
    reg[name] = sha(path)
    with open(os.path.join(folder, "sent-specs.txt"), "w", encoding="utf-8") as f:
        for n in sorted(reg): f.write(f"{reg[n]}  {n}\n")
    print(f"sent  {name}  {reg[name]}"); return 0
def section(text, title):
    m = re.search(rf"^{re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""
def check(path):
    folder, name = os.path.dirname(os.path.abspath(path)), os.path.basename(path)
    r = rules_for(folder); text = open(path, encoding="utf-8").read()
    fails, notes = [], []
    reg = registry(folder)
    if name in reg and reg[name] != sha(path): fails.append("already sent with another hash: never edit a sent spec")
    if "\u2014" in text: fails.append("em dash found")
    for t in r.get("required_sections", []):
        if not re.search(rf"^{re.escape(t)}", text, re.M): fails.append(f"missing section: {t}")
    for w in r.get("header_must_contain", []):
        if w not in text[:1500]: fails.append(f"header lacks: {w}")
    allowed = set(r.get("allowed_test_widths", []))
    if allowed:
        tests = section(text, "## Tests")
        extra = set(re.findall(r"\b(1920|1680|1536|1440|1366|1280|1024|834|820|768|414|390|375|360|320)\b", tests)) - allowed
        if extra:
            if any(w.lower() in tests.lower() for w in r.get("width_reason_words", [])): notes.append(f"extra widths {sorted(extra)} with a reason")
            else: fails.append(f"test widths beyond {sorted(allowed)} without a reason: {sorted(extra)}")
    entries = [l for l in section(text, "## Silence map").splitlines() if re.match(r"\s*(-|\d+\.)", l)]
    if "## Silence map" in r.get("required_sections", []) and not entries: fails.append("silence map empty")
    q = [l for l in entries if "OWNER QUESTION" in l]
    if q: fails.append(f"{len(q)} silence-map item(s) still OWNER QUESTION")
    dec = section(text, "## Decisions not from the owner").strip().lower().strip("-. ")
    if dec and dec != "none": notes.append("decisions not from the owner listed: ask the owner before sending")
    for word, why in r.get("warn_words", {}).items():
        if re.search(rf"\b{re.escape(word)}", text, re.I): notes.append(f"mentions '{word}': {why}")
    print(f"project {r.get('project','?')}\nspec  {name}\nsha   {sha(path)}")
    for f in fails: print(f"FAIL  {f}")
    for n in notes: print(f"NOTE  {n}")
    print("RESULT  " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    if not fails and r.get("goal_line"): print("GOAL  " + r["goal_line"].format(path=os.path.join(r.get("specs_folder", folder), name), sha=sha(path)))
    return 0 if not fails else 1
if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(2)
    if a[0] == "--sent-all":
        d = a[1] if len(a) > 1 else "."
        sys.exit(max([record(os.path.join(d, n)) for n in sorted(os.listdir(d)) if n.endswith(".md")] or [0]))
    if a[0] == "--sent": sys.exit(record(a[1]))
    sys.exit(check(a[0]))
