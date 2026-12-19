"""Scene/prop catalog exported from the front-end by `npm run catalog:export`."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Catalog:
    raw: dict
    scenes: dict[str, dict]
    props: dict[str, dict]

    def slot(self, scene_id: str, slot_id: str) -> dict | None:
        return next((s for s in self.scenes[scene_id]["slots"] if s["id"] == slot_id), None)


def load_catalog(path: Path | None = None) -> Catalog:
    raw = json.loads((path or DATA_DIR / "catalog.json").read_text(encoding="utf-8"))
    return Catalog(raw=raw, scenes={s["id"]: s for s in raw["scenes"]}, props={p["id"]: p for p in raw["props"]})


@lru_cache
def get_catalog() -> Catalog:
    return load_catalog()


@lru_cache
def sample_cases() -> list[dict]:
    return json.loads((DATA_DIR / "sample-cases.json").read_text(encoding="utf-8"))


def prompt_catalog_text(catalog: Catalog) -> str:
    """Compact, token-cheap description of what the LLM is allowed to use."""
    lines = ["SCENES (id | name | mood | tags | slot ids with zone):"]
    for s in catalog.raw["scenes"]:
        slots = ", ".join(f"{sl['id']}={sl['zone']}" for sl in s["slots"])
        lines.append(f"- {s['id']} | {s['name']} | {s['mood']} | {','.join(s['tags'])} | {slots}")
    lines.append("")
    lines.append("PROPS (id | name | role | tags | hint). role=clue can carry evidence; role=decoration is set dressing only:")
    for p in catalog.raw["props"]:
        lines.append(f"- {p['id']} | {p['name']} | {p['role']} | {','.join(p['tags'])} | {p['hint']}")
    return "\n".join(lines)
