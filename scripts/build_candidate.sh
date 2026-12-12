#!/usr/bin/env bash
# Build the candidate that gets published, and refuse to produce one that carries anything private.
#
# The published repository is NOT this repository's history. It is a single orphan commit holding a
# cleaned snapshot of HEAD, so the candidate's sha has nothing to do with the sha it was built from.
# That is deliberate: the history here contains the working notes, and those are not published.
#
# This recipe used to live only in a document, which is how it came to say THIRTEEN while listing
# fifteen paths. It is in code now so that the next publish cannot drift from the last one.
#
#   scripts/build_candidate.sh                 # build, verify, print the sha
#   PUBLISH_DIR=/tmp/elsewhere scripts/build_candidate.sh
#
# It never pushes and never touches the network. scripts/publish.sh does the pushing, and it checks
# the candidate's sha against the one reported here before it does.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PUBLISH_DIR="${PUBLISH_DIR:-$HOME/rashikundli-publish}"
PYTHON_BIN="${PYTHON_BIN:-$REPO_DIR/.venv/bin/python}"
MESSAGE="${CANDIDATE_MESSAGE:-RashiKundli: Vedic astrology service (AGPL-3.0)}"

say() { printf '%s\n' "$*"; }
die() { printf '\nSTOP: %s\n' "$*" >&2; exit 1; }

cd "$REPO_DIR"

# ---- the source has to be a known point ------------------------------------------------------------
[ -z "$(git status --porcelain)" ] || die "the working tree has uncommitted changes.
       The candidate is built from HEAD, so anything uncommitted would be silently left out.
       Commit or stash first."
SOURCE_SHA="$(git rev-parse HEAD)"
say "building from   : $(git rev-parse --short HEAD) on $(git rev-parse --abbrev-ref HEAD)"

# ---- the list, from outside the tree ---------------------------------------------------------------
# A MISSING LIST IS A REFUSAL. If this read fails, nothing is built: a build that treats "no list"
# as "nothing to exclude" would publish every withheld document in the repository.
mapfile -t EXCLUDED < <("$PYTHON_BIN" "$REPO_DIR/scripts/publish_excludes.py" --names \
  | sed -n 's/^  //p') || die "could not read the exclusion list - nothing was built"
[ "${#EXCLUDED[@]}" -gt 0 ] || die "the exclusion list is empty - nothing was built"
say "excluded paths  : ${#EXCLUDED[@]}"

# ---- a clean extraction ----------------------------------------------------------------------------
case "$PUBLISH_DIR" in
  "$REPO_DIR"|"$REPO_DIR"/*) die "PUBLISH_DIR is inside the repository - refusing to build there" ;;
  "$HOME"|/) die "PUBLISH_DIR is $PUBLISH_DIR - refusing" ;;
esac
rm -rf "$PUBLISH_DIR"
mkdir -p "$PUBLISH_DIR"
git archive HEAD | tar -x -C "$PUBLISH_DIR"
EXTRACTED="$(find "$PUBLISH_DIR" -type f | wc -l)"
say "extracted       : $EXTRACTED files"

# ---- the removals ----------------------------------------------------------------------------------
# Counted, not named: this output goes into reports. A path that was already absent is not an error -
# the list covers documents that come and go - but the count makes the difference visible.
REMOVED_FILES=0
PRESENT=0
for path in "${EXCLUDED[@]}"; do
  target="$PUBLISH_DIR/$path"
  if [ -e "$target" ]; then
    PRESENT=$((PRESENT + 1))
    if [ -d "$target" ]; then
      REMOVED_FILES=$((REMOVED_FILES + $(find "$target" -type f | wc -l)))
    else
      REMOVED_FILES=$((REMOVED_FILES + 1))
    fi
    rm -rf "$target"
  fi
done
say "of those present: $PRESENT (holding $REMOVED_FILES file(s))"

# ---- did the removals work? ------------------------------------------------------------------------
LEFT=0
for path in "${EXCLUDED[@]}"; do
  [ -e "$PUBLISH_DIR/$path" ] && LEFT=$((LEFT + 1))
done
[ "$LEFT" -eq 0 ] || die "$LEFT excluded path(s) are still in the candidate - nothing was committed"

# ---- and the other way private data travels --------------------------------------------------------
# An .env that should never have been committed, a database, a customer's PDF, a token file. The
# three sample reports under app/static are site assets and are served to anybody who visits.
SUSPECT="$(cd "$PUBLISH_DIR" && find . -type f \
  \( -name '.env' -o -name '.env.*' ! -name '.env.example' ! -name '.env.sample' \
     -o -name '*.db' -o -name '*.sqlite' -o -name '*.sqlite3' \
     -o \( -name '*.pdf' ! -path './app/static/*' \) \
     -o -path './var/*' -o -path './pdfs/*' \) | wc -l)"
[ "$SUSPECT" -eq 0 ] || die "$SUSPECT file(s) that must not be published are in the candidate.
       Nothing was committed. Run the same find yourself to see which."

# ---- the private-names check -----------------------------------------------------------------------
say ""
say "checking for private names ..."
"$PYTHON_BIN" "$REPO_DIR/scripts/check_private_names.py" "$PUBLISH_DIR" ${PRIVATE_NAMES_OPTOUT:-} \
  || die "the private-names check refused the candidate - nothing was committed"

# ---- one orphan commit -----------------------------------------------------------------------------
cd "$PUBLISH_DIR"
rm -rf .git
git init -q
git add -A
git -c user.name="RashiKundli" -c user.email="noreply@rashikundli.com" commit -q -m "$MESSAGE"
COMMITTED="$(git ls-files | wc -l)"
CANDIDATE_SHA="$(git rev-parse HEAD)"

say ""
say "committed       : $COMMITTED files"
say "candidate sha   : $CANDIDATE_SHA"
say "built from      : $SOURCE_SHA"
say ""
say "Nothing has been pushed. scripts/publish.sh does that, and it needs this sha and a lease."
