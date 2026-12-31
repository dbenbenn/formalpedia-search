#!/usr/bin/env bash
# refresh.sh: update the mirror to the newest Formalpedia snapshot, then rebuild the index and embed the new
# items. Nothing changes for searches until the new index and embeddings are complete; then both are swapped
# in. Exits early if there is no new snapshot (FORCE=1 rebuilds anyway). Needs the embedding server.
set -euo pipefail
here=$(cd "$(dirname "$(readlink -f "$0")")" && pwd -P); cd "$here"
py=${FP_PYTHON:-$( [ -x "$here/pyenv/bin/python3" ] && echo "$here/pyenv/bin/python3" || echo python3 )}
mirror=${FP_MIRROR:-$here/formalpedia}
data=${FP_DATA:-$here}
mon() { [ -n "${FP_PROGRESS_CMD:-}" ] && $FP_PROGRESS_CMD "$@" >/dev/null 2>&1 || true; }
# "up to date" says nothing about age: the export stopped on 2026-12-19 and this looked healthy for 12 days.
max_age=${FP_MAX_SNAPSHOT_AGE_DAYS:-2}
check_age() {
  local t age
  t=$(git -C "$mirror" log -1 --format=%ct origin/main); age=$(( ($(date +%s) - t) / 86400 ))
  [ $(( $(date +%s) - t )) -le $((max_age * 86400)) ] && return 0
  echo "WARNING: newest export is $age days old ($snap)"
  mon --alert "newest Formalpedia export is $age days old ($snap); fp misses statements published since"
}
fail() { mon --state failed --note "failed at: $1 (journalctl --user -u fp-refresh)"; exit 1; }

mon --title "Formalpedia nightly refresh (fp search index)" --state running --note "checking for a new snapshot" --clear-alerts
git -C "$mirror" fetch -q --depth 1 --filter=blob:none origin main || fail "git fetch"
cur=$(git -C "$mirror" rev-parse HEAD); new=$(git -C "$mirror" rev-parse origin/main)
snap=$(git -C "$mirror" log -1 --format=%s origin/main)
if [ "$cur" = "$new" ] && [ -z "${FORCE:-}" ] && [ -f "$data/fp.db" ]; then
  mon --state done --note "up to date: $snap"; check_age; exit 0
fi
mon --note "updating to $snap"
./fetch_statements.sh origin/main || fail "fetching blobs"

stage="$data/.next"; rm -rf "$stage"; mkdir -p "$stage"
mon --phase "index=0/1:running"
"$py" -I build_index.py "$stage/fp.db" || fail "build_index"
mon --phase "index=1/1:done"
"$py" -I embed.py --db "$stage/fp.db" --prev "$data" --out "$stage" || fail "embed"
# swap in: the index first, then the embeddings (fp reads emb.npy and emb_rowids.npy per query)
mv -f "$stage/fp.db" "$data/fp.db"
for f in emb_ids emb emb_rowids; do mv -f "$stage/$f.npy" "$data/$f.npy"; done
rm -rf "$stage"

# the depth-1 mirror keeps old snapshots' objects until gc; collect them weekly (Sundays)
if [ "$(date +%u)" = 7 ]; then
  mon --note "weekly git gc"
  git -C "$mirror" reflog expire --expire=now --all && git -C "$mirror" gc -q --prune=now || true
fi
items=$("$py" -I -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute('select count(*) from items').fetchone()[0])" "$data/fp.db")
mon --state done --note "$snap: $items items indexed"
check_age
echo "refreshed to $snap: $items items"
