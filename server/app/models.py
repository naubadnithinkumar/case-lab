"""Pydantic mirror of the front-end `Case` type (src/scene-model.ts).

Unknown fields are dropped and every string/list is length-bounded so that stored
documents stay predictable even when the payload comes from an untrusted browser.
"""

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

ObjectType = Literal[
    "laptop", "phone", "notebook", "camera", "document", "photo", "safe", "key", "audio", "prop", "exit"
]
Behavior = Literal["clue", "decoration", "exit"]
Tint = Literal["natural", "cool", "warm", "noir"]

Short = Annotated[str, StringConstraints(max_length=120)]
Medium = Annotated[str, StringConstraints(max_length=600)]
Long = Annotated[str, StringConstraints(max_length=4000)]
Ident = Annotated[str, StringConstraints(min_length=1, max_length=80)]

# Images are either bundled assets, a data URL of a raster image, or empty (blank canvas).
_IMAGE_RE = re.compile(r"^(/assets/[A-Za-z0-9._/-]{1,200}|data:image/(png|jpe?g|webp|gif);base64,[A-Za-z0-9+/=]+)?$")
MAX_IMAGE_CHARS = 3_000_000


def _check_image(value: str | None) -> str | None:
    if value is None:
        return value
    if len(value) > MAX_IMAGE_CHARS or ".." in value[:210] or not _IMAGE_RE.match(value):
        raise ValueError("Unsupported image reference")
    return value


class Base(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Evidence(Base):
    id: Ident
    title: Short = ""
    detail: Medium = ""
    category: Annotated[str, StringConstraints(max_length=40)] = ""
    time: Annotated[str, StringConstraints(max_length=12)] = ""


class SceneObject(Base):
    id: Ident
    type: ObjectType
    name: Short = ""
    x: float = Field(ge=-20, le=120)
    y: float = Field(ge=-20, le=120)
    description: Medium = ""
    locked: bool = False
    password: Annotated[str, StringConstraints(max_length=60)] = ""
    evidence: Evidence
    requires: Annotated[str, StringConstraints(max_length=80)] | None = None
    behavior: Behavior | None = None
    sprite: str | None = None
    width: float | None = Field(default=None, ge=0, le=200)
    height: float | None = Field(default=None, ge=0, le=200)
    rotation: float | None = Field(default=None, ge=-360, le=360)
    opacity: float | None = Field(default=None, ge=0, le=100)
    flipX: bool | None = None
    hidden: bool | None = None
    editorLocked: bool | None = None
    destination: Annotated[str, StringConstraints(max_length=80)] | None = None

    _sprite = field_validator("sprite")(_check_image)


class Scene(Base):
    id: Ident
    name: Short = ""
    subtitle: Short = ""
    image: str = ""
    objects: list[SceneObject] = Field(default_factory=list, max_length=80)
    brightness: float | None = Field(default=None, ge=0, le=300)
    tint: Tint | None = None
    vignette: float | None = Field(default=None, ge=0, le=100)

    _image = field_validator("image")(_check_image)


class Suspect(Base):
    id: Ident
    name: Short = ""
    role: Short = ""
    statement: Medium = ""
    motive: Medium = ""


class CaseBody(Base):
    """A case as exchanged with the browser. `id` and `published` are managed by the server."""

    title: Annotated[str, StringConstraints(max_length=120)] = ""
    description: Long = ""
    location: Short = ""
    difficulty: Annotated[str, StringConstraints(max_length=20)] = "Moderate"
    duration: Annotated[str, StringConstraints(max_length=30)] = ""
    scenes: list[Scene] = Field(default_factory=list, max_length=12)
    suspects: list[Suspect] = Field(default_factory=list, max_length=12)
    solution: Annotated[str, StringConstraints(max_length=80)] = ""
    answer: Long = ""
    requiredProof: list[Ident] | None = Field(default=None, max_length=40)
    redHerrings: list[Ident] | None = Field(default=None, max_length=40)


class CaseDoc(CaseBody):
    id: str
    published: bool = False
    ownerUid: str = ""
    ownerName: str = ""
    version: int = 1
    createdAt: str = ""
    updatedAt: str = ""
