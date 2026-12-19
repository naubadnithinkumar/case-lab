import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status

from .catalog import sample_cases
from .config import Settings
from .models import CaseBody

SYSTEM_OWNER = "system"


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def new_case_id() -> str:
    return uuid.uuid4().hex[:12]


def to_public(doc: dict[str, Any], viewer_uid: str | None) -> dict[str, Any]:
    out = {k: v for k, v in doc.items() if k not in ("_id", "ownerUid")}
    out["id"] = doc["_id"]
    out["mine"] = bool(viewer_uid) and doc.get("ownerUid") == viewer_uid
    out["system"] = doc.get("ownerUid") == SYSTEM_OWNER
    return out


def body_dict(body: CaseBody) -> dict[str, Any]:
    return body.model_dump(mode="json", exclude_none=True)


def enforce_size(data: dict[str, Any], settings: Settings) -> None:
    if len(json.dumps(data, separators=(",", ":"))) > settings.max_case_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Case is too large. Use smaller images.")


async def ensure_capacity(db, uid: str, settings: Settings, adding: int = 1) -> None:
    count = await db.cases.count_documents({"ownerUid": uid})
    if count + adding > settings.max_cases_per_user:
        raise HTTPException(status.HTTP_409_CONFLICT, f"You can keep up to {settings.max_cases_per_user} cases.")


async def create_case(db, owner_uid: str, owner_name: str, data: dict[str, Any], published: bool = False) -> dict:
    stamp = now_iso()
    doc = {
        **data,
        "_id": new_case_id(),
        "ownerUid": owner_uid,
        "ownerName": owner_name,
        "published": published,
        "version": 1,
        "createdAt": stamp,
        "updatedAt": stamp,
    }
    await db.cases.insert_one(doc)
    return doc


async def seed_samples(db) -> None:
    """Install the sample cases as published, system-owned documents."""
    stamp = now_iso()
    for sample in sample_cases():
        case_id = sample["id"]
        data = CaseBody.model_validate(sample)
        doc = {
            **body_dict(data),
            "_id": case_id,
            "ownerUid": SYSTEM_OWNER,
            "ownerName": "CaseLab",
            "published": True,
            "version": 1,
            "createdAt": stamp,
            "updatedAt": stamp,
        }
        await db.cases.replace_one({"_id": case_id}, doc, upsert=True)
