"""Merge judge/out_*.jsonl into gaps.md: named classical results missing from both Mathlib and prove2.me."""
import collections, glob, json, os

HERE = os.path.dirname(os.path.realpath(__file__))
src = {str(e['qid']): e for e in json.load(open(os.path.join(HERE, 'gaps.json')))}
V = {}
for f in sorted(glob.glob(os.path.join(HERE, 'judge', 'out_*.jsonl'))):
    for line in open(f):
        line = line.strip()
        if line:
            d = json.loads(line); V[str(d['qid'])] = d
missing = [q for q in src if str(q) not in V]
by = collections.defaultdict(list)
for q, d in V.items():
    by[d['verdict']].append(d)

out = ['# Named classical results vs Mathlib and prove2.me', '',
       f"Source lists: Mathlib `docs/100.yaml` and `docs/1000.yaml` at the p2m Mathlib (0df444a); entries with no "
       f"Mathlib declaration: {len(src)}. Judged: {len(V)}"
       + (f" ({len(missing)} not yet judged)" if missing else '') + '. Candidates from the local Formalpedia index.', '',
       '| verdict | count |', '|---|---|'] + [f'| {k} | {len(v)} |' for k, v in sorted(by.items())] + ['']


def row(d):
    e = src.get(str(d['qid']), {})
    extra = []
    if e.get('elsewhere'):
        extra.append(f"formalized elsewhere: {e['elsewhere']}")
    if e.get('mathlib_statement_only'):
        extra.append(f"Mathlib states it: `{e['mathlib_statement_only']}`")
    best = f" — best: `{d['best']}` ({d.get('status')})" if d.get('best') else ''
    return f"- **{d['title']}** ({d['qid']}){best}. {d.get('note', '')}" + (f" [{'; '.join(extra)}]" if extra else '')


for k, head in (('absent', 'Absent from both (candidates for adding)'), ('partial', 'Only partial on prove2.me'),
                ('unclear', 'Unclear'), ('present', 'Already on prove2.me')):
    out += ['', f'## {head} ({len(by[k])})', ''] + [row(d) for d in sorted(by[k], key=lambda d: d['title'])]
open(os.path.join(HERE, 'results', 'gaps.md'), 'w').write('\n'.join(out) + '\n')
print({k: len(v) for k, v in by.items()}, 'unjudged', len(missing))
