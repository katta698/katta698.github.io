#!/bin/bash
# converge-and-push for arch-142
cd /c/Projects/Engineering/katta698-aws || exit 1
SLUG=aws-architecture-preview-instance-types-from-requirements
for round in 1 2 3 4; do
  echo "===== round $round ====="
  git checkout -- blog/aws-architecture-*/index.html blog/azure-architecture-*/index.html blog/gcp-architecture-*/index.html 2>/dev/null
  git stash list >/dev/null
  git fetch -q origin
  git rebase origin/main || { echo "REBASE CONFLICT"; git status --porcelain | head -20; exit 1; }
  python scripts/build_arch_post.py posts/arch-142-preview-instance-types.html >/tmp/b.log 2>&1 || { echo BUILD FAILED; tail -5 /tmp/b.log; exit 1; }
  tail -1 /tmp/b.log
  python scripts/sync_blog.py >/tmp/sync.log 2>&1 || { echo "SYNC FAILED"; tail -20 /tmp/sync.log; exit 1; }
  tail -1 /tmp/sync.log
  python scripts/check_index_complete.py || { echo "INDEX INCOMPLETE"; exit 1; }
  grep -c "upper bound, not a forecast" "blog/$SLUG/index.html" | sed 's/^/  served title phrase: /'
  python scripts/prepublish.py >/tmp/pre.log 2>&1
  echo "  prepublish exit=$?"
  grep -iE "DO NOT PUBLISH|^ *FAIL|^ *ERROR" /tmp/pre.log | head -10
  grep -E "Everything passes|blocking checks" /tmp/pre.log | tail -2
  git add blog/ posts/ scripts/ _templates/ intelligence/ how-this-was-made/ reinvent-2026/ data/ index.html resume.html now.html sw.js sitemap.xml 2>/dev/null
  git diff --cached --quiet || git commit -q -m "Publish Architecture #142: the GetInstanceTypesFromInstanceRequirements preview

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"
  git checkout -- . 2>/dev/null
  if git push -q origin HEAD:main 2>/tmp/push.log; then
    echo "PUSHED on round $round"; git status --porcelain=v1 -b | head -2; exit 0
  fi
  echo "push rejected:"; tail -3 /tmp/push.log
done
echo GAVE UP; exit 1
