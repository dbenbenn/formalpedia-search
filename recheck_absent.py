"""After embeddings exist: for every entry judged `absent`, collect embedding-search candidates the judges did not
see (query: the title, and the title phrased as a statement request) -> judge/recheck_in.json, same format as
judge/in_*.json, for a second judging pass. Needs the fp-embed server and emb.npy."""
import glob, json, os, sqlite3, sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import fp  # noqa: E402


class A:
    status = None; kind = 'theorem'; env = '0df444a'; author = None


src = {str(e['qid']): e for e in json.load(open(os.path.join(HERE, 'gaps.json')))}
final = {}  # later passes (out_r*, out_s*) override earlier ones
for f in sorted(glob.glob(os.path.join(HERE, 'judge', 'out_*.jsonl'))):
    for line in open(f):
        if line.strip():
            d = json.loads(line); final[str(d['qid'])] = d['verdict']
absent = [q for q, v in final.items() if v == 'absent']
assert fp.load_emb(), 'emb.npy missing: run embed.py first'
import numpy as np
db = sqlite3.connect(f'file:{fp.DB}?mode=ro', uri=True)
M, R = fp.load_emb()
ok = {r[0] for r in db.execute("SELECT rowid FROM items WHERE kind='theorem' AND env='0df444a'")}
mask = np.fromiter((r in ok for r in R), bool, len(R))
queries = [(q, t) for q in absent for t in (src[q]['title'], f"Statement of the {src[q]['title']}")]
Q = np.concatenate([fp.embed([fp.QUERY_INSTRUCT + t for _, t in queries[i:i + 64]]) for i in range(0, len(queries), 64)])
K = 40
best_s = np.full((len(Q), K), -9.0, np.float32); best_i = np.zeros((len(Q), K), np.int64)
for i in range(0, len(R), 100000):
    S = np.asarray(M[i:i + 100000], np.float32) @ Q.T          # (chunk, nq)
    S[~mask[i:i + 100000]] = -9.0
    top = np.argpartition(-S, K, axis=0)[:K]                   # (K, nq)
    cs = np.concatenate([best_s, np.take_along_axis(S, top, 0).T], 1)
    ci = np.concatenate([best_i, (top + i).T], 1)
    o = np.argsort(-cs, 1)[:, :K]
    best_s, best_i = np.take_along_axis(cs, o, 1), np.take_along_axis(ci, o, 1)
semq = {}
for (q, _), idx in zip(queries, best_i):
    semq.setdefault(q, []).append([int(R[j]) for j in idx[:12]])
out = []
for q in absent:
    e = src[q]
    seen = {h['name'] for h in e['hits']}
    rows = [r for r in fp.fetch(db, fp.fuse(semq[q], 24)) if r['name'] not in seen][:10]
    snip = {r[0]: (r[1], r[2]) for r in db.execute(
        f"SELECT rowid, descr, lean FROM items WHERE rowid IN ({','.join(str(r['rowid']) for r in rows) or 0})")}
    out.append({**{k: e[k] for k in ('qid', 'title', 'comment')},
                'hits': [{'name': r['name'], 'status': r['status'], 'title': r['title'], 'url': r['url'],
                          'provers': r['provers'], 'via': 'sem', 'descr': (snip[r['rowid']][0] or '')[:500],
                          'lean': (snip[r['rowid']][1] or '')[:400]} for r in rows]})
json.dump(out, open(os.path.join(HERE, 'judge', 'recheck_in.json'), 'w'), indent=1, ensure_ascii=False)
print(len(out), 'absent entries with new semantic candidates -> judge/recheck_in.json')
