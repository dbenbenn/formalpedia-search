# Is this named theorem already on prove2.me?

You get a JSON file of named mathematical results (from Mathlib's 100/1000-theorems lists, entries Mathlib
itself does not have). Each entry has up to 16 candidate prove2.me statements found by full-text and
embedding search, each with its name, status (Proved / Open / Disproved), title, and the start of its
natural-language description and Lean statement.

For every entry decide one verdict:

- `present`: some candidate states the named result itself, in its standard generality or a mild
  specialisation that people would still call that theorem (Brouwer for the closed unit ball in ℝⁿ counts;
  Brouwer for [0,1] only does not). Give the best candidate's name and its status.
- `partial`: candidates state only a special case, one direction, a weaker form, or a key lemma. Say what
  is missing in a few words.
- `absent`: no candidate states it. Candidates that merely share words (Kruskal's MST algorithm for
  Kruskal's tree theorem, a "butterfly matrix" for the butterfly theorem) count for nothing.
- `unclear`: the snippets are not enough to judge (say why), or the entry is not a mathematical
  statement (a physics law with no mathematical content, an algorithm, a whole theory).

If a snippet is cut off before the point that decides the verdict, run
`./fp --show NAME` to read the whole statement (use it sparingly: at most a
few per entry). You may also run `./fp --fts "QUERY"` if you suspect the search
missed an obvious phrasing (for example a different spelling of the eponym). Do not use the web.

Judge the formal statement, not just the title: an `Open` statement of the full theorem is still
`present` (status `Open`); a statement whose hypotheses make it vacuous or trivially weaker is `partial`.

Write your results as a JSON list to the output path you are given, one object per entry, in input order:

    {"qid": ..., "title": ..., "verdict": "present|partial|absent|unclear",
     "best": "NAME or null", "status": "Proved|Open|... or null", "note": "≤ 25 words"}

Then reply with only the counts per verdict.
