#!/usr/bin/env bash
# Fetch the statement blobs (Theorems/, Definitions/ of env 0df444a) of the blobless Formalpedia mirror in
# parallel batches (one giant `git sparse-checkout add` request stalls client-side), then check them out.
set -uo pipefail
here=$(cd "$(dirname "$(readlink -f "$0")")" && pwd -P)
cd "${FP_MIRROR:-$here/formalpedia}"
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
git ls-tree -r HEAD envs/0df444a/Theorems envs/0df444a/Definitions | awk '{print $3}' > "$w/all"
git cat-file --batch-check='%(objectname)' --batch-all-objects --unordered 2>/dev/null | sort > "$w/have"
sort "$w/all" | comm -23 - "$w/have" > "$w/need"
total=$(wc -l < "$w/need"); echo "need $total blobs"
split -l 10000 -d -a 4 "$w/need" "$w/b."
mon() { [ -n "${FP_PROGRESS_CMD:-}" ] && $FP_PROGRESS_CMD "$@" >/dev/null 2>&1 || true; }  # optional progress hook
n=$(ls "$w"/b.* | wc -l); mon --state running --note "fetching $total statement blobs in $n batches" --phase "fetch=0/$n"
ls "$w"/b.* | xargs -P 8 -I{} sh -c 'for i in 1 2 3 4; do git -c fetch.negotiationAlgorithm=noop fetch origin --no-tags --no-write-fetch-head --recurse-submodules=no --filter=blob:none --stdin < {} >/dev/null 2>&1 && break; sleep $((i*10)); done; touch {}.done' &
while [ "$(ls "$w"/*.done 2>/dev/null | wc -l)" -lt "$n" ]; do
  sleep 30; mon --phase "fetch=$(ls "$w"/*.done 2>/dev/null | wc -l)/$n"
done
wait
mon --phase "fetch=$n/$n:done" --phase "checkout=0/1"
git sparse-checkout add '/envs/0df444a/Theorems/' '/envs/0df444a/Definitions/' && mon --phase "checkout=1/1:done" --note "statements checked out" || mon --state failed --note "checkout failed"
