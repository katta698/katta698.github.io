#!/usr/bin/env bash
# Only run in the disposable Actions checkout, after the daily source fetches.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true ]] || exit 2
inputs=(intelligence/gcp-history.json intelligence/status/regions.json)
patch=$(mktemp)
trap 'rm -f "$patch"' EXIT
git diff --binary HEAD -- "${inputs[@]}" > "$patch"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

# Start each attempt from a clean worktree so an hourly push never leaves
# conflict markers in the files used by the freshness check.
for attempt in 1 2 3; do
  git fetch origin main
  work=$(mktemp -d)
  git worktree add --quiet --detach "$work" FETCH_HEAD
  (
    cd "$work"
    if [[ -s "$patch" ]]; then
      git apply "$patch"
    fi
    python scripts/fetch_status.py
    python scripts/fetch_postmortems.py || echo "::warning::Keeping previous postmortems"
    python scripts/build_status_page.py
    python scripts/build_clouds_page.py
    git add intelligence/
    if ! git diff --cached --quiet; then
      git commit -m "Cloud status: daily backstop refresh"
    fi
  )
  if git -C "$work" push origin HEAD:main; then
    echo "STATUS_CHECK_DIR=$work" >> "$GITHUB_ENV"
    exit 0
  fi
  git worktree remove "$work"
  sleep $((attempt * 5))
done
echo "::error::Could not publish the backstop after three attempts."
exit 1
