#!/usr/bin/env python3
"""Build fp.db: an SQLite FTS5 index over every Formalpedia item (theorems and definitions, all
environments) from the sparse clone at FP_MIRROR.

Statement files are read when checked out (envs/*/Theorems, envs/*/Definitions); the header's
natural-language `statement:` block becomes `descr`, the Lean after the imports becomes `lean`.
Re-run after `git -C $FP_MIRROR pull`. Embeddings are a separate step (embed.py)."""
import json, glob, os, re, sqlite3, sys, time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fpconfig  # noqa: E402
MIRROR = fpconfig.MIRROR
DB = fpconfig.DB


def name_words(name):
    """`OAI.RationalHitting.ExecutableGenerator.implementation` -> 'oai rational hitting executable generator implementation'."""
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', name)
    s = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1 \2', s)
    return re.sub(r'[._\'\s]+', ' ', s).strip().lower()


def parse_statement(path):
    """Return (descr, lean, imports) from an exported statement file, or ('', '', [])."""
    try:
        txt = open(path, encoding='utf-8', errors='replace').read()
    except FileNotFoundError:
        return '', '', []
    head, body, imports = [], [], []
    in_header, block = True, None
    descr = []
    for line in txt.splitlines():
        if in_header and line.startswith('--'):
            m = re.match(r'--\s{0,1}(\w+)\s*:(.*)$', line)
            if m and not line.startswith('--   '):
                block = m.group(1)
                continue
            if block == 'statement':
                descr.append(line[2:].strip())
            continue
        in_header = False
        if line.startswith('import '):
            imports.append(line.split()[1])
        elif line.startswith('set_option linter') or line.strip() in ('section', 'end'):
            continue
        else:
            body.append(line)
    lean = '\n'.join(body).strip()
    lean = re.sub(r'\n{3,}', '\n\n', lean)
    return '\n'.join(descr).strip()[:20000], lean[:30000], imports  # caps: some definition bundles run to MBs


def main():
    """build_index.py [OUT]: write the index to OUT (default fp.db), via OUT.tmp."""
    out = sys.argv[1] if len(sys.argv) > 1 else DB
    t0 = time.time()
    tmp = out + '.tmp'
    if os.path.exists(tmp):
        os.remove(tmp)
    db = sqlite3.connect(tmp)
    db.executescript('''
      PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
      CREATE TABLE items(
        rowid INTEGER PRIMARY KEY, id TEXT, env TEXT, kind TEXT, name TEXT, words TEXT, title TEXT, status TEXT,
        author TEXT, provers TEXT, n_solutions INT, source TEXT, url TEXT, module TEXT, path TEXT,
        created_at TEXT, lean_lines INT, imports TEXT, whole_mathlib INT, descr TEXT, lean TEXT);
      CREATE VIRTUAL TABLE fts USING fts5(
        name, words, title, descr, lean, source, content='items', content_rowid='rowid',
        tokenize="unicode61 remove_diacritics 2");
    ''')
    n = have = 0
    rows = []
    for envdir in sorted(glob.glob(f'{MIRROR}/envs/*')):
        env = os.path.basename(envdir)
        for f in sorted(glob.glob(f'{envdir}/index-*.jsonl')):
            for line in open(f):
                d = json.loads(line)
                descr, lean, imports = parse_statement(f"{MIRROR}/{d['statement_path']}")
                have += bool(lean)
                provers = sorted({s['author'] for s in d['solutions'] if s.get('status') == 'ACCEPTED'})
                rows.append((d['id'], env, 'definition' if d['status'] == 'Definition' else 'theorem',
                             d['theorem_name'], name_words(d['theorem_name']), d.get('title') or '', d['status'], d['author'],
                             ' '.join(provers), len(d['solutions']), d.get('source') or '', d['url'],
                             d['module'], d['statement_path'], d['created_at'], d.get('lean_lines'),
                             ' '.join(imports), int('Mathlib' in imports), descr, lean))
                n += 1
                if len(rows) >= 20000:
                    db.executemany('INSERT INTO items VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', rows)
                    rows.clear()
                    print(f'{n} items, {have} with statement text, {time.time()-t0:.0f}s', file=sys.stderr, flush=True)
    db.executemany('INSERT INTO items VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', rows)
    db.execute("INSERT INTO fts(fts) VALUES('rebuild')")
    db.executescript('''
      CREATE INDEX items_name ON items(env, name);
      CREATE INDEX items_id ON items(id);
      CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT);
    ''')
    snap = json.load(open(f'{MIRROR}/MANIFEST.json'))['generated_at']
    db.executemany('INSERT INTO meta VALUES (?,?)', [('snapshot', snap), ('built', time.strftime('%Y-%m-%dT%H:%M:%S')),
                                                    ('items', str(n)), ('with_statement', str(have))])
    db.commit()
    db.execute("INSERT INTO fts(fts) VALUES('optimize')")
    db.commit()
    db.close()
    os.replace(tmp, out)
    print(f'done: {n} items, {have} with statement text, {time.time()-t0:.0f}s -> {out}', file=sys.stderr)


if __name__ == '__main__':
    main()
