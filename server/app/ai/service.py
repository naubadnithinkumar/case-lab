import logging

from pydantic import ValidationError

from ..catalog import Catalog
from ..llm.base import LLMProvider, extract_json
from .plan import CasePlan
from .prompts import repair_message, system_prompt
from .validation import format_validation_error, validate_plan

log = logging.getLogger("caselab.ai")
MAX_ATTEMPTS = 4
MAX_OUTPUT_CHARS = 60_000


class PlanRefused(Exception):
    """The model declined because the request is not a fictional crime-scene plot."""


class PlanInvalid(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("The AI could not produce a valid plan")
        self.errors = errors


def autofix(plan: CasePlan) -> CasePlan:
    """Repair mechanical slips that follow from facts the model already stated, without inventing story.

    - required proof never includes a red herring; if that leaves fewer than two, top up from the clues that
      implicate the culprit or contradict their statement.
    - an innocent whose statement is confirmed by a clue is ruled out by the step that cites that clue.
    """
    clues = {p.key: p for s in plan.scenes for p in s.props if p.role == "clue"}
    suspects = {s.key: s for s in plan.suspects}
    culprit = plan.solution_suspect_key
    if culprit not in suspects:
        return plan

    required = [k for k in plan.required_proof_keys if k in clues and clues[k].points_to in (None, culprit)]
    if len(required) < 2:
        pool = [k for k, p in clues.items() if p.points_to == culprit]
        alibi = suspects[culprit].alibi_clue_key
        if alibi in clues and alibi not in pool:
            pool.append(alibi)
        for k in pool:
            if k not in required and len(required) < 3:
                required.append(k)
    if len(required) < len(clues):
        plan.required_proof_keys = required

    ruled_out = {k for step in plan.deduction_steps for k in step.rules_out}
    for key, suspect in suspects.items():
        if key == culprit or key in ruled_out or not suspect.statement_holds or suspect.alibi_clue_key not in clues:
            continue
        step = next((s for s in plan.deduction_steps if suspect.alibi_clue_key in s.clue_keys), None)
        if step is not None and len(step.rules_out) < 4:
            step.rules_out.append(key)
    return plan


async def generate_plan(llm: LLMProvider, catalog: Catalog, user_message: str) -> CasePlan:
    """Call the model, validate against the catalog, and retry with the errors fed back."""
    system = system_prompt(catalog)
    message, errors = user_message, []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw = (await llm.complete(system, message))[:MAX_OUTPUT_CHARS]
        try:
            data = extract_json(raw)
        except ValueError:
            errors = ["The response was not a single JSON object"]
        else:
            if isinstance(data.get("refusal"), str):
                raise PlanRefused(data["refusal"][:200])
            try:
                plan = CasePlan.model_validate(data)
            except ValidationError as exc:
                errors = format_validation_error(exc)
            else:
                plan = autofix(plan)
                errors = validate_plan(plan, catalog)
                if not errors:
                    return plan
        log.info("plan attempt %d rejected (%d problems)", attempt, len(errors))
        message = repair_message(user_message, raw, errors)
    raise PlanInvalid(errors)
