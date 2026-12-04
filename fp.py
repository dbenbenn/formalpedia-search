"""fp: search the local Formalpedia index of prove2.me statements.

  fp "jordan curve theorem"              hybrid search (full text + embeddings when built)
  fp --fts 'brouwer AND fixed'           FTS5 query syntax only (columns: name words title descr lean source)
  fp --sem "every continuous self-map of a disk has a fixed point"
  fp --status Proved --kind theorem --env 0df444a -n 30 QUERY
  fp --show NAME_OR_ID                   print one item: metadata, description, Lean statement
  fp --json ...                          machine-readable output (for agents and scripts)

The index lives in fp.db, built by build_index.py from a sparse clone of github.com/prove2me/formalpedia;
embeddings (emb.npy + emb_rowids.npy) by embed.py. Semantic queries need the embedding server (FP_EMBED_URL).
"""
import argparse, json, os, re, sqlite3, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fpconfig  # noqa: E402

HERE = fpconfig.DATA
DB = fpconfig.DB
EMB_URL = fpconfig.EMB_URL
RERANK_URL = fpconfig.RERANK_URL
RERANK_POOL = 40  # candidates the reranker re-reads
QUERY_INSTRUCT = 'Instruct: Given a description of a mathematical result, retrieve formal statements of it\nQuery: '
DIM = 512  # Matryoshka truncation used by embed.py

COLS = 'rowid,id,env,kind,name,title,status,author,provers,url,path,whole_mathlib,imports'


def fts_query(q):
    """Plain words -> OR of quoted tokens (bm25 ranks by how many match). Explicit FTS syntax passes through."""
    if re.search(r'\b(AND|OR|NOT|NEAR)\b|"', q):
        return q
    toks = [t for t in re.split(r"[^\w]+", q.lower()) if t and t not in STOP]
    return ' OR '.join(f'"{t}"' for t in toks) or '""'


STOP = set('a an the of on in for to and or is are be by with from that this as at its it every any all some there'.split())


def where_clause(a):
    w, p = [], []
    for col, val in (('status', a.status), ('kind', a.kind), ('env', a.env), ('author', a.author)):
        if val:
            w.append(f'items.{col} = ?'); p.append(val)
    return w, p


def search_fts(db, q, a, k):
    """Rank inside FTS first (cheap), then apply the metadata filters to the top candidates: a JOIN with the
    filters in one WHERE lets SQLite scan items and probe FTS per row, ~1 min per query."""
    w, p = where_clause(a)
    pool = k if not w else max(5000, 50 * k)
    sql = ('WITH c AS MATERIALIZED (SELECT rowid, bm25(fts, 10.0, 6.0, 8.0, 3.0, 1.0, 1.0) AS s FROM fts '
           'WHERE fts MATCH ? ORDER BY s LIMIT ?) '
           'SELECT c.rowid FROM c JOIN items ON items.rowid = c.rowid'
           + (' WHERE ' + ' AND '.join(w) if w else '') + ' ORDER BY c.s LIMIT ?')
    return [r[0] for r in db.execute(sql, [fts_query(q), pool] + p + [k])]


_EMB = None


def load_emb():
    global _EMB
    if _EMB is None:
        import numpy as np
        f = os.path.join(HERE, 'emb.npy')
        if not os.path.exists(f):
            _EMB = False
        else:
            _EMB = (np.load(f, mmap_mode='r'), np.load(os.path.join(HERE, 'emb_rowids.npy')))
    return _EMB


def embed(texts):
    import numpy as np
    req = urllib.request.Request(EMB_URL, data=json.dumps({'input': texts}).encode(),
                                 headers={'Content-Type': 'application/json'})
    v = np.array([d['embedding'] for d in json.load(urllib.request.urlopen(req, timeout=120))['data']], dtype=np.float32)
    v = v[:, :DIM]
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def search_sem(db, q, a, k):
    import numpy as np
    e = load_emb()
    if not e:
        return []
    M, rowids = e
    try:
        qv = embed([QUERY_INSTRUCT + q])[0].astype(np.float16)
    except Exception as ex:
        print(f'(semantic search unavailable: {ex}; start the embedding server, see README)', file=sys.stderr)
        return []
    scores = np.empty(len(rowids), dtype=np.float32)
    step = 200000
    for i in range(0, len(rowids), step):
        scores[i:i + step] = M[i:i + step] @ qv
    w, p = where_clause(a)
    top = np.argsort(-scores)[: k * (20 if w else 1)]
    out = [int(rowids[i]) for i in top]
    if w:
        keep = {r[0] for r in db.execute(
            f"SELECT rowid FROM items WHERE rowid IN ({','.join(map(str, out))}) AND " + ' AND '.join(w), p)}
        out = [r for r in out if r in keep]
    return out[:k]


