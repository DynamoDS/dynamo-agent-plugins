#!/bin/bash
# Validates skill directories under plugins/*/skills/ changed in a pull request.
#
# Usage: validate_skills.sh [base-ref]
#   base-ref  Base branch name to diff against (e.g. "master"). When omitted,
#             or when no changed skills can be determined, all skills are validated.
#
# Exit codes:
#   0  All validated skills passed.
#   1  One or more skills failed validation.

# -e is intentionally omitted: all error paths are handled explicitly,
# so abort-on-error would conflict with the || FAILED=1 accumulator pattern.
set -uo pipefail

BASE_REF="${1:-}"

# Changed skill dirs as "plugins/<plugin>/skills/<skill>", one per line.
changed_skills=()
if [ -n "$BASE_REF" ]; then
  mapfile -t changed_skills < <(git diff --name-only "origin/${BASE_REF}...HEAD" -- 'plugins/*/skills/' \
    2>/dev/null \
    | cut -d'/' -f1-4 \
    | sort -u \
    | grep -v '^$')
fi

if [ "${#changed_skills[@]}" -eq 0 ]; then
  echo "Could not determine changed skills from git diff; validating all skills."
  mapfile -t changed_skills < <(find plugins -mindepth 3 -maxdepth 3 -type d -path 'plugins/*/skills/*' | sort -u)
fi

if [ "${#changed_skills[@]}" -eq 0 ]; then
  echo "No skill directories found, skipping validation."
  exit 0
fi

FAILED=0
for skill in "${changed_skills[@]}"; do
  # Skip skills whose directories were deleted in this PR.
  if [ ! -d "$skill" ]; then
    echo "Skipping deleted skill: $skill"
    continue
  fi

  skill_output=$(skill-validator check --strict --emit-annotations -o markdown "$skill/" 2>&1) || FAILED=1
  echo "$skill_output"
  echo "$skill_output" | grep -v '^::' >> "${GITHUB_STEP_SUMMARY:-/dev/null}"
done

if [ $FAILED -ne 0 ]; then
  echo ""
  echo "Skill validation failed!"
  echo "See the Job Summary for detailed validation results:"
  echo "  https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
fi

exit $FAILED
