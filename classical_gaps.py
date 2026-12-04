"""Named classical results (Mathlib docs/100.yaml (Wiedijk) and docs/1000.yaml (the 1000+ theorems project)) that Mathlib lacks, checked
against the local prove2.me index. Writes gaps.json and gaps.md next to this file.

For each entry with no `decl`/`decls` in Mathlib: full-text search for the eponym/keywords of its title, plus
embedding search on the title when emb.npy exists. A hit only says a statement with matching words exists; a
human or agent still has to read it (fp --show NAME) before calling the result available."""
import json, os, re, sqlite3, sys
import yaml

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import fp  # noqa: E402

import fpconfig  # noqa: E402
DOCS = fpconfig.MATHLIB_DOCS
GENERIC = set('theorem theorems lemma lemmas conjecture formula formulas law laws principle identity criterion '
              'the of a an and on in for to s de la von van der property inequality equation problem rule '
              'first second third fundamental'.split())


class A:  # filters for fp's search helpers
    status = None; kind = 'theorem'; env = '0df444a'; author = None


def keywords(title):
    toks = [t for t in re.split(r"[^\w]+", title.lower()) if t]
    return [t for t in toks if t not in GENERIC and not t.isdigit()] or toks


def main():
    entries = {f'100:{k}': v for k, v in yaml.safe_load(open(f'{DOCS}/100.yaml')).items()}
    entries.update(yaml.safe_load(open(f'{DOCS}/1000.yaml')))
    db = sqlite3.connect(f'file:{fp.DB}?mode=ro', uri=True)
    out = []
    for qid, v in entries.items():
        if v.get('decl') or v.get('decls'):
            continue
        title = v['title']
        kw = keywords(title)
        q = ' AND '.join(f'"{t}"' for t in kw)
        try:
            hits = fp.search_fts(db, q, A, 8)
        except sqlite3.OperationalError:
            hits = []
        n_and = len(hits)
        hits += [h for h in fp.search_fts(db, ' OR '.join(f'"{t}"' for t in kw), A, 8) if h not in hits]  # OR-ranked: catches other spellings
        sem = fp.search_sem(db, f'{title}', A, 8)
        rows = fp.fetch(db, fp.fuse([hits, sem], 16))
        snip = {r[0]: (r[1], r[2]) for r in db.execute(
            f"SELECT rowid, descr, lean FROM items WHERE rowid IN ({','.join(str(r['rowid']) for r in rows) or 0})")}
        fts_set = set(hits)
        out.append({'qid': qid, 'title': title, 'mathlib_statement_only': v.get('statement'),
                    'elsewhere': v.get('url'), 'comment': v.get('comment'), 'keywords': kw,
                    'n_fts_hits': n_and,
                    'hits': [{'name': r['name'], 'status': r['status'], 'title': r['title'], 'url': r['url'],
                              'provers': r['provers'], 'via': 'fts' if r['rowid'] in fts_set else 'sem',
                              'descr': (snip[r['rowid']][0] or '')[:500],
                              'lean': (snip[r['rowid']][1] or '')[:400]} for r in rows]})
    json.dump(out, open(os.path.join(HERE, 'gaps.json'), 'w'), indent=1, ensure_ascii=False)
    k = 8
    os.makedirs(os.path.join(HERE, 'judge'), exist_ok=True)
    for i in range(k):
        json.dump(out[i::k], open(os.path.join(HERE, 'judge', f'in_{i}.json'), 'w'), indent=1, ensure_ascii=False)
    nohit = [e for e in out if not e['n_fts_hits']]
    print(f'{len(entries)} entries; {len(out)} not in Mathlib; {len(nohit)} with no full-text hit on p2m', file=sys.stderr)


if __name__ == '__main__':
    main()
