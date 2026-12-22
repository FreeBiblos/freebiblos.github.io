#!/usr/bin/env bash
# Gets a release ready to publish. Pushes nothing.
#
#   bash tools/publish.sh [commit]      (without one: the branch this folder is on)
#
# GitHub Pages serves everything on the live branch, and the repository is public. So what goes there is the site
# only: this makes the branch "publish", one commit on top of the live version, holding the commit's own files without
# docs/ (builders' notes) and android/ (the Play apps' projects and store texts), which stay on this PC's branches.
# It prints the push that publishes, and the one that goes back.
set -euo pipefail
cd "$(dirname "$0")/.."
LIVE=claude/sweet-cerf-nr0tgl
FROM=$(git rev-parse --verify "${1:-HEAD}^{commit}")
git fetch -q origin "$LIVE"
WAS=$(git rev-parse "origin/$LIVE")

if git cat-file -e "$FROM:.well-known/assetlinks.json" 2>/dev/null && git show "$FROM:.well-known/assetlinks.json" | grep -q PLACEHOLDER; then
  echo "Stopped: .well-known/assetlinks.json still has placeholders (android/assetlinks.mjs)." >&2; exit 1
fi

# the release's files, in an index of their own, so this folder is not touched
export GIT_INDEX_FILE="$(git rev-parse --git-dir)/publish-index"
git read-tree "$FROM"
git rm -r -q --cached --ignore-unmatch docs android
TREE=$(git write-tree)
unset GIT_INDEX_FILE
if [ "$TREE" = "$(git rev-parse "$WAS^{tree}")" ]; then echo "The live version is this one already."; exit 0; fi

: "${GIT_AUTHOR_NAME:=Claude}" "${GIT_AUTHOR_EMAIL:=noreply@anthropic.com}"
export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
NEW=$(git commit-tree "$TREE" -p "$WAS" -m "Release $(git log -1 --format=%cs "$FROM") (${FROM:0:7})" \
  -m "Co-Authored-By: Claude Code <noreply@anthropic.com>")
BACK=$(git commit-tree "$WAS^{tree}" -p "$NEW" -m "Back to the version before (${WAS:0:7})" \
  -m "Co-Authored-By: Claude Code <noreply@anthropic.com>")
git branch -f publish "$NEW" >/dev/null
git branch -f publish-back "$BACK" >/dev/null

echo "Live now:   ${WAS:0:7}"
echo "To publish: ${NEW:0:7}  (branch publish), $(git diff --shortstat "$WAS" "$NEW")"
echo
echo "  publish:  git push origin publish:$LIVE"
echo "  go back:  git push origin publish-back:$LIVE"
