"""Embed the items of an index for semantic search, incrementally.

    embed.py [--db PATH] [--prev DIR] [--out DIR]

The store is keyed by item id (a theorem's UUID): emb.npy (float16, N x 512, unit rows; a Matryoshka cut of
Qwen3-Embedding-0.6B) and emb_ids.npy. Items of --db already in the store under --prev are reused; only new
ones are embedded, through the server at FP_EMBED_URL. emb_rowids.npy maps each row to its rowid in --db, so
it must be rewritten whenever the index is rebuilt; this script always does. Work is checkpointed in
OUT/emb_parts/ every CHUNK items, so an interrupted run resumes where it stopped.
Defaults: --db fp.db, --prev and --out the data directory (FP_DATA)."""
import argparse, json, os, sqlite3, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fpconfig  # noqa: E402

URL = fpconfig.EMB_URL
DIM, CHUNK, BATCH, WORKERS, MAXCH = 512, 20000, 64, 8, 700  # ~200 tokens per item: the GPU does ~9k tokens/s


def text(name, words, title, descr, lean):
    lean = lean or ''
    i = lean.find(':=')
    sig = (lean[:i] if i > 0 else lean)[-250:]
    t = f"{title}\n{words}\n{(descr or '')[:400]}\n{sig}".strip()
    return t[:MAXCH]


def post(texts):
    req = urllib.request.Request(URL, data=json.dumps({'input': texts}).encode(),
                                 headers={'Content-Type': 'application/json'})
    for i in range(5):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=600))['data']
            v = np.array([x['embedding'] for x in d], dtype=np.float32)[:, :DIM]
            return (v / np.linalg.norm(v, axis=1, keepdims=True)).astype(np.float16)
        except Exception as e:
            print('retry', i, e, file=sys.stderr); time.sleep(10 * (i + 1))
    raise RuntimeError('embedding server failed')


def load_store(d):
    """(ids, vectors) from directory d; migrates the older rowid-keyed store using the index it was made for."""
    e, ids, rows = (os.path.join(d, f) for f in ('emb.npy', 'emb_ids.npy', 'emb_rowids.npy'))
    if os.path.exists(e) and os.path.exists(ids):
        return np.load(ids), np.load(e)
    if os.path.exists(e) and os.path.exists(rows) and os.path.exists(os.path.join(d, 'fp.db')):
        old = sqlite3.connect(f"file:{os.path.join(d, 'fp.db')}?mode=ro", uri=True)
        r2id = dict(old.execute('SELECT rowid, id FROM items'))
        return np.array([r2id[int(r)] for r in np.load(rows)]), np.load(e)
    return np.array([], dtype='<U36'), np.zeros((0, DIM), np.float16)


def save(out, ids, E, rowids):
    for name, arr in (('emb', E), ('emb_ids', ids), ('emb_rowids', rowids)):
        np.save(os.path.join(out, f'{name}.tmp.npy'), arr)
    for name in ('emb', 'emb_ids', 'emb_rowids'):
        os.replace(os.path.join(out, f'{name}.tmp.npy'), os.path.join(out, f'{name}.npy'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--db', default=fpconfig.DB)
    ap.add_argument('--prev', default=fpconfig.DATA)
    ap.add_argument('--out', default=fpconfig.DATA)
    a = ap.parse_args()
    parts = os.path.join(a.out, 'emb_parts')
    os.makedirs(parts, exist_ok=True)
    db = sqlite3.connect(f'file:{a.db}?mode=ro', uri=True)
    id2row = dict(db.execute('SELECT id, rowid FROM items'))
    old_ids, old_E = load_store(a.prev)
    have = set(old_ids.tolist())
    for p in sorted(os.listdir(parts)):  # checkpoints of an interrupted run
        have.update(np.load(os.path.join(parts, p))['ids'].tolist())
    todo = sorted((r, i) for i, r in id2row.items() if i not in have)
    print(f'{len(id2row)} items; {len(id2row) - len(todo)} already embedded; {len(todo)} to embed', file=sys.stderr, flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(WORKERS) as ex:
        for k in range(0, len(todo), CHUNK):
            chunk = todo[k:k + CHUNK]
            q = ','.join(str(r) for r, _ in chunk)
            rows = {r[0]: r[1:] for r in db.execute(f'SELECT rowid,name,words,title,descr,lean FROM items WHERE rowid IN ({q})')}
            texts = [text(*rows[r]) for r, _ in chunk]
            vecs = np.concatenate(list(ex.map(post, [texts[i:i + BATCH] for i in range(0, len(texts), BATCH)])))
            np.savez(os.path.join(parts, f'{time.time_ns()}.npz'), ids=np.array([i for _, i in chunk]), emb=vecs)
            done = k + len(chunk)
            rate = done / (time.time() - t0)
            print(f'{done}/{len(todo)} embedded, {rate:.0f}/s', file=sys.stderr, flush=True)
            fpconfig.progress('--phase', f'embed={done}/{len(todo)}:running:{rate:.0f}/s')
    # assemble: keep stored vectors of items still in the index, add the new ones
    keep = np.array([i in id2row for i in old_ids.tolist()], bool)
    ids, E = [old_ids[keep]], [old_E[keep]]
    for p in sorted(os.listdir(parts)):
        z = np.load(os.path.join(parts, p))
        m = np.array([i in id2row for i in z['ids'].tolist()], bool)
        ids.append(z['ids'][m]); E.append(z['emb'][m])
    ids, E = np.concatenate(ids), np.concatenate(E)
    _, first = np.unique(ids, return_index=True)  # a resumed run can repeat an id; keep one
    first.sort()
    ids, E = ids[first], E[first]
    rowids = np.array([id2row[i] for i in ids.tolist()], np.int64)
    save(a.out, ids, E, rowids)
    for p in os.listdir(parts):
        os.remove(os.path.join(parts, p))
    print(f'done: {len(ids)} vectors ({len(todo)} new, {int((~keep).sum())} dropped)', file=sys.stderr)
    fpconfig.progress('--phase', f'embed={len(todo)}/{len(todo)}:done')


if __name__ == '__main__':
    main()
