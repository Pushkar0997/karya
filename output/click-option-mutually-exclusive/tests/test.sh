#!/bin/bash
set -u

mkdir -p /logs/verifier
cd /app

cp "/tests/test_feature_mutually_exclusive.py" "/app/tests/test_feature_mutually_exclusive.py"

# 1. Regression check (pass_to_pass): any failure forces reward = 0.0
python -m pytest tests/test_options.py tests/test_commands.py tests/test_basic.py -q --tb=short
REG_EXIT=$?
if [ "$REG_EXIT" -ne 0 ]; then
    echo "0.0" > /logs/verifier/reward.txt
    exit 0
fi

# 2. Feature check (fail_to_pass): compute fractional reward from JUnit XML
python -m pytest "tests/test_feature_mutually_exclusive.py" --junitxml=/tmp/feature_results.xml -q --tb=short || true

python - <<'__KARYA_SCORE__'
import xml.etree.ElementTree as ET
from pathlib import Path

xml_path = Path("/tmp/feature_results.xml")
reward_path = Path("/logs/verifier/reward.txt")
if not xml_path.is_file():
    reward_path.write_text("0.0\n", encoding="utf-8")
else:
    root = ET.parse(xml_path).getroot()
    suite = root.find("testsuite") if root.tag == "testsuites" else root
    total = int(suite.attrib.get("tests", "0"))
    failures = int(suite.attrib.get("failures", "0"))
    errors = int(suite.attrib.get("errors", "0"))
    skipped = int(suite.attrib.get("skipped", "0"))
    passed = max(0, total - failures - errors - skipped)
    reward = (passed / total) if total > 0 else 0.0
    reward_path.write_text(f"{reward:.4f}\n", encoding="utf-8")
__KARYA_SCORE__
