"""Embed every item of fp.db with an embedding server (Qwen3-Embedding-0.6B via llama-server, FP_EMBED_URL) into
emb.npy (float16, N x 512, unit rows; Matryoshka truncation) + emb_rowids.npy. Resumable: parts are kept in
emb_parts/ keyed by rowid range, so a rerun after an interruption only embeds what is missing.
After a rebuild of fp.db (rowids change), delete emb_parts/ first."""
import json, os, sqlite3, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fpconfig  # noqa: E402

HERE = fpconfig.DATA
DB = fpconfig.DB
PARTS = os.path.join(HERE, 'emb_parts')
URL = fpconfig.EMB_URL
DIM, CHUNK, BATCH, WORKERS, MAXCH = 512, 20000, 64, 8, 700  # ~200 tokens: the GPU does ~9k tokens/s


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


def mon(*a):
    fpconfig.progress(*a)


def main():
    os.makedirs(PARTS, exist_ok=True)
    db = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    maxrow = db.execute('SELECT max(rowid) FROM items').fetchone()[0]
    starts = list(range(1, maxrow + 1, CHUNK))
    t0, done = time.time(), 0
    with ThreadPoolExecutor(WORKERS) as ex:
        for k, s in enumerate(starts):
            f = os.path.join(PARTS, f'{s:08d}.npz')
            if os.path.exists(f):
                continue
            rows = db.execute('SELECT rowid,name,words,title,descr,lean FROM items WHERE rowid >= ? AND rowid < ? ORDER BY rowid',
                              (s, s + CHUNK)).fetchall()
            texts = [text(*r[1:]) for r in rows]
            vecs = list(ex.map(post, [texts[i:i + BATCH] for i in range(0, len(texts), BATCH)]))
            np.savez(f, rowids=np.array([r[0] for r in rows], dtype=np.int64), emb=np.concatenate(vecs))
            done += len(rows)
            rate = done / (time.time() - t0)
            print(f'{k+1}/{len(starts)} chunks, {rate:.0f}/s', file=sys.stderr, flush=True)
            mon('--phase', f'embed={k+1}/{len(starts)}:running:{rate:.0f}/s')
    parts = sorted(os.listdir(PARTS))
    R = np.concatenate([np.load(os.path.join(PARTS, p))['rowids'] for p in parts])
    E = np.concatenate([np.load(os.path.join(PARTS, p))['emb'] for p in parts])
    np.save(os.path.join(HERE, 'emb.tmp.npy'), E); np.save(os.path.join(HERE, 'emb_rowids.tmp.npy'), R)
    os.replace(os.path.join(HERE, 'emb.tmp.npy'), os.path.join(HERE, 'emb.npy'))
    os.replace(os.path.join(HERE, 'emb_rowids.tmp.npy'), os.path.join(HERE, 'emb_rowids.npy'))
    mon('--phase', f'embed={len(starts)}/{len(starts)}:done')
    print('done', E.shape, file=sys.stderr)


if __name__ == '__main__':
    main()
