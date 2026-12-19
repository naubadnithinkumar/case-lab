from fastapi import APIRouter

from ..catalog import get_catalog

router = APIRouter(tags=["meta"])


@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@router.get("/catalog")
async def catalog() -> dict:
    return get_catalog().raw
