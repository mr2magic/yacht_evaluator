from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParseResult:
    text: str
    sections: list[dict[str, str]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
