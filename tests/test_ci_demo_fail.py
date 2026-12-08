"""Deliberately failing test skipped by default for CI failure demonstration.

To demonstrate a failing CI run without changing production code:
1. Run locally: DEMO_CI_FAIL=1 pytest
2. Or temporarily pass env DEMO_CI_FAIL=1 in GitHub Actions workflow.
"""

import os

import pytest


@pytest.mark.skipif(
    os.environ.get("DEMO_CI_FAIL") != "1",
    reason="Deliberate CI demo failure test (skipped by default; set DEMO_CI_FAIL=1 to run).",
)
def test_deliberate_ci_failure_demo():
    expected_balance = 1000.0
    actual_balance = 500.0
    assert actual_balance == expected_balance, (
        "Deliberate assertion failure for CI pipeline demonstration."
    )
