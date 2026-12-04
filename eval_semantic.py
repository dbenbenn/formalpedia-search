"""How well does search find a known statement from a description that avoids its name?

eval_semantic.py [QUERIES.json]  -- each entry [target theorem name, name-free description].
Reports the target's rank (1-based, '-' if not in the top 50) under semantic-only, full-text-only and
hybrid search, over all theorems of the default environment, and the top semantic hit."""
import json, os, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fp  # noqa: E402


class A:
    status = None; kind = 'theorem'; env = '0df444a'; author = None


def rank(rows, target):
    for i, r in enumerate(rows, 1):
        if r['name'] == target:
            return i
    return None


def main():
    qf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.realpath(__file__)), 'eval_queries.json')
    db = sqlite3.connect(f'file:{fp.DB}?mode=ro', uri=True)
    res = []
    for target, q in json.load(open(qf)):
        sem = fp.search_sem(db, q, A, 50)
        fts = fp.search_fts(db, q, A, 50)
        hyb = fp.fuse([fts, sem], 50, [1.0, fp.SEM_WEIGHT])
        rr = fp.rerank(db, q, hyb[:fp.RERANK_POOL]) or []
        rer = rr + hyb[fp.RERANK_POOL:]
        rs, rf, rh, rk = (rank(fp.fetch(db, x), target) for x in (sem, fts, hyb, rer))
        top = fp.fetch(db, rer[:3])
        res.append((rs, rf, rh, rk))
        f = lambda r: f'{r:>3}' if r else '  -'
        print(f"sem {f(rs)}  fts {f(rf)}  hyb {f(rh)}  rerank {f(rk)}  {target[:44]:44}  top reranked: {' | '.join(t['name'][:40] for t in top)}")
    for k, name in enumerate(('semantic', 'full text', 'hybrid', 'reranked')):
        rr = [r[k] for r in res]
        print(f"{name:9}: top-1 {sum(r == 1 for r in rr if r)}/{len(rr)}, top-5 {sum(r <= 5 for r in rr if r)}, "
              f"top-20 {sum(r <= 20 for r in rr if r)}, top-50 {sum(1 for r in rr if r)}")


if __name__ == '__main__':
    main()
