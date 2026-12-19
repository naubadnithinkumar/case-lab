"""Deterministic offline provider for local development and tests. It builds a valid plan
from keywords in the plot and needs no API key. It is NOT a real model."""

import json
import re

from ..catalog import Catalog, get_catalog

_PLOT = re.compile(r"<plot>\n?(.*?)\n?</plot>", re.DOTALL)
_PREVIOUS = re.compile(r"<previous_plan>\n?(.*?)\n?</previous_plan>", re.DOTALL)
_FEEDBACK = re.compile(r"<feedback>\n?(.*?)\n?</feedback>", re.DOTALL)
_FALLBACK_CLUES = ["notebook", "receipt", "torn-fabric", "usb-drive", "key-ring", "crumpled-note", "wallet", "pen"]
_STOP = {"the", "and", "was", "with", "for", "his", "her", "found", "that", "this", "from"}
# Clue number -> suspect it appears to implicate (p3 is a red herring; p4 and p6 are neutral alibi checks).
_POINTS_TO = {1: "sam", 2: "sam", 3: "ana", 5: "sam"}
_DETAIL = {
    "sam": "was handled by someone with Sam Reeves's access",
    "ana": "carries Ana Cole's initials",
    None: "matches the account given to investigators",
}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", text.lower()) if w not in _STOP and len(w) > 2}


class FakeProvider:
    name = "fake"

    def __init__(self, catalog: Catalog | None = None):
        self._catalog = catalog or get_catalog()

    async def complete(self, system: str, user: str) -> str:
        previous = _PREVIOUS.search(user)
        if previous:
            plan = json.loads(previous.group(1))
            feedback = _FEEDBACK.search(user)
            note = feedback.group(1).strip() if feedback else ""
            plan["adapted_plot"] = (plan["adapted_plot"] + " (Revised: " + note + ")")[:1500]
            return json.dumps(plan)
        match = _PLOT.search(user)
        plot = match.group(1) if match else user
        if not _words(plot):
            return json.dumps({"refusal": "Describe a fictional crime scene to investigate."})
        return json.dumps(self._plan(plot))

    def _plan(self, plot: str) -> dict:
        words = _words(plot)
        scenes = sorted(
            self._catalog.raw["scenes"],
            key=lambda s: -len(words & _words(" ".join([s["name"], s["mood"], *s["tags"]]))),
        )[:2]
        clue_props = [p for p in self._catalog.raw["props"] if p["role"] == "clue"]
        ranked = sorted(clue_props, key=lambda p: -len(words & _words(" ".join([p["name"], *p["tags"], p["hint"]]))))
        used: set[str] = set()
        plan_scenes = []
        counter = 0
        for scene in scenes:
            picks = [p["id"] for p in ranked if p["id"] not in used][:3]
            used.update(picks)
            props = []
            for n, asset_id in enumerate(picks, start=1):
                counter += 1
                asset = self._catalog.props[asset_id]
                target = _POINTS_TO.get(counter)
                props.append({
                    "key": f"p{counter}",
                    "asset_id": asset_id,
                    "slot_id": scene["slots"][n - 1]["id"],
                    "role": "clue",
                    "description": f"{asset['name']} left at the {scene['name'].lower()}.",
                    "clue_title": asset["name"],
                    "clue_detail": f"The {asset['name'].lower()} {_DETAIL[target]}.",
                    "time": f"{19 + counter % 4}:{10 + counter:02d}",
                    "points_to": target,
                })
            plan_scenes.append({"scene_id": scene["id"], "subtitle": scene["mood"][:80], "narrative": scene["mood"], "props": props})
        title = " ".join(plot.split()[:5]).strip(".,;:!?") or "Untitled case"
        return {
            "title": title[:80],
            "logline": "A fictional investigation built from your plot.",
            "adapted_plot": plot.strip()[:1400],
            "location": "Unspecified",
            "difficulty": "Moderate",
            "duration": "15–20 min",
            "changes": [{"what": "Mapped your plot onto the available scenes and props.", "why": "Offline demo provider."}],
            "scenes": plan_scenes,
            "suspects": [
                {"key": "sam", "name": "Sam Reeves", "role": "Acquaintance", "motive": "Owed the victim money.",
                 "statement": "I was nowhere near the scene.", "alibi_clue_key": "p1", "statement_holds": False},
                {"key": "ana", "name": "Ana Cole", "role": "Colleague", "motive": "Passed over for a promotion.",
                 "statement": "I saw nothing unusual.", "alibi_clue_key": "p4", "statement_holds": True},
                {"key": "lee", "name": "Lee Park", "role": "Neighbour", "motive": "Argued with the victim.",
                 "statement": "I heard a noise but stayed inside.", "alibi_clue_key": "p6", "statement_holds": True},
            ],
            "solution_suspect_key": "sam",
            "solution_explanation": "Sam's claim of staying away is contradicted by the evidence, while the others are cleared.",
            "deduction_steps": [
                {"reasoning": "Physical evidence places someone with Sam's access at the scene.", "clue_keys": ["p1", "p2"], "rules_out": []},
                {"reasoning": "Ana's account checks out, so the suspicious item was misleading.", "clue_keys": ["p4", "p3"], "rules_out": ["ana"]},
                {"reasoning": "Lee was elsewhere, leaving Sam as the only one with opportunity.", "clue_keys": ["p6"], "rules_out": ["lee"]},
            ],
            "required_proof_keys": ["p1", "p2"],
        }
