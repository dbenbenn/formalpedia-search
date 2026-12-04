#!/usr/bin/env bash
# fetch_statements.sh [REF]: bring the blobless sparse Formalpedia clone to REF (default HEAD).
# Fetches every missing blob the sparse checkout needs (index/graph JSONL of all environments, Theorems/ and
# Definitions/ of 0df444a) in parallel batches of 10,000 (one `git sparse-checkout add` or `checkout` asking
# for ~1M blobs at once stalls client-side), then checks REF out.
set -uo pipefail
here=$(cd "$(dirname "$(readlink -f "$0")")" && pwd -P)
cd "${FP_MIRROR:-$here/formalpedia}"
ref=${1:-HEAD}
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
mon() { [ -n "${FP_PROGRESS_CMD:-}" ] && $FP_PROGRESS_CMD "$@" >/dev/null 2>&1 || true; }  # optional progress hook
{
  git ls-tree "$ref" | awk '$4 ~ /\.(json|md)$/ {print $3}'
  for e in $(git ls-tree --name-only "$ref" envs/); do
    git ls-tree "$ref" "$e/" | awk '$4 ~ /\/(index|graph)-[0-9]+\.jsonl$/ {print $3}'
  done
  git ls-tree -r "$ref" envs/0df444a/Theorems envs/0df444a/Definitions | awk '{print $3}'
} | sort -u > "$w/all"
git cat-file --batch-check='%(objectname)' --batch-all-objects --unordered 2>/dev/null | sort > "$w/have"
comm -23 "$w/all" "$w/have" > "$w/need"
total=$(wc -l < "$w/need"); echo "need $total blobs"
if [ "$total" -gt 0 ]; then
  split -l 10000 -d -a 4 "$w/need" "$w/b."
  n=$(ls "$w"/b.* | wc -l); mon --phase "fetch=0/$n:running:$total blobs"
  ls "$w"/b.* | xargs -P 8 -I{} sh -c 'for i in 1 2 3 4; do git -c fetch.negotiationAlgorithm=noop fetch origin --no-tags --no-write-fetch-head --recurse-submodules=no --filter=blob:none --stdin < {} >/dev/null 2>&1 && break; sleep $((i*10)); done; touch {}.done' &
  while [ "$(ls "$w"/*.done 2>/dev/null | wc -l)" -lt "$n" ]; do
    sleep 30; mon --phase "fetch=$(ls "$w"/*.done 2>/dev/null | wc -l)/$n:running:$total blobs"
  done
  wait
  mon --phase "fetch=$n/$n:done:$total blobs"
fi
# every needed blob is local now, so neither step below fetches
git sparse-checkout list | grep -q '^/envs/0df444a/Theorems/$' \
  || git sparse-checkout add '/envs/0df444a/Theorems/' '/envs/0df444a/Definitions/' || exit 1
[ "$ref" = HEAD ] || git reset -q --hard "$ref" || exit 1
git -c core.quotePath=false status --short | head -3
