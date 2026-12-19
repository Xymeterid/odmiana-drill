#!/usr/bin/env python3
"""Build index.html from src/template.html, data/forms.json, data/sentences.txt and NOTICE."""
import html, json, pathlib, sys

root = pathlib.Path(__file__).resolve().parent.parent
read = lambda p: (root / p).read_text(encoding="utf-8")

# Words that open a past and a future sentence, so the tense makes sense in context.
OPENERS = {
    "d": ["Wczoraj", "Jutro"],      # yesterday / tomorrow
    "k": ["Kiedyś", "Kiedyś"],      # once / some day: lasting states
    "h": ["Kiedyś", "Od jutra"],    # used to / from tomorrow: habits
    "e": ["W końcu", "W końcu"],    # finally: results
    "z": ["Znowu", "Znowu"],        # again: mishaps
    "a": ["Zawsze", "Zawsze"],      # always
}


def add_sentences(verbs):
    rows = {}
    for line in read("data/sentences.txt").splitlines():
        if not line or line.startswith("#"):
            continue
        verb, codes, *items = [x.strip() for x in line.split("|")]
        items = [[y.strip() for y in x.split(" = ")] for x in items]
        if verb in rows or len(items) not in (2, 3) or any(len(i) != 2 for i in items):
            sys.exit(f"sentences.txt: bad or repeated line for {verb}")
        if len(items) == 3 and "___" not in items[2][0]:
            sys.exit(f"sentences.txt: no ___ in the imperative for {verb}")
        rows[verb] = codes.split("/"), items
    used = set()
    for v in verbs:
        key = v["v"] if v["v"] in rows else v.get("p")
        if key not in rows:
            sys.exit(f"sentences.txt: nothing for {v['v']}")
        used.add(key)
        codes, items = rows[key]
        if key != v["v"] and len(codes) != 2:
            sys.exit(f"sentences.txt: {key} needs an opener for {v['v']}")
        v["open"] = OPENERS[codes[0] if key == v["v"] else codes[1]]
        v["ctx"] = items[:2]
        if len(items) == 3:
            v["order"] = items[2]
    if set(rows) - used:
        sys.exit(f"sentences.txt: unknown verbs {set(rows) - used}")


forms = json.loads(read("data/forms.json"))
add_sentences(forms["verbs"])
data = json.dumps(forms, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
page = read("src/template.html").replace("__NOTICE__", html.escape(read("NOTICE").strip())).replace("__DATA__", data)
(root / "index.html").write_text(page, encoding="utf-8")
print(f"index.html: {len(page.encode()) // 1024} KB")
