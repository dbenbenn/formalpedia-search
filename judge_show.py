"""judge_show.py FILE START END: print entries START..END-1 of a judge input file compactly."""
import json, re, sys
BOIL = re.compile(r'-- BEGIN pinned source.*?-- END pinned source Lake options|set_option \S+ \S+|noncomputable section|open( scoped)? [^\n]*?(?=theorem|lemma|def|namespace|$)')
f, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
E = json.load(open(f))
print(f'# {len(E)} entries in file; showing {a}..{min(b, len(E))-1}')
for i, e in enumerate(E[a:b], a):
    print(f"\n=== [{i}] {e['qid']}: {e['title']}" + (f"  (Mathlib comment: {e['comment']})" if e.get('comment') else ''))
    for h in e['hits']:
        d = ' '.join((h['descr'] or '').split())[:350]
        l = ' '.join(BOIL.sub(' ', h['lean'] or '').split())[:300]
        print(f"  - {h['name']} [{h['status']}] {h['title'][:120]}\n      D: {d}\n      L: {l}")
