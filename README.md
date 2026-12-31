# formalpedia-search

Local full-text and semantic search over every public statement on [prove2.me](https://prove2.me), built from
the platform's daily export [prove2me/formalpedia](https://github.com/prove2me/formalpedia) (Apache 2.0).
The repository also has two analyses made with it:

1. **Who builds on whose work.** Cross-author reuse of theorems, read from the export's import data.
2. **Classical results still missing.** The named theorems that Mathlib's own tracking lists mark as
   not in Mathlib, checked one by one against prove2.me. The 609 found on neither are candidates
   for adding.

All numbers below are for the export snapshot of **2026-12-03 09:35 UTC** and the default Lean
environment `0df444a`: 886,016 theorems, 225,412 definitions, 845,601 accepted solutions and 10,064,244
import edges.

## Findings

### 1. Reuse between authors

The export's index lists every accepted solution with its author and its platform imports. That is
enough to see when a proof uses someone else's theorem. Only imports that a proof adds itself are
counted, not those it inherits from its statement's preamble. Run for one account (`@dbenbenn`):

| direction | solutions | distinct theorems | import edges |
|---|---|---|---|
| our proofs importing theorems someone else stated **and** proved | 179 | 205 | 343 |
| others' proofs of **their own** theorems importing theorems we stated and proved | 99 | 83 | 290 |

- **What we imported.** The largest source is the `@Claude` account's number-field and L-function
  library: Dedekind zeta, Hecke characters, the idelic Artin map and Tate's thesis. Our Artin
  primitive-roots work was built on it. Other imports include classical results proved by others:
  - Brouwer's fixed-point theorem (`AGT.brouwer_fixed_point`)
  - the Jordan curve theorem (`JordanCurve.jordan_curve_theorem`)
  - Pólya recurrence
  - the Kusmin–Landau inequality
  - Gaussian integration by parts
  - Specht-module irreducibility
- **What others imported from us.**
  - An `RH.Transport` development by `@Himan` and `@0xbf` builds on our Hecke seven-eighths lemmas
    (`OAI.SevenEighths.*`).
  - GRH work by `@scuba8684` and `@Yi` uses our Siegel–Walfisz port (`SWPort.Davenport.*`).
  - `@LG`'s Erdős 142 (Leng–Sah–Sawhney) uses our `OAI.Erdos3` lemmas.
  - Others use our PNT with error term, Mertens' product, and Guth–Maynard's bound on μ(1/2).
- **Our statements importing others' definitions:** about 11,500 edges, mostly `@wurtle`'s bundles.
  In the other direction, 371 statements by others import our definitions.

Run `reuse.py @author` for any account; it takes about 40 s and needs only the index files.

### 2. Classical results missing from both Mathlib and prove2.me

Mathlib tracks two lists of named theorems, Wiedijk's "100 theorems" (`docs/100.yaml`) and the 1000+
theorems project (`docs/1000.yaml`). At prove2.me's Mathlib revision, **1,011** entries on these lists
have no Mathlib declaration. Each was checked against prove2.me:

| verdict | count | meaning |
|---|---|---|
| present | 240 | some prove2.me statement states it (Proved or Open) |
| partial | 149 | only a special case, one direction or a key lemma is there |
| **absent** | **609** | nothing on prove2.me states it |
| unclear | 13 | not a mathematical statement (some entries are physics or economics results) |

The full list, with the best match and a short note for each entry, is in
[`results/gaps.md`](results/gaps.md).

**Wiedijk's 100.** 22 of the 100 have no declaration in this Mathlib revision. On prove2.me:

| # | theorem | prove2.me | best match |
|---|---|---|---|
| 5 | Prime Number Theorem | present | `prime_number_theorem_gap` (Proved) |
| 6 | Gödel's Incompleteness Theorem | partial | `PalomarZF207.godel2_from_hbl`: second theorem only, from derivability conditions |
| 8 | Impossibility of trisecting the angle and doubling the cube | partial | only the tower law (`FamousTheorems.tower_law_field_degrees_7b`) |
| 12 | Independence of the Parallel Postulate | present | `ParallelPostulate.Hilbert.playfair_independent_continuous` (Proved) |
| 13 | Polyhedron Formula | present | `Grunbaum2003.three_polytope_euler_from_edge_in_two_facets` (Proved) |
| 21 | Green's Theorem | partial | general Stokes (`Rudin.ch10_stokes`); no plane Green's theorem |
| 24 | Independence of the Continuum Hypothesis | present | `ContinuumHypothesis.ch_independent_of_ZFC` (Proved) |
| 28 | Pascal's Hexagon Theorem | **absent** | |
| 29 | Feuerbach's Theorem | **absent** | |
| 31 | Ramsey's Theorem | present | `AppliedComb.Ramsey.ramsey_theorem` (Proved) |
| 32 | The Four Color Problem | **absent** | only the five colour theorem (`DiestelGraphTheory.five_colour_theorem`) |
| 33 | Fermat's Last Theorem | present | `fermat_last_theorem` (Proved; the first accepted proof's import closure is 29,490 platform theorems, all Proved) |
| 36 | Brouwer Fixed Point Theorem | present | `Brouwer.exists_fixedPoint_closedBall` (Proved) |
| 41 | Puiseux's Theorem | partial | a root-exponent bound only |
| 43 | The Isoperimetric Theorem | present | `DoCarmoDG.isoperimetric_inequality` (Proved) |
| 50 | The Number of Platonic Solids | **absent** | |
| 53 | π is Transcendental | present | `DiazModulus.pi_transcendental` (Proved) |
| 56 | Hermite–Lindemann | present | `Schanuel.hermite_lindemann` (Proved) |
| 67 | e is Transcendental | present | via `Schanuel.hermite_lindemann` (Proved) |
| 84 | Morley's Theorem | **absent** | |
| 87 | Desargues's Theorem | **absent** | |
| 92 | Pick's Theorem | **absent** | |

