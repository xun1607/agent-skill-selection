"""Skill metadata shared by local loaders and registry tools."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict

@dataclass(frozen=True)
class SkillRecord:
    id: str
    name: str
    description: str
    body: str                                   # full skill document (SKILL.md without front matter)
    source: str                                 # e.g. "skillret:test", "gr1"
    category: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def text(self) -> str:
        """Retrieval document, composed as in the SkillRet reference evaluation: name | description | body."""
        return f"{self.name.strip()} | {self.description.strip()} | {self.body.strip()}"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SkillRecord":
        return cls(**d)
