# odmiana-drill

A Polish verb conjugation drill: <https://xymeterid.github.io/odmiana-drill/>

On a phone, add it to the home screen; after the first visit it also opens offline. The whole drill is one HTML file, so a downloaded `index.html` works by itself too. It shows a verb and a form, you type the answer, and it checks it.

- 181 common verbs: present, past, future, conditional, imperative and aspect partners. Choose which under "What to practise"; conditional and imperative start off.
- `robie` is accepted for `robię`, with a reminder, unless you turn on "Require Polish letters". A wrong accent (`źyję` for `żyję`) is always a miss.
- Verbs you miss come up more often, and a missed form returns a few questions later. Stats stay in your browser.
- Every question comes with an everyday sentence: a gap while you answer, filled in afterwards. Grammar terms are in English and Polish.
- "Report wrong form" saves the form to a list you can copy, stops asking it, and drops that answer from your stats.

## Data

Forms come from [SGJP](https://sgjp.pl), as distributed with [Morfeusz 2](https://morfeusz.sgjp.pl/doc/license/) under the 2-clause BSD licence. The notice is in `NOTICE` and inside the page; keep it with any copy you share. The verb list, glosses and aspect pairs in `data/verbs.tsv` were written by hand, and so were the sentence contexts in `data/sentences.txt`.

odmiana.net is not used: its [terms](https://odmiana.net/regulamin) forbid automated access and copying without the administrator's consent.

## Changing things

After editing `src/template.html` or `data/sentences.txt`:

    python3 scripts/build.py

After editing `data/verbs.tsv`, add a line for any new verb to `data/sentences.txt`, download `sgjp-YYYYMMDD.tab.gz` from <https://download.sgjp.pl/morfeusz/>, then:

    python3 scripts/extract_sgjp.py path/to/sgjp-YYYYMMDD.tab.gz
    python3 scripts/check_wiktionary.py /tmp/wiktionary-cache
    python3 scripts/build.py

The check compares every form with English Wiktionary and prints the differences. The twelve it prints now are extra variants that SGJP lists and Wiktionary leaves out: imperatives of `jeździć` and `zrozumieć`, and `popatrzyli` with its relatives.