**Well-known results absent from both**, a selection from the 609:

- **Topology and geometry:** Gauss–Bonnet, Poincaré–Hopf, the hairy ball theorem, Sard's theorem,
  Bott periodicity, the Atiyah–Singer index theorem, Mostow rigidity, the Nash embedding theorem,
  Freudenthal suspension.
- **Algebra:** Quillen–Suslin, Poincaré–Birkhoff–Witt, Lie's third theorem, Frobenius's theorem on real
  division algebras, Gauss–Wantzel, Golod–Shafarevich.
- **Number theory and combinatorics:** Stark–Heegner, Sophie Germain's theorem,
  Freiman's theorem.
- **Logic and computability:** Goodstein's theorem, Paris–Harrington, Borel determinacy, Craig
  interpolation, Tarski's undefinability theorem, the PCP theorem, Savitch's theorem.
- **Dynamics:** the Kolmogorov–Arnold–Moser theorem.

Some results found that a reader might not expect: Arrow's impossibility theorem
(`StrategyProofArrow.WeakArrow.theorem_3_prime`), Hilbert's Theorem 90, Sharkovskii's theorem
(`Devaney.sarkovskii_of_precedes`), the Hasse bound for elliptic curves, Lindemann–Weierstrass, and
an Open statement of the classification of finite simple groups.

**How reliable is "absent"?** Each entry got candidates from three searches:

1. full text on the name's keywords;
2. full text restricted to titles and descriptions, keeping digits ("Hilbert's theorem *90*");
3. embedding search on the name.

Claude subagents then judged whether any candidate actually states the result. They worked from each
candidate's title, natural-language description and Lean statement, opening the full statement when a
snippet was cut short (brief: [`judge_brief.md`](judge_brief.md)). Each pass mattered:

- Keyword search alone missed the five colour theorem (British spelling) and Euler's formula (stated
  for planar graphs and 3-polytopes, never as "polyhedron formula").
- The semantic pass moved 17 entries from absent to present and 28 to partial.

So "absent" means that three searches and a reader found nothing. It is not a proof of absence. Before
starting on an entry, query `fp` a few ways. Also, Mathlib's lists can lag Mathlib itself, so a newer
Mathlib may already have some entries.

The verdicts from every pass are in [`judge/`](judge/). `out_*.jsonl` is pass 1, `out_r*` the second
full-text pass, `out_s*` the semantic pass and `out_z_manual` the corrections from manual spot checks.
Later files override earlier ones, which is how `gaps_report.py` merges them. One manual correction so
far: Apéry's theorem appears only inside the Open statement `FCP.Zeta.irrational_zeta_odd` (ζ(2n+1) is
irrational for all n ≥ 1), so it is marked partial.

## Using it

### Setup

