import json
from pathlib import Path

import pytest

from app.case_validation import case_issues

FIXTURES = json.loads((Path(__file__).parents[2] / "tests" / "fixtures" / "case-issues.json").read_text())


@pytest.mark.parametrize("fixture", FIXTURES, ids=[f["name"] for f in FIXTURES])
def test_case_issues_matches_shared_fixture(fixture):
    assert case_issues(fixture["case"]) == fixture["issues"]