SEM_WEIGHT = 4.0  # eval_semantic.py: best top-1/top-5 on both name-free and named queries


def fuse(lists, k, weights=None):
    """Weighted reciprocal-rank fusion. In main(), lists are [full text, semantic], weighted 1 : SEM_WEIGHT."""
    weights = weights or [1.0] * len(lists)
    score = {}
    for lst, w in zip(lists, weights):
        for rank, r in enumerate(lst):
            score[r] = score.get(r, 0) + w / (60 + rank)
    return sorted(score, key=lambda r: -score[r])[:k]


def rerank(db, q, rowids):
    """Reorder candidates with the cross-encoder at RERANK_URL, which reads the query and each statement's
    title, description and Lean signature together. Returns None if the server is unavailable."""
    if not rowids:
        return rowids
    docs = {}
    for r, title, descr, lean in db.execute(
            f"SELECT rowid, title, descr, lean FROM items WHERE rowid IN ({','.join(map(str, rowids))})"):
        lean = lean or ''
        i = lean.find(':=')
        docs[r] = f"{title}\n{(descr or '')[:800]}\n{(lean[:i] if i > 0 else lean)[-400:]}".strip()[:1500]
    body = {'query': q, 'documents': [docs.get(r, '') for r in rowids]}
    try:
        req = urllib.request.Request(RERANK_URL, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
        res = json.load(urllib.request.urlopen(req, timeout=120))['results']
    except Exception as ex:
        print(f'(reranker unavailable: {ex}; results are not reranked)', file=sys.stderr)
        return None
    order = sorted(res, key=lambda x: -x['relevance_score'])
    return [rowids[x['index']] for x in order]


def fetch(db, rowids):
    if not rowids:
        return []
    rows = {r[0]: r for r in db.execute(f"SELECT {COLS} FROM items WHERE rowid IN ({','.join(map(str, rowids))})")}
    keys = COLS.split(',')
    return [dict(zip(keys, rows[r])) for r in rowids if r in rows]


def show(db, key):
    r = db.execute('SELECT * FROM items WHERE id = ? OR name = ? ORDER BY env = "0df444a" DESC', (key, key)).fetchall()
    if not r:
        sys.exit(f'no item {key!r}')
    cols = [c[0] for c in db.execute('SELECT * FROM items LIMIT 0').description]
    for row in r:
        d = dict(zip(cols, row))
        for c in ('name', 'kind', 'status', 'author', 'provers', 'env', 'url', 'path', 'title', 'source', 'imports'):
            print(f'{c:9}: {d[c]}')
        print('\n' + (d['descr'] or '(no description: statement file not checked out)') + '\n')
        print(d['lean'] or '')
        print('-' * 80)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('query', nargs='*')
    ap.add_argument('--fts', action='store_true', help='full-text search only')
    ap.add_argument('--sem', action='store_true', help='embedding search only')
    ap.add_argument('--status', help='Proved, Open, Disproved, Definition, ...')
    ap.add_argument('--kind', choices=['theorem', 'definition'])
    ap.add_argument('--env', help='environment, e.g. 0df444a (default: all)')
    ap.add_argument('--author', help='e.g. @someone')
    ap.add_argument('-n', type=int, default=15)
    ap.add_argument('--show', metavar='NAME_OR_ID')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--no-rerank', action='store_true', help='skip the cross-encoder reranking step')
    a = ap.parse_args()
    db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    if a.show:
        return show(db, a.show)
    q = ' '.join(a.query)
    if not q:
        ap.error('query required')
    lists, weights = [], []
    if not a.sem:
        lists.append(search_fts(db, q, a, max(a.n, 50))); weights.append(1.0)
    if not a.fts:
        lists.append(search_sem(db, q, a, max(a.n, 50))); weights.append(SEM_WEIGHT)
    fused = fuse(lists, max(a.n, RERANK_POOL), weights)
    rr = None if a.no_rerank else rerank(db, q, fused[:RERANK_POOL])
    res = fetch(db, (rr + fused[RERANK_POOL:] if rr is not None else fused)[:a.n])
    if a.json:
        print(json.dumps(res, indent=1))
        return
    for d in res:
        heavy = ' [import Mathlib]' if d['whole_mathlib'] else ''
        prov = f" proved by {d['provers']}" if d['provers'] else ''
        print(f"{d['status']:10} {d['name']}  ({d['env']}, {d['author']}{prov}){heavy}\n           {d['title'][:150]}\n           {d['url']}")


if __name__ == '__main__':
    main()