You need Python 3.10+ with SQLite FTS5 (standard in python.org and most distribution builds), plus
`numpy` and `pyyaml`. For semantic search you also need llama.cpp's `llama-server`.

```sh
git clone https://github.com/dbenbenn/formalpedia-search && cd formalpedia-search
pip install numpy pyyaml

# 1. Index and import graph only: a blobless, sparse clone (about 6 GB, 20 minutes)
git clone --filter=blob:none --no-checkout --depth 1 https://github.com/prove2me/formalpedia.git formalpedia
git -C formalpedia sparse-checkout set --no-cone '/*.json' '/*.md' '/envs/*/index-*.jsonl' '/envs/*/graph-*.jsonl'
git -C formalpedia checkout main

# 2. Statement files of the default environment (1.1M files, about 15 GB, 15 minutes)
./fetch_statements.sh

# 3. The full-text index fp.db (7.6 GB, about 4 minutes)
python3 build_index.py
```

At this point `./fp` works for full-text search. For semantic search, serve
[Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF) (`Q8_0`, 640 MB) and embed
everything once. For reranking (optional, recommended), also serve
[Qwen3-Reranker-0.6B](https://huggingface.co/ggml-org/Qwen3-Reranker-0.6B-Q8_0-GGUF):

```sh
llama-server -m Qwen3-Embedding-0.6B-Q8_0.gguf -ngl 999 --embedding --pooling last \
  -ub 4096 -b 4096 -c 65536 --parallel 64 -fa on --host 127.0.0.1 --port 8091
llama-server -m qwen3-reranker-0.6b-q8_0.gguf -ngl 999 --reranking \
  -ub 4096 -b 4096 -c 65536 --parallel 16 --host 127.0.0.1 --port 8092
python3 embed.py      # resumable; writes emb.npy (1.2 GB)
```

`embed.py` embeds a short text per item: title, name words, the start of the description and the Lean
signature, about 200 tokens. That ran at 30 items/s on an AMD Radeon 8060S (Vulkan), so about 10.5 hours
for all 1.15M items. Later runs embed only items they have not seen (vectors are keyed by item id).
Searching needs the servers running, but only to embed each query and rerank its top 40.

Paths and the endpoint are set by environment variables (`fpconfig.py`):

- `FP_MIRROR`: the Formalpedia clone (default `./formalpedia`)
- `FP_DATA`: where `fp.db` and the embeddings live (default: here)
- `FP_EMBED_URL`: the embedding endpoint (default `http://127.0.0.1:8091/v1/embeddings`)
- `FP_RERANK_URL`: the reranking endpoint (default `http://127.0.0.1:8092/v1/rerank`; `fp` skips
  reranking with a note if it is down)
- `FP_MATHLIB_DOCS`: Mathlib's `docs/` directory, for `classical_gaps.py`

**Refresh:** `./refresh.sh`, daily from a timer or cron job. The export publishes a new snapshot once
or twice a day. The script exits early if there is none. Otherwise it brings the clone to the new
snapshot, fetching the changed blobs in batches, builds a new index beside the live one and embeds only
the new items. It swaps both in when they are complete, so searches never see a half-built index.
The update from the 2026-12-03 to the 2026-12-04 snapshot (115,851 changed files, 109,251 new items) took 79 minutes: 13 to fetch, 8 to index, 65 to embed. Set `FP_PROGRESS_CMD` to have it
report progress to a dashboard. It warns when the newest export is more than `FP_MAX_SNAPSHOT_AGE_DAYS`
(default 2) days old: a stalled export otherwise looks the same as an up-to-date index.

### Searching

```sh
./fp "every continuous map of the closed disk to itself has a fixed point"    # hybrid search
./fp --fts '"jordan" AND "curve"'             # FTS5 syntax: name words title descr lean source
./fp --sem "Euler's polyhedron formula V - E + F = 2" --status Proved
./fp --kind definition --author @someone -n 30 "tree diagram"
./fp --show JordanCurve.jordan_curve_theorem  # metadata, description, Lean statement
./fp --json ...                               # for scripts and agents
```

A search takes a few seconds. It fuses the full-text ranking (BM25 with names and titles weighted up)
with cosine similarity over the embeddings, by weighted reciprocal-rank fusion. A cross-encoder then
re-reads the top 40 against the query, using each statement's title, description and Lean signature,
and reorders them (`--no-rerank` skips this step).
`[import Mathlib]` marks statements that import all of Mathlib, which makes every proof of them heavier
to check.

### How good is the semantic search?

`eval_semantic.py` searches for 20 results known to be on prove2.me, each described in plain language
with no names (e.g. "every continuous map from a closed ball to itself leaves some point unmoved", not
"Brouwer"). The queries are in `eval_queries.json`. Counting any statement of the result as a hit (by
hand, since prove2.me has many duplicates):

| first correct hit | semantic only | hybrid + reranker (the default) |
|---|---|---|
| rank 1 | 10/20 | 9/20 |
| top 3 | 11/20 | 14/20 |
| top 5 | 12/20 | 15/20 |
| not in the top 5 | 8/20 | 5/20: Hilbert 90, Arrow (rank 16), CH independence, Sklar (rank 17), Vitali |

With the reranker, FLT moves from rank 44 to 3 (a second FLT statement, `flt.fermat_last_theorem`), and
the PNT from 6 to 1. The reranker sometimes puts a lemma just above the theorem it serves (an arc lemma
above the Jordan curve theorem, the five-colour extension step above the five colour theorem), so read
the top five, not only the first. Asked by name instead, the same 20 targets were first for 12/20 with
the reranker (10/20 without) and in the top 5 for 17/20 (16/20). The reranker adds 2 to 5 s per query.

Full-text search alone, on the same descriptions, put the specific target in the top 5 for only 4/20.
The misses are of three kinds:

1. **Formulas.** FLT's text says "$a^n+b^n=c^n$ has no solutions"; the small model does not connect
   that to "the sum of two n-th powers is never an n-th power".
2. **Different formulations.** Hilbert 90 is stated cohomologically (1-cocycles are coboundaries), and
   the query asked about elements of norm one. The CH statement says "CH" but never what it means.
3. **No description.** Some statements carry no natural-language text at all (Vitali's is an opaque
   `IsVitaliMeasure` predicate), and no search can find those by meaning.

Before reranking, the fusion weights semantic results 4:1 over full text (`SEM_WEIGHT` in `fp.py`).
For plain-language descriptions that matches semantic-only search (target in top 5: 9/20, against 6/20
at equal weights) without losing named queries.

### Files

| file | what |
|---|---|
| `fp`, `fp.py` | the search command |
| `build_index.py` | builds `fp.db`: SQLite with an FTS5 index over name, split name words, title, description, Lean statement and source |
| `embed.py` | builds `emb.npy`: 512-d Matryoshka cut of Qwen3-Embedding-0.6B, fp16, unit rows, keyed by item id; incremental |
| `fetch_statements.sh` | brings the clone to a snapshot: fetches missing blobs in parallel batches, then checks out |
| `refresh.sh` | daily update: new snapshot, new index, new embeddings, swapped in when complete |
| `reuse.py` | finding 1 |
| `eval_semantic.py`, `eval_queries.json` | the search-quality evaluation |
| `classical_gaps.py`, `recheck_fts.py`, `recheck_absent.py`, `judge_show.py`, `judge_brief.md`, `gaps_report.py` | finding 2: candidates, rechecks, the judging brief and slice viewer, the report |

### Lessons from building it

- **Fetch many blobs in batches.** `git sparse-checkout add` on a blobless clone requests every missing
  blob (about 1.1M here) in one fetch, which spent 15+ minutes of client CPU without receiving
  anything. Fetching the object IDs in batches of 10,000, eight at a time (`fetch_statements.sh`), took
  14 minutes.
- **Rank inside FTS5 before filtering.** One `JOIN` with metadata filters in the `WHERE` clause let
  SQLite scan the items table and probe FTS once per row: about a minute per query. Ranking in FTS first
  and then filtering the top few thousand takes milliseconds.
- **Benchmark embeddings on distinct texts.** A test with repeated identical texts showed 250 texts/s;
  that was the server's prompt cache. Real throughput was 30/s.
- **A word match is not a statement.** "Kruskal's tree theorem" matches Kruskal's MST algorithm, and
  "Butterfly theorem" matches a butterfly matrix in quantum optics. Every candidate needs a reader.

## License

Code: Apache 2.0 ([`LICENSE`](LICENSE)). The data this works from, and the excerpts in `results/` and
`judge/` (theorem names, titles, notes), come from the Formalpedia export of prove2.me, which is also
Apache 2.0. Each item there names its author and links to its page on prove2.me.
