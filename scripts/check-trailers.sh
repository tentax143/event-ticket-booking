#!/usr/bin/env bash
# Checks that every commit ends the way the brief asks for AI-assisted work:
# the message body, two empty lines, then the co-author trailer.
#
# Usage: scripts/check-trailers.sh [revision-range]   (default: every commit reachable from HEAD)
# Run it before every push. Exits non-zero and lists the offending commits if any fail.
set -euo pipefail

readonly TRAILER='Co-authored-by: Claude <AI@users.noreply.github.com>'
range="${1:-HEAD}"
failures=0

for sha in $(git rev-list "$range"); do
  # Command substitution strips trailing newlines, so the message must end with the trailer itself.
  message="$(git log -1 --format=%B "$sha")"
  if [[ "$message" != *$'\n\n\n'"$TRAILER" || "$message" == *$'\n\n\n\n'"$TRAILER" ]]; then
    echo "missing or malformed trailer: $(git log -1 --format='%h %s' "$sha")" >&2
    failures=$((failures + 1))
  fi
done

if ((failures > 0)); then
  echo "$failures commit(s) do not end with two empty lines and '$TRAILER'." >&2
  exit 1
fi
echo "All commits in '$range' end with the AI co-author trailer."
