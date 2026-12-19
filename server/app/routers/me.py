from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, StringConstraints

from ..auth import CurrentUser, current_user
from ..cases_service import now_iso
from ..db import get_db

router = APIRouter(prefix="/me", tags=["account"])


class ProfileUpdate(BaseModel):
    displayName: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


def _profile(user: CurrentUser, doc: dict) -> dict:
    return {
        "uid": user.uid,
        "email": user.email,
        "emailVerified": user.email_verified,
        "displayName": doc.get("displayName") or user.name or user.email.split("@")[0],
        "localImportDone": bool(doc.get("localImportedAt")),
    }


async def upsert_user(db, user: CurrentUser) -> dict:
    stamp = now_iso()
    await db.users.update_one(
        {"_id": user.uid},
        {"$set": {"email": user.email, "emailVerified": user.email_verified, "lastLoginAt": stamp},
         "$setOnInsert": {"createdAt": stamp}},
        upsert=True,
    )
    return await db.users.find_one({"_id": user.uid})


@router.get("")
async def get_me(user: CurrentUser = Depends(current_user), db=Depends(get_db)) -> dict:
    return _profile(user, await upsert_user(db, user))


@router.patch("")
async def update_me(body: ProfileUpdate, user: CurrentUser = Depends(current_user), db=Depends(get_db)) -> dict:
    await upsert_user(db, user)
    await db.users.update_one({"_id": user.uid}, {"$set": {"displayName": body.displayName}})
    await db.cases.update_many({"ownerUid": user.uid}, {"$set": {"ownerName": body.displayName}})
    return _profile(user, await db.users.find_one({"_id": user.uid}))


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(user: CurrentUser = Depends(current_user), db=Depends(get_db)) -> Response:
    """Delete all CaseLab data for the account. The client then deletes the Firebase user."""
    await db.cases.delete_many({"ownerUid": user.uid})
    await db.case_drafts.delete_many({"ownerUid": user.uid})
    await db.ai_usage.delete_many({"uid": user.uid})
    await db.users.delete_one({"_id": user.uid})
    return Response(status_code=status.HTTP_204_NO_CONTENT)
