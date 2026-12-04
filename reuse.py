#!/usr/bin/env python3
"""Cross-author reuse on prove2.me, from the Formalpedia index files alone (no Lean needed).

    reuse.py @author [--json OUT]

Counts, for one author A:
  * A's accepted solutions that import a theorem stated *and* proved by someone else, and
  * other authors' accepted solutions that prove their *own* theorems by importing a theorem A stated
    and A proved.
Only imports a solution adds itself count; imports inherited from the statement's preamble do not
(those are the statement's dependencies, not reuse by the prover). A solution's platform imports are
its `rewritten_imports` ("old -> new module"). Also counts statements importing the other side's definitions.
"""
import argparse, collections, glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fpconfig  # noqa: E402


def load():
    mods, items = {}, []
    for envdir in sorted(glob.glob(os.path.join(fpconfig.MIRROR, 'envs', '*'))):
        env = os.path.basename(envdir)
        for f in sorted(glob.glob(f'{envdir}/index-*.jsonl')):
            for line in open(f):
                d = json.loads(line); d['env'] = env
                mods[(env, d['module'])] = d; items.append(d)
    return mods, items


def imports(x):
    return [r.split(' -> ')[1].strip() for r in x.get('rewritten_imports', [])]


def provers(t):
    return {s['author'] for s in t['solutions'] if s.get('status') == 'ACCEPTED'}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('author', help='e.g. @someone')
    ap.add_argument('--json', help='write the edge lists here')
    ap.add_argument('-n', type=int, default=20, help='top theorems to list per direction')
    a = ap.parse_args()
    me = a.author
    mods, items = load()
    uses, used, defs_uses, defs_used = [], [], 0, 0
    for t in items:
        st = set(imports(t))
        for m in st:
            c = mods.get((t['env'], m))
            if c and c['status'] == 'Definition':
                defs_uses += t['author'] == me and c['author'] != me
                defs_used += t['author'] != me and c['author'] == me
        for s in t['solutions']:
            if s.get('status') not in ('ACCEPTED', 'SKETCH_ACCEPTED'):
                continue
            for m in imports(s):
                if m in st:
                    continue
                c = mods.get((t['env'], m))
                if not c or c['status'] == 'Definition':
                    continue
                if s['author'] == me and c['author'] != me and me not in provers(c):
                    uses.append((t, s, c))
                if s['author'] != me and t['author'] != me and c['author'] == me and me in provers(c):
                    used.append((t, s, c))

    def report(title, rows, who):
        print(f'\n== {title}: {len({r[1]["id"] for r in rows})} solutions, {len({r[2]["id"] for r in rows})} '
              f'distinct theorems, {len(rows)} import edges')
        print('   by author:', ', '.join(f'{k} {v}' for k, v in collections.Counter(who(r) for r in rows).most_common(12)))
        g = collections.defaultdict(set)
        for t, s, c in rows:
            g[c['theorem_name']].add(t['theorem_name'])
        for n, ts in sorted(g.items(), key=lambda x: -len(x[1]))[:a.n]:
            print(f'   {len(ts):3}  {n}  (e.g. used for {sorted(ts)[0]})')

    report(f'{me} proofs importing theorems stated and proved by others', uses, lambda r: r[2]['author'])
    report(f"others' proofs of their own theorems importing theorems {me} stated and proved", used, lambda r: r[1]['author'])
    print(f'\n{me} statements importing others\' definitions: {defs_uses} edges; others\' statements importing '
          f'{me} definitions: {defs_used} edges')
    if a.json:
        row = lambda t, s, c: {'theorem': t['theorem_name'], 'env': t['env'], 'solution_author': s['author'],
                               'solution_status': s.get('status'), 'imports': c['theorem_name'],
                               'imported_author': c['author'], 'imported_status': c['status'], 'imported_url': c['url']}
        json.dump({'uses': [row(*r) for r in uses], 'used_by': [row(*r) for r in used]}, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
