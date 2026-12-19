import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from pydantic import BaseModel, Field, StringConstraints

from ..ai import limits
from ..ai.builder import build_case
from ..ai.plan import CasePlan, clean
from ..ai.prompts import create_message, revise_message
from ..ai.service import PlanInvalid, PlanRefused, generate_plan
from ..auth import CurrentUser, current_user, verified_user
from ..case_validation import case_issues
from ..cases_service import create_case, enforce_size, ensure_capacity, now_iso, to_public
from ..catalog import Catalog, get_catalog
from ..config import Settings, get_settings
from ..db import get_db
from ..llm.base import LLMAuthError, LLMError, LLMModelError, LLMQuotaError
from ..llm.registry import (
    LLMChoice,
    default_available,
    default_model_label,
    get_llm_choice,
    make_byo_provider,
    read_byo,
)
from .me import upsert_user

log = logging.getLogger("caselab.ai")
router = APIRouter(prefix="/ai", tags=["ai"])
MAX_REVISIONS = 5


class DraftRequest(BaseModel):
    prompt: Annotated[str, StringConstraints(min_length=1, max_length=4000)]
    difficulty: Literal["Easy", "Moderate", "Hard"] | None = None
    scene_count: int | None = Field(default=None, ge=1, le=4)


class ReviseRequest(BaseModel):
    feedback: Annotated[str, StringConstraints(min_length=1, max_length=1000)]


def _text_input(value: str, min_length: int, max_length: int, label: str) -> str:
    # Remove markup so user text can never close the <plot>/<feedback> delimiters in the prompt.
    value = clean(value).replace("<", "").replace(">", "")
    if not min_length <= len(value) <= max_length:
        raise HTTPException(
            422, f"{label} must be between {min_length} and {max_length} characters."
        )
    return value


def _draft_out(doc: dict, catalog: Catalog) -> dict:
    plan = CasePlan.model_validate(doc["plan"])
    return {
        "id": doc["_id"],
        "status": doc["status"],
        "prompt": doc["prompt"],
        "plan": doc["plan"],
        "preview": build_case(plan, catalog),
        "revisions": doc.get("revisions", 0),
        "caseId": doc.get("caseId"),
        "expiresAt": doc["expiresAt"].isoformat() if doc.get("expiresAt") else None,
    }


async def _run_llm(db, user: CurrentUser, settings: Settings, choice: LLMChoice, catalog: Catalog, message: str) -> CasePlan:
    byo = choice.byo
    await limits.consume(db, user.uid, settings, byo=byo)
    try:
        return await generate_plan(choice.provider, catalog, message)
    except LLMError as exc:
        if not byo:
            await limits.refund(db, user.uid)
        log.warning("LLM provider error for user %s (own key=%s): %s", user.uid, byo, exc)
        if byo and isinstance(exc, LLMAuthError):
            raise HTTPException(400, "OpenAI rejected your API key. Check it in AI settings and try again.") from exc
        if byo and isinstance(exc, LLMModelError):
            raise HTTPException(400, f"Your API key can't use the model '{choice.model}'. Pick another model.") from exc
        if byo and isinstance(exc, LLMQuotaError):
            raise HTTPException(400, "Your OpenAI account has no remaining credit.") from exc
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "The AI service is unavailable. Please try again.") from exc
    except PlanRefused as exc:
        raise HTTPException(422, str(exc) or "That request can't be turned into a case.") from exc
    except PlanInvalid as exc:
        log.info("plan rejected for user %s: %s", user.uid, exc.errors[:5])
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "The AI could not produce a consistent case from the available scenes and props. Try rephrasing."
        ) from exc


async def _own_draft(db, draft_id: str, user: CurrentUser) -> dict:
    doc = await db.case_drafts.find_one({"_id": draft_id, "ownerUid": user.uid})
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Draft not found or expired")
    return doc


