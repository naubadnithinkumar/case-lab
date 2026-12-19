from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field

from ..auth import CurrentUser, current_user, optional_user, verified_user
from ..case_validation import case_issues
from ..cases_service import (
    SYSTEM_OWNER,
    body_dict,
    create_case,
    enforce_size,
    ensure_capacity,
    now_iso,
    to_public,
)
from ..config import Settings, get_settings
from ..db import get_db
from ..models import CaseBody
from .me import upsert_user

router = APIRouter(prefix="/cases", tags=["cases"])


class CaseUpdate(CaseBody):
    version: int = Field(ge=1)


class ImportRequest(BaseModel):
    cases: list[CaseBody] = Field(max_length=20)


async def _name(db, user: CurrentUser) -> str:
    doc = await upsert_user(db, user)
    return doc.get("displayName") or user.name or user.email.split("@")[0]


async def _find_visible(db, case_id: str, user: CurrentUser | None) -> dict:
    doc = await db.cases.find_one({"_id": case_id})
    if doc and (doc.get("published") or (user and doc.get("ownerUid") == user.uid)):
        return doc
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Case not found")


async def _find_owned(db, case_id: str, user: CurrentUser) -> dict:
    doc = await db.cases.find_one({"_id": case_id})
    if not doc or doc.get("ownerUid") not in (user.uid, SYSTEM_OWNER):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Case not found")
    if doc["ownerUid"] == SYSTEM_OWNER:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Sample cases are read-only. Duplicate one to edit it.")
    return doc


@router.get("/published")
async def list_published(user: CurrentUser | None = Depends(optional_user), db=Depends(get_db)) -> list[dict]:
    docs = await db.cases.find({"published": True}).sort("updatedAt", -1).to_list(200)
    docs.sort(key=lambda d: d.get("ownerUid") != SYSTEM_OWNER)  # stable: samples first
    return [to_public(d, user.uid if user else None) for d in docs]


@router.get("/mine")
async def list_mine(user: CurrentUser = Depends(current_user), db=Depends(get_db)) -> list[dict]:
    docs = await db.cases.find({"ownerUid": user.uid}).sort("updatedAt", -1).to_list(200)
    return [to_public(d, user.uid) for d in docs]


@router.get("/{case_id}")
async def get_case(case_id: str, user: CurrentUser | None = Depends(optional_user), db=Depends(get_db)) -> dict:
    return to_public(await _find_visible(db, case_id, user), user.uid if user else None)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create(
    body: CaseBody,
    user: CurrentUser = Depends(current_user),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    data = body_dict(body)
    enforce_size(data, settings)
    await ensure_capacity(db, user.uid, settings)
    doc = await create_case(db, user.uid, await _name(db, user), data)
    return to_public(doc, user.uid)


@router.put("/{case_id}")
async def update(
    case_id: str,
    body: CaseUpdate,
    user: CurrentUser = Depends(current_user),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    doc = await _find_owned(db, case_id, user)
    data = body_dict(CaseBody.model_validate(body.model_dump(exclude={"version"})))
    enforce_size(data, settings)
    published = bool(doc.get("published")) and not case_issues(data)  # invalid edits unpublish
    # Compare-and-set on the version so a stale tab cannot silently overwrite newer work.
    update_doc = {**data, "published": published, "version": doc["version"] + 1, "updatedAt": now_iso()}
    result = await db.cases.replace_one(
        {"_id": case_id, "ownerUid": user.uid, "version": body.version},
        {**update_doc, "_id": case_id, "ownerUid": user.uid, "ownerName": doc.get("ownerName", ""),
         "createdAt": doc.get("createdAt", "")},
    )
    if result.matched_count == 0:
        raise HTTPException(status.HTTP_409_CONFLICT, "This case changed elsewhere. Reload to continue.")
    return to_public(await db.cases.find_one({"_id": case_id}), user.uid)


@router.delete("/{case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(case_id: str, user: CurrentUser = Depends(current_user), db=Depends(get_db)) -> Response:
    await _find_owned(db, case_id, user)
    await db.cases.delete_one({"_id": case_id, "ownerUid": user.uid})
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{case_id}/duplicate", status_code=status.HTTP_201_CREATED)
async def duplicate(
    case_id: str,
    user: CurrentUser = Depends(current_user),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    source = await _find_visible(db, case_id, user)
    await ensure_capacity(db, user.uid, settings)
    data = body_dict(CaseBody.model_validate(source))
    data["title"] = (data.get("title", "") + " (copy)")[:120]
    doc = await create_case(db, user.uid, await _name(db, user), data)
    return to_public(doc, user.uid)


@router.post("/{case_id}/publish")
async def publish(case_id: str, user: CurrentUser = Depends(verified_user), db=Depends(get_db)) -> dict[str, Any]:
    doc = await _find_owned(db, case_id, user)
    issues = case_issues(doc)
    if issues:
        raise HTTPException(422, {"message": "Case is not ready to publish", "issues": issues})
    await db.cases.update_one({"_id": case_id}, {"$set": {"published": True, "updatedAt": now_iso()}, "$inc": {"version": 1}})
    return to_public(await db.cases.find_one({"_id": case_id}), user.uid)


@router.post("/{case_id}/unpublish")
async def unpublish(case_id: str, user: CurrentUser = Depends(current_user), db=Depends(get_db)) -> dict[str, Any]:
    await _find_owned(db, case_id, user)
    await db.cases.update_one({"_id": case_id}, {"$set": {"published": False, "updatedAt": now_iso()}, "$inc": {"version": 1}})
    return to_public(await db.cases.find_one({"_id": case_id}), user.uid)


@router.post("/import-local", status_code=status.HTTP_201_CREATED)
async def import_local(
    body: ImportRequest,
    user: CurrentUser = Depends(current_user),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[dict]:
    """One-time import of cases created in this browser before accounts existed."""
    profile = await upsert_user(db, user)
    if profile.get("localImportedAt"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Local cases were already imported for this account.")
    await ensure_capacity(db, user.uid, settings, adding=len(body.cases))
    name = await _name(db, user)
    created = []
    for case in body.cases:
        data = body_dict(case)
        enforce_size(data, settings)
        created.append(to_public(await create_case(db, user.uid, name, data), user.uid))
    await db.users.update_one({"_id": user.uid}, {"$set": {"localImportedAt": now_iso()}})
    return created
