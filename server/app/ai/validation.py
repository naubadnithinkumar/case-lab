from pydantic import ValidationError

from ..catalog import Catalog
from .plan import TIME_RE, CasePlan

MAX_CLUES = 12
MIN_CLUES = 4


def format_validation_error(error: ValidationError) -> list[str]:
    return [f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in error.errors()[:12]]


def _puzzle_errors(plan: CasePlan, props: dict, clue_keys: set[str]) -> list[str]:
    """Checks that the case is a deduction, not a pointer: clues must clear the innocent suspects,
    contradict the culprit and (above Easy) include a red herring."""
    errors: list[str] = []
    suspects = {s.key: s for s in plan.suspects}
    culprit = plan.solution_suspect_key
    if culprit not in suspects:
        return errors  # already reported
    innocents = [k for k in suspects if k != culprit]

    for s in plan.suspects:
        if len(s.motive) < 5:
            errors.append(f"suspect '{s.key}' needs a motive")
        if s.alibi_clue_key is not None and s.alibi_clue_key not in clue_keys:
            errors.append(f"suspect '{s.key}': alibi_clue_key '{s.alibi_clue_key}' is not a clue prop key")
    for key in clue_keys:
        target = props[key].points_to
        if target is not None and target not in suspects:
            errors.append(f"clue '{key}': points_to '{target}' is not a suspect key")

    culprit_clues = [k for k in clue_keys if props[k].points_to == culprit]
    red_herrings = [k for k in clue_keys if props[k].points_to not in (None, culprit)]
    if len(culprit_clues) < 2:
        errors.append("at least two clues must have points_to set to the culprit's key")
    if plan.difficulty != "Easy" and not red_herrings:
        errors.append(
            "Moderate and Hard cases need a red herring: a clue whose points_to is an innocent suspect's key"
        )

    if suspects[culprit].alibi_clue_key is None or suspects[culprit].statement_holds:
        errors.append(
            "a clue must contradict the culprit's statement: set the culprit's alibi_clue_key and statement_holds=false"
        )
    if not any(suspects[k].alibi_clue_key and suspects[k].statement_holds for k in innocents):
        errors.append(
            "at least one innocent suspect's statement must be confirmed by a clue: set alibi_clue_key and statement_holds=true"
        )

    required = plan.required_proof_keys
    if len(required) < 2:
        errors.append("required_proof_keys needs at least two clue keys")
    if len(required) >= len(clue_keys):
        errors.append("required_proof_keys must not include every clue; leave some clues as optional context")
    for key in required:
        if key in props and props[key].points_to not in (None, culprit):
            errors.append(f"required_proof_keys contains '{key}', a red herring that implicates an innocent suspect")

    steps = plan.deduction_steps
    if len(steps) < 2:
        errors.append("deduction_steps needs at least two ordered steps")
    cited: set[str] = set()
    ruled_out: set[str] = set()
    for i, step in enumerate(steps):
        for key in step.clue_keys:
            if key not in clue_keys:
                errors.append(f"deduction_steps[{i}].clue_keys '{key}' is not a clue prop key")
        for key in step.rules_out:
            if key not in suspects:
                errors.append(f"deduction_steps[{i}].rules_out '{key}' is not a suspect key")
            elif key == culprit:
                errors.append(f"deduction_steps[{i}].rules_out must not contain the culprit")
        cited.update(step.clue_keys)
        ruled_out.update(step.rules_out)
    if steps:
        for key in innocents:
            if key not in ruled_out:
                errors.append(f"no deduction step rules out the innocent suspect '{key}'")
        for key in required:
            if key not in cited:
                errors.append(f"required proof clue '{key}' is not cited by any deduction step")
    return errors


def validate_plan(plan: CasePlan, catalog: Catalog) -> list[str]:
    """Semantic checks against the catalog. Returns human-readable problems (empty = valid)."""
    errors: list[str] = []
    seen_scenes: set[str] = set()
    props = {}
    total_clues = 0

    for i, scene in enumerate(plan.scenes):
        where = f"scenes[{i}]"
        if scene.scene_id not in catalog.scenes:
            errors.append(f"{where}.scene_id '{scene.scene_id}' is not in the scene catalog")
            continue
        if scene.scene_id in seen_scenes:
            errors.append(f"{where}.scene_id '{scene.scene_id}' is used twice")
        seen_scenes.add(scene.scene_id)
        slots = {s["id"] for s in catalog.scenes[scene.scene_id]["slots"]}
        if len(scene.props) > len(slots):
            errors.append(f"{where} has {len(scene.props)} props but the scene only has {len(slots)} slots")
        used_slots: set[str] = set()
        clues_here = 0
        for j, prop in enumerate(scene.props):
            pw = f"{where}.props[{j}]"
            if prop.key in props:
                errors.append(f"{pw}.key '{prop.key}' is not unique")
            props[prop.key] = prop
            asset = catalog.props.get(prop.asset_id)
            if asset is None:
                errors.append(f"{pw}.asset_id '{prop.asset_id}' is not in the prop catalog")
                continue
            if prop.slot_id is not None:
                if prop.slot_id not in slots:
                    errors.append(f"{pw}.slot_id '{prop.slot_id}' does not exist in scene '{scene.scene_id}'")
                elif prop.slot_id in used_slots:
                    errors.append(f"{pw}.slot_id '{prop.slot_id}' is used by another prop in this scene")
                used_slots.add(prop.slot_id)
            if prop.role == "clue":
                clues_here += 1
                if asset["role"] != "clue":
                    errors.append(f"{pw}: '{prop.asset_id}' is decoration only and cannot be a clue")
                if not prop.clue_title or not prop.clue_detail:
                    errors.append(f"{pw}: clue props need clue_title and clue_detail")
                if not TIME_RE.match(prop.time):
                    errors.append(f"{pw}.time must be HH:MM (24 hour)")
        total_clues += clues_here
        if clues_here == 0:
            errors.append(f"{where} needs at least one clue prop")

    if total_clues < MIN_CLUES:
        errors.append(f"The case needs at least {MIN_CLUES} clues in total (found {total_clues})")
    if total_clues > MAX_CLUES:
        errors.append(f"The case has {total_clues} clues; the maximum is {MAX_CLUES}")

    clue_keys = {k for k, p in props.items() if p.role == "clue"}
    for key, prop in props.items():
        if prop.requires_key is not None:
            if prop.role != "clue":
                errors.append(f"prop '{key}': only clues can have requires_key")
            elif prop.requires_key not in clue_keys:
                errors.append(f"prop '{key}': requires_key '{prop.requires_key}' is not a clue prop key")
    for key in clue_keys:
        seen, nxt = {key}, props[key].requires_key
        while nxt:
            if nxt in seen:
                errors.append(f"prop '{key}' has a circular requires_key chain")
                break
            seen.add(nxt)
            nxt = props[nxt].requires_key if nxt in props else None

    suspect_keys = [s.key for s in plan.suspects]
    if len(set(suspect_keys)) != len(suspect_keys):
        errors.append("suspect keys must be unique")
    if plan.solution_suspect_key not in suspect_keys:
        errors.append(f"solution_suspect_key '{plan.solution_suspect_key}' is not a suspect key")
    for key in plan.required_proof_keys:
        if key not in clue_keys:
            errors.append(f"required_proof_keys contains '{key}' which is not a clue prop key")
    if len(set(plan.required_proof_keys)) != len(plan.required_proof_keys):
        errors.append("required_proof_keys must be unique")
    errors.extend(_puzzle_errors(plan, props, clue_keys))
    return list(dict.fromkeys(errors))
