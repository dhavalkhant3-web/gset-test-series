#!/usr/bin/env bash
# Runs every question-bank check that needs no network access.
set -uo pipefail
cd "$(dirname "$0")/.."
status=0
for check in \
  tool/validate_questions.py tool/validate_all_banks.py tool/validate_syllabus_mapping.py \
  tool/audit_combined_subject_banks.py tools/validate_chemical_sciences.py \
  tools/validate_physical_sciences.py tools/validate_indian_knowledge_system.py \
  tools/validate_performing_arts.py tools/validate_public_administration.py tools/validate_visual_art.py; do
  if out=$(python3 "$check" 2>&1); then
    echo "PASS $check"
  else
    echo "FAIL $check"; echo "$out" | tail -40; status=1
  fi
done
exit $status
