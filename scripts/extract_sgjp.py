#!/usr/bin/env python3
"""Extract the forms of the verbs in data/verbs.tsv from SGJP into data/forms.json.

Usage: scripts/extract_sgjp.py sgjp-YYYYMMDD.tab.gz
Get the table from https://download.sgjp.pl/morfeusz/ (about 40 MB, BSD-2-Clause).
Stops with an error if any slot is missing or a lemma is ambiguous.
"""
import collections, gzip, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
# Homonyms that the aspect alone does not separate: pick the everyday verb.
LEMMA = {"dostawać": "dostawać:Vi~ję", "dostać": "dostać:Vp~anę", "wysłać": "wysłać:Vp~ślę"}
# Where SGJP lists equal variants, the one to show first. The others are still accepted.
PREFER = re.compile(r"(po)?patrzy|otworzy|jeźdź|zrozum(my|cie)?$|śmiali|zaśmiali|rosnąć|urosnąć|biec|pobiec")
# The usual past of patrzeć is patrzył, which SGJP files under the twin verb patrzyć.
PAST_ALSO_FROM = {"patrzeć": "patrzyć", "popatrzeć": "popatrzyć"}
# SGJP lists imperatives that are not really used; do not drill them.
NO_IMPERATIVE = {"móc", "musieć", "woleć", "widzieć", "słyszeć", "lubić", "kosztować"}
# With these the compound future takes only the -ł form (będę mógł, not *będę móc).
FUTURE_L_ONLY = {"móc", "musieć", "chcieć", "woleć"}

PERSON = {"pri": "1", "sec": "2", "ter": "3"}
FIN = ["s1", "s2", "s3", "p1", "p2", "p3"]
PAST = ["s1m", "s1f", "s2m", "s2f", "s3m", "s3f", "s3n", "p1m", "p1o", "p2m", "p2o", "p3m", "p3o"]
IMPT = ["s2", "p1", "p2"]


def slot(tag):
    """SGJP tag -> (group, slot), or None when the form is not drilled."""
    p = tag.split(":")
    if p[0] == "inf":
        return "inf", "inf"
    if p[0] in ("fin", "impt", "bedzie"):
        return p[0], ("s" if p[1] == "sg" else "p") + PERSON[p[2]]
    if p[0] in ("praet", "cond") and len(p) > 3 and p[3] in PERSON:
        if p[1] == "sg":
            g = {"m1.m2.m3": "m", "f": "f", "n": "n"}[p[2]]
        else:
            g = {"m1": "m", "m2.m3.f.n": "o"}[p[2]]
        return p[0], ("s" if p[1] == "sg" else "p") + PERSON[p[3]] + g
    return None


def main(path):
    verbs = []
    for line in (ROOT / "data/verbs.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            verbs.append(line.split("\t"))
    want = {}
    for imperf, perf, _ in verbs:
        for v, a in ((imperf, "imperf"), (perf, "perf")):
            if v != "-":
                assert v not in want, f"{v} is listed twice"
                want[v] = a
    bases = {v.split()[0] for v in want} | set(PAST_ALSO_FROM.values())

    found = collections.defaultdict(lambda: collections.defaultdict(list))
    version = None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#!DICT-ID"):
                version = line.split()[1]
            c = line.rstrip("\n").split("\t")
            if len(c) < 3 or c[1].split(":")[0] not in bases:
                continue
            # Skip forms labelled archaic, rare or non-standard. SGJP calls popatrzyć
            # rare, but its past, popatrzył, is the everyday one.
            if len(c) > 4 and c[4] and c[1] not in PAST_ALSO_FROM.values():
                continue
            s = slot(c[2])
            if s:
                aspect = "perf" if "perf" in c[2].split(":") else "imperf"
                forms = found[c[1], aspect][s]
                if c[0] not in forms:
                    forms.append(c[0])

    def entry(v):
        base, aspect = v.split()[0], want[v]
        keys = [k for k in found if k[0].split(":")[0] == base and k[1] == aspect]
        if base in LEMMA:
            keys = [k for k in keys if k[0] == LEMMA[base]]
        if len(keys) != 1:
            sys.exit(f"{v}: need one SGJP lemma, got {keys}")
        data = found[keys[0]]
        if base in PAST_ALSO_FROM:
            twin = found[PAST_ALSO_FROM[base], aspect]
            if not twin:
                sys.exit(f"{v}: SGJP has no {PAST_ALSO_FROM[base]}")
            for (group, s), forms in twin.items():
                if group in ("praet", "cond"):
                    data[group, s] = list(dict.fromkeys(data[group, s] + forms))

        def row(group, slots):
            out = []
            for s in slots:
                forms = data.get((group, s))
                if not forms:
                    sys.exit(f"{v}: SGJP has no {group} {s}")
                out.append("|".join(sorted(forms, key=lambda x: (not PREFER.match(x), x))))
            return out

        e = {"v": v, "a": aspect, "inf": row("inf", ["inf"])[0],
             "fin": row("fin", FIN), "past": row("praet", PAST), "cond": row("cond", PAST)}
        if base not in NO_IMPERATIVE:
            e["impt"] = row("impt", IMPT)
        if base in FUTURE_L_ONLY:
            e["lOnly"] = True
        if base == "być":
            e["bedzie"] = row("bedzie", FIN)
        return e

    out = []
    for imperf, perf, gloss in verbs:
        # "to see / to catch sight of": separate glosses for the two partners.
        # Only a slash with spaces on both sides splits.
        g = gloss.split(" / ")
        for v, partner, meaning in ((imperf, perf, g[0]), (perf, imperf, g[-1])):
            if v != "-":
                e = entry(v)
                e["g"] = meaning
                if partner != "-":
                    e["p"] = partner
                out.append(e)
    body = ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in out)
    (ROOT / "data/forms.json").write_text(
        '{"source":%s,"verbs":[\n%s\n]}\n' % (json.dumps(version), body), encoding="utf-8")
    print(f"{len(out)} verbs from {version}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
