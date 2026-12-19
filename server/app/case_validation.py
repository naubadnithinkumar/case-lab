"""Python port of `caseIssues` from src/scene-model.ts. Keep messages identical; the shared
fixtures in tests/fixtures/case-issues.json are run by both test suites."""

from typing import Any


def _get(obj: Any, key: str, default: Any = None) -> Any:
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def _behavior(o: Any) -> str:
    return _get(o, "behavior") or "clue"


def _is_clue(o: Any) -> bool:
    return _behavior(o) == "clue" and not _get(o, "hidden")


def case_issues(case: Any) -> list[str]:
    scenes = _get(case, "scenes", []) or []
    suspects = _get(case, "suspects", []) or []
    all_evidence = [_get(o, "evidence") for s in scenes for o in _get(s, "objects", []) if _is_clue(o)]
    ids = {_get(e, "id") for e in all_evidence}
    scene_ids = {_get(s, "id") for s in scenes}
    issues: list[str] = []

    if not (_get(case, "title", "") or "").strip():
        issues.append("Give the case a title.")
    if not scenes:
        issues.append("Add a location.")
    if not ids:
        issues.append("Add at least one visible evidence clue.")
    if not any(_get(s, "id") == _get(case, "solution") for s in suspects):
        issues.append("Choose a responsible person in Solution.")
    for proof in _get(case, "requiredProof", None) or []:
        if proof not in ids:
            issues.append("A required solution clue is hidden, removed or no longer interactive.")

    clues = [o for s in scenes for o in _get(s, "objects", []) if _is_clue(o)]
    for s in scenes:
        for o in [o for o in _get(s, "objects", []) if not _get(o, "hidden")]:
            sname, oname = _get(s, "name"), _get(o, "name")
            dest = _get(o, "destination")
            if _behavior(o) == "exit" and (not dest or dest not in scene_ids or dest == _get(s, "id")):
                issues.append(f"{sname}: {oname} needs a different destination.")
            if _is_clue(o) and _get(o, "locked") and not (_get(o, "password", "") or "").strip():
                issues.append(f"{sname}: {oname} needs a password.")
            requires = _get(o, "requires")
            if _is_clue(o) and requires and requires not in ids:
                issues.append(f"{sname}: {oname} requires an unavailable clue.")
            if _is_clue(o) and requires:
                visited = {_get(_get(o, "evidence"), "id")}
                nxt = requires
                while nxt:
                    if nxt in visited:
                        issues.append(f"{sname}: {oname} has circular evidence requirements.")
                        break
                    visited.add(nxt)
                    nxt = next((_get(v, "requires") for v in clues if _get(_get(v, "evidence"), "id") == nxt), None)
    return list(dict.fromkeys(issues))
