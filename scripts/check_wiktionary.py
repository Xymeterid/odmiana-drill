#!/usr/bin/env python3
"""Cross-check data/forms.json against English Wiktionary's conjugation tables.

Usage: scripts/check_wiktionary.py CACHE_DIR
Downloads one small file per verb from kaikki.org (a Wiktionary extract) into
CACHE_DIR, then lists every form that Wiktionary does not give in the same slot.
Wiktionary is only compared against; none of its text goes into this repo.
"""
import json, pathlib, sys, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from extract_sgjp import FIN, IMPT, PAST, PAST_ALSO_FROM

NUM = {"s": "singular", "p": "plural"}
GEN = {"m": "masculine", "f": "feminine", "n": "neuter", "o": "nonvirile"}


def tags(group, s, aspect):
    t = {NUM[s[0]]}
    t.add({"fin": "present" if aspect == "imperf" else "future", "past": "past",
           "cond": "conditional", "impt": "imperative"}[group])
    if len(s) == 3:
        t.add("virile" if s[0] == "p" and s[2] == "m" else GEN[s[2]])
    if s[1] == "3":
        t.add("third-person")
    return t


def fetch(cache, base):
    path = cache / f"{base}.jsonl"
    if not path.exists():
        url = "https://kaikki.org/dictionary/Polish/meaning/" + "/".join(
            urllib.parse.quote(x) for x in (base[0], base[:2], base + ".jsonl"))
        path.write_bytes(urllib.request.urlopen(url, timeout=30).read())
        time.sleep(0.2)
    return path.read_text(encoding="utf-8").splitlines()


def main(cache):
    cache = pathlib.Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    checked = agreed = 0
    for e in json.loads((ROOT / "data/forms.json").read_text(encoding="utf-8"))["verbs"]:
        base = e["v"].split()[0]
        lines = fetch(cache, base)
        if base in PAST_ALSO_FROM:
            lines += fetch(cache, PAST_ALSO_FROM[base])
        wikt = []
        for line in lines:
            for f in json.loads(line).get("forms", []):
                if f.get("source") == "conjugation":
                    wikt.append((f["form"].replace(" się", ""), set(f.get("tags", []))))
        if not wikt:
            print(f"{e['v']}: no conjugation table")
            continue
        for group, slots in (("fin", FIN), ("past", PAST), ("cond", PAST), ("impt", IMPT)):
            for s, forms in zip(slots, e.get(group, [])):
                t = tags(group, s, e["a"])
                theirs = {f for f, ft in wikt if t <= ft and ("third-person" in ft) == (s[1] == "3")}
                for form in forms.split("|"):
                    checked += 1
                    if form in theirs:
                        agreed += 1
                    else:
                        print(f"{e['v']} {group} {s}: {form}; Wiktionary: {', '.join(sorted(theirs)) or 'nothing'}")
    print(f"{agreed} of {checked} forms agree")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
