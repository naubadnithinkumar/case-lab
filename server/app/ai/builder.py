"""Turns an approved CasePlan into a case document using catalog geometry. The model never
chooses coordinates: props go to catalog slots, so layouts are always in bounds."""

import uuid
from typing import Any

from ..catalog import Catalog
from ..models import CaseBody
from .plan import CasePlan

EXIT_SIZE = 14


def _oid() -> str:
    return uuid.uuid4().hex[:8]


def _base_object(asset: dict, x: float, y: float) -> dict[str, Any]:
    oid = _oid()
    obj: dict[str, Any] = {
        "id": oid,
        "type": asset["type"],
        "name": asset["name"],
        "x": x,
        "y": y,
        "description": "",
        "locked": False,
        "password": "",
        "behavior": asset["behavior"],
        "width": asset["width"],
        "height": asset["height"],
        "rotation": 0,
        "opacity": 100,
        "evidence": {"id": "ev-" + oid, "title": asset["name"], "detail": "", "category": asset["category"], "time": "19:00"},
    }
    if asset.get("sprite"):
        obj["sprite"] = asset["sprite"]
    return obj


def _assign_slots(scene_props, slots: list[dict]) -> dict[str, dict]:
    taken = {p.slot_id for p in scene_props if p.slot_id}
    free = iter(s for s in slots if s["id"] not in taken)
    by_id = {s["id"]: s for s in slots}
    return {p.key: by_id[p.slot_id] if p.slot_id else next(free) for p in scene_props}


def build_case(plan: CasePlan, catalog: Catalog) -> dict[str, Any]:
    """Return a validated CaseBody dict. Assumes the plan passed `validate_plan`."""
    objects: dict[str, dict] = {}
    scenes: list[dict[str, Any]] = []

    for scene in plan.scenes:
        entry = catalog.scenes[scene.scene_id]
        placed = _assign_slots(scene.props, entry["slots"])
        scene_objects = []
        for prop in scene.props:
            slot = placed[prop.key]
            obj = _base_object(catalog.props[prop.asset_id], slot["x"], slot["y"])
            obj["description"] = prop.description
            if prop.role == "clue":
                obj["evidence"].update(title=prop.clue_title, detail=prop.clue_detail, time=prop.time)
            else:
                obj["behavior"] = "decoration"
            objects[prop.key] = obj
            scene_objects.append(obj)
        scenes.append({
            "id": "scene-" + _oid(),
            "name": entry["name"],
            "subtitle": scene.subtitle or entry["subtitle"],
            "image": entry["image"],
            "objects": scene_objects,
        })

    for prop in (p for s in plan.scenes for p in s.props):
        if prop.requires_key:
            objects[prop.key]["requires"] = objects[prop.requires_key]["evidence"]["id"]

    exit_asset = {"type": "exit", "name": "Scene exit", "behavior": "exit", "category": "Navigation", "width": EXIT_SIZE, "height": EXIT_SIZE}
    for i, scene in enumerate(scenes):
        for target, x in ((i + 1, 92), (i - 1, 8)):
            if 0 <= target < len(scenes):
                door = _base_object(exit_asset, x, 50)
                door["name"] = "To " + scenes[target]["name"]
                door["destination"] = scenes[target]["id"]
                scene["objects"].append(door)

    culprit = plan.solution_suspect_key
    red_herrings = [
        objects[p.key]["evidence"]["id"]
        for s in plan.scenes
        for p in s.props
        if p.role == "clue" and p.points_to not in (None, culprit)
    ]
    answer = plan.solution_explanation
    if plan.deduction_steps:
        answer += "\n\n" + "\n".join(f"{i}. {step.reasoning}" for i, step in enumerate(plan.deduction_steps, start=1))

    case = {
        "title": plan.title,
        "description": plan.adapted_plot,
        "location": plan.location,
        "difficulty": plan.difficulty,
        "duration": plan.duration,
        "scenes": scenes,
        "suspects": [
            {"id": s.key, "name": s.name, "role": s.role, "statement": s.statement, "motive": s.motive}
            for s in plan.suspects
        ],
        "solution": culprit,
        "answer": answer,
        "requiredProof": [objects[k]["evidence"]["id"] for k in plan.required_proof_keys],
        "redHerrings": red_herrings,
    }
    return CaseBody.model_validate(case).model_dump(mode="json", exclude_none=True)