@router.get("/quota")
async def quota(user: CurrentUser = Depends(current_user), db=Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    return {
        **await limits.usage(db, user.uid, settings),
        "defaultModel": default_model_label(settings),
        "defaultAvailable": default_available(settings),
    }


@router.post("/llm-check")
async def llm_check(
    user: CurrentUser = Depends(current_user),
    settings: Settings = Depends(get_settings),
    x_llm_key: str | None = Header(default=None),
    x_llm_model: str | None = Header(default=None),
) -> dict:
    """Verify a user-supplied key and model without generating anything."""
    byo = read_byo(x_llm_key, x_llm_model, settings)
    if byo is None:
        raise HTTPException(422, "Enter an API key first.")
    limits.limiter.check("check:" + user.uid, 10)
    provider = make_byo_provider(byo[0], byo[1], settings.llm_timeout_seconds)
    try:
        await provider.check()
    except LLMAuthError as exc:
        raise HTTPException(400, "OpenAI rejected this API key or it lacks permission.") from exc
    except LLMModelError as exc:
        raise HTTPException(400, f"This key can't use the model '{byo[1]}'.") from exc
    except LLMQuotaError as exc:
        raise HTTPException(400, "This OpenAI account has no remaining credit.") from exc
    except LLMError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Could not reach OpenAI. Try again.") from exc
    finally:
        await provider.aclose()
    return {"ok": True, "model": byo[1]}


@router.post("/case-drafts", status_code=status.HTTP_201_CREATED)
async def create_draft(
    body: DraftRequest,
    user: CurrentUser = Depends(verified_user),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings),
    choice: LLMChoice = Depends(get_llm_choice),
    catalog: Catalog = Depends(get_catalog),
) -> dict:
    prompt = _text_input(body.prompt, 20, settings.ai_max_prompt_chars, "The plot")
    plan = await _run_llm(db, user, settings, choice, catalog, create_message(prompt, body.difficulty, body.scene_count))
    stamp = now_iso()
    doc = {
        "_id": uuid.uuid4().hex,
        "ownerUid": user.uid,
        "status": "proposed",
        "prompt": prompt,
        "plan": plan.model_dump(mode="json"),
        "revisions": 0,
        "createdAt": stamp,
        "updatedAt": stamp,
        "expiresAt": datetime.now(UTC) + timedelta(days=settings.ai_draft_ttl_days),
    }
    await db.case_drafts.insert_one(doc)
    return {**_draft_out(doc, catalog), "quota": await limits.usage(db, user.uid, settings)}


@router.get("/case-drafts/{draft_id}")
async def get_draft(draft_id: str, user: CurrentUser = Depends(current_user), db=Depends(get_db), catalog: Catalog = Depends(get_catalog)) -> dict:
    return _draft_out(await _own_draft(db, draft_id, user), catalog)


@router.post("/case-drafts/{draft_id}/revise")
async def revise_draft(
    draft_id: str,
    body: ReviseRequest,
    user: CurrentUser = Depends(verified_user),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings),
    choice: LLMChoice = Depends(get_llm_choice),
    catalog: Catalog = Depends(get_catalog),
) -> dict:
    doc = await _own_draft(db, draft_id, user)
    if doc["status"] != "proposed":
        raise HTTPException(status.HTTP_409_CONFLICT, "This draft was already approved.")
    if doc.get("revisions", 0) >= MAX_REVISIONS:
        raise HTTPException(status.HTTP_409_CONFLICT, "Revision limit reached. Approve this plan or start a new one.")
    feedback = _text_input(body.feedback, 3, 500, "Feedback")
    plan = await _run_llm(db, user, settings, choice, catalog, revise_message(doc["prompt"], doc["plan"], feedback))
    await db.case_drafts.update_one(
        {"_id": draft_id},
        {"$set": {"plan": plan.model_dump(mode="json"), "updatedAt": now_iso()}, "$inc": {"revisions": 1}},
    )
    return {**_draft_out(await _own_draft(db, draft_id, user), catalog), "quota": await limits.usage(db, user.uid, settings)}


@router.post("/case-drafts/{draft_id}/approve", status_code=status.HTTP_201_CREATED)
async def approve_draft(
    draft_id: str,
    user: CurrentUser = Depends(verified_user),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings),
    catalog: Catalog = Depends(get_catalog),
) -> dict:
    doc = await _own_draft(db, draft_id, user)
    if doc["status"] != "proposed":
        raise HTTPException(status.HTTP_409_CONFLICT, "This draft was already approved.")
    data = build_case(CasePlan.model_validate(doc["plan"]), catalog)
    if case_issues(data):  # should be impossible for a validated plan; never save a broken case
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "The generated case failed validation.")
    enforce_size(data, settings)
    await ensure_capacity(db, user.uid, settings)
    profile = await upsert_user(db, user)
    name = profile.get("displayName") or user.name or user.email.split("@")[0]
    # Claim the draft first so a double click cannot create two cases.
    claimed = await db.case_drafts.update_one({"_id": draft_id, "status": "proposed"}, {"$set": {"status": "approved"}})
    if claimed.modified_count == 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "This draft was already approved.")
    case = await create_case(db, user.uid, name, data)
    await db.case_drafts.update_one({"_id": draft_id}, {"$set": {"caseId": case["_id"], "updatedAt": now_iso()}})
    return to_public(case, user.uid)


@router.delete("/case-drafts/{draft_id}", status_code=status.HTTP_204_NO_CONTENT)
async def reject_draft(draft_id: str, user: CurrentUser = Depends(current_user), db=Depends(get_db)) -> Response:
    await _own_draft(db, draft_id, user)
    await db.case_drafts.delete_one({"_id": draft_id, "ownerUid": user.uid})
    return Response(status_code=status.HTTP_204_NO_CONTENT)
