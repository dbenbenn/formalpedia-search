"""Second retrieval pass for entries judged absent/unclear: the first pass dropped digits ("Hilbert's theorem 90"
-> "hilbert") and ranked over all columns, so famous statements were buried under lemmas that merely mention
the eponym. Here: AND of keywords (digits kept) restricted to title/descr, the eponym phrase in title/descr, and
the eponym alone in title. New candidates only -> judge/recheck_fts_in.json (judge_show.py format)."""
import glob, json, os, re, sqlite3, sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import fp  # noqa: E402

GENERIC = set('theorem theorems the of a an and on in for to s de la von van der first second third'.split())


class A:
    status = None; kind = 'theorem'; env = '0df444a'; author = None


def toks(title):
    title = re.sub(r'\(.*?\)', ' ', title.replace('&ndash;', '-'))
    return [t for t in re.split(r'[^\w]+', title.lower()) if t and t not in GENERIC]


src = {str(e['qid']): e for e in json.load(open(os.path.join(HERE, 'gaps.json')))}
todo = []
for f in sorted(glob.glob(os.path.join(HERE, 'judge', 'out_*.jsonl'))):
    for line in open(f):
        if line.strip():
            d = json.loads(line)
            if d['verdict'] in ('absent', 'unclear'):
                todo.append(str(d['qid']))
db = sqlite3.connect(f'file:{fp.DB}?mode=ro', uri=True)
out = []
for n, q in enumerate(todo):
    e = src[q]; seen = {h['name'] for h in e['hits']}
    t = toks(e['title'])
    if not t:
        continue
    qs = ['{title descr words} : (' + ' AND '.join(f'"{x}"' for x in t) + ')',
          '{title descr} : "' + ' '.join(t) + '"',
          '{title words} : (' + ' AND '.join(f'"{x}"' for x in t[:2]) + ')']
    lists = []
    for qq in qs:
        try:
            lists.append(fp.search_fts(db, qq, A, 10))
        except sqlite3.OperationalError as ex:
            print('skip', qq, ex, file=sys.stderr)
    rows = [r for r in fp.fetch(db, fp.fuse(lists, 14)) if r['name'] not in seen][:10]
    if not rows:
        continue
    snip = {r[0]: (r[1], r[2]) for r in db.execute(
        f"SELECT rowid, descr, lean FROM items WHERE rowid IN ({','.join(str(r['rowid']) for r in rows)})")}
    out.append({'qid': e['qid'], 'title': e['title'], 'comment': e.get('comment'),
                'hits': [{'name': r['name'], 'status': r['status'], 'title': r['title'], 'url': r['url'],
                          'provers': r['provers'], 'via': 'fts2', 'descr': (snip[r['rowid']][0] or '')[:500],
                          'lean': (snip[r['rowid']][1] or '')[:400]} for r in rows]})
    if n % 50 == 0:
        print(n, len(todo), file=sys.stderr, flush=True)
json.dump(out, open(os.path.join(HERE, 'judge', 'recheck_fts_in.json'), 'w'), indent=1, ensure_ascii=False)
print(len(todo), 'rechecked;', len(out), 'have new candidates -> judge/recheck_fts_in.json')
