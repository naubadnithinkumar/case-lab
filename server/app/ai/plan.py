"""The structured plan an LLM is allowed to return. It is untrusted input: every field is
sanitised and bounded, and ids are checked against the catalog before anything is built."""

import re
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator

_TAGS = re.compile(r"<[^>]*>")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean(value: Any) -> Any:
    """Strip control characters and markup. Output is plain text only."""
    if not isinstance(value, str):
        return value
    value = _CONTROL.sub("", _TAGS.sub("", value))
    return re.sub(r"[ \t]+", " ", value).strip()


def text(max_length: int, min_length: int = 0):
    return Annotated[str, BeforeValidator(clean), StringConstraints(max_length=max_length, min_length=min_length)]


def clean_key(value: Any) -> Any:
    """Models vary key casing and spacing ('Rajeev Kumar'); fold to the lowercase key alphabet."""
    if not isinstance(value, str):
        return value
    return re.sub(r"[^a-z0-9_-]", "", re.sub(r"\s+", "_", value.strip().lower()))


Key = Annotated[str, BeforeValidator(clean_key), StringConstraints(pattern=r"^[a-z0-9_-]{1,24}$")]
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_LOOSE_TIME = re.compile(r"(\d{1,2})(?::(\d{2}))?(?::\d{2})?\s*([ap]\.?m\.?)?", re.I)


def clean_time(value: Any) -> Any:
    """Accept '9:30 PM', 'Saturday 21:30:00' or '9:05' and return HH:MM; leave anything else for validation to reject."""
    if not isinstance(value, str):
        return value
    m = next((m for m in _LOOSE_TIME.finditer(value) if m.group(2) or m.group(3)), None)
    if not m:
        return value
    hour, minute, meridiem = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if meridiem:
        if not 1 <= hour <= 12:
            return value
        hour = hour % 12 + (12 if meridiem.startswith("p") else 0)
    return f"{hour:02d}:{minute:02d}" if hour < 24 and minute < 60 else value


_NULLISH = {"null", "none", "n/a", "na", ""}
_OPTIONAL_REFS = ("slot_id", "requires_key", "points_to", "alibi_clue_key")


class PlanModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def _nullish_refs(cls, data: Any) -> Any:
        """Models often write the string \"null\" instead of JSON null for an empty reference."""
        if isinstance(data, dict):
            for name in _OPTIONAL_REFS:
                value = data.get(name)
                if isinstance(value, str) and value.strip().lower() in _NULLISH:
                    data = {**data, name: None}
        return data


class PlanChange(PlanModel):
    what: text(200, 1)
    why: text(300)


class PlanProp(PlanModel):
    key: Key
    asset_id: Annotated[str, StringConstraints(max_length=60)]
    slot_id: Annotated[str, StringConstraints(max_length=12)] | None = None
    role: Literal["clue", "decoration"]
    description: text(240, 1)
    clue_title: text(80) = ""
    clue_detail: text(400) = ""
    time: Annotated[str, BeforeValidator(clean_time), StringConstraints(max_length=8)] = ""
    requires_key: Key | None = None
    # Suspect this clue appears to implicate (None = neutral). An innocent suspect here makes it a red herring.
    points_to: Key | None = None


class PlanScene(PlanModel):
    scene_id: Annotated[str, StringConstraints(max_length=60)]
    subtitle: text(80) = ""
    narrative: text(400) = ""
    props: list[PlanProp] = Field(min_length=1, max_length=9)


class PlanSuspect(PlanModel):
    key: Key
    name: text(60, 1)
    role: text(60, 1)
    statement: text(300, 1)
    # New puzzle fields default so drafts stored before they existed still load; validate_plan enforces them.
    motive: text(200) = ""
    alibi_clue_key: Key | None = None  # the clue that tests this suspect's statement
    statement_holds: bool = True  # False = that clue contradicts the statement


class DeductionStep(PlanModel):
    reasoning: text(300, 1)
    clue_keys: list[Key] = Field(min_length=1, max_length=4)
    rules_out: list[Key] = Field(default_factory=list, max_length=4)


class CasePlan(PlanModel):
    title: text(80, 1)
    logline: text(200, 1)
    adapted_plot: text(1500, 1)
    location: text(80, 1)
    difficulty: Literal["Easy", "Moderate", "Hard"] = "Moderate"
    duration: text(20) = "15–20 min"
    changes: list[PlanChange] = Field(default_factory=list, max_length=8)
    scenes: list[PlanScene] = Field(min_length=1, max_length=4)
    suspects: list[PlanSuspect] = Field(min_length=2, max_length=5)
    solution_suspect_key: Key
    solution_explanation: text(800, 1)
    deduction_steps: list[DeductionStep] = Field(default_factory=list, max_length=6)
    required_proof_keys: list[Key] = Field(min_length=1, max_length=5)

    @model_validator(mode="before")
    @classmethod
    def _drop_empty_steps(cls, data: Any) -> Any:
        """A deduction step that cites no clue is noise; drop it rather than fail the whole plan."""
        if isinstance(data, dict) and isinstance(data.get("deduction_steps"), list):
            steps = [s for s in data["deduction_steps"] if not (isinstance(s, dict) and not s.get("clue_keys"))]
            culprit = clean_key(data.get("solution_suspect_key"))
            for step in steps:
                if isinstance(step, dict) and isinstance(step.get("rules_out"), list):
                    step["rules_out"] = [k for k in step["rules_out"] if clean_key(k) != culprit]
            data = {**data, "deduction_steps": steps}
        return data
