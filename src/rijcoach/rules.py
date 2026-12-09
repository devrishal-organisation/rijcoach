"""Load the rule catalogue the coach checks against."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from importlib import resources


@dataclass(frozen=True)
class Theme:
    id: str
    title: str
    rule: str
    look_for: str


@dataclass(frozen=True)
class RuleSet:
    country: str
    source: str
    themes: tuple[Theme, ...]

    def by_id(self, theme_id: str) -> Theme | None:
        return next((t for t in self.themes if t.id == theme_id), None)


def load(country: str = "belgium") -> RuleSet:
    """Load a rule set bundled in rijcoach/data/<country>.toml."""
    path = resources.files("rijcoach") / "data" / f"{country.lower()}.toml"
    if not path.is_file():
        raise FileNotFoundError(f"No rule set for '{country}'")
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    themes = tuple(Theme(**t) for t in data["themes"])
    ids = [t.id for t in themes]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Duplicate theme ids in {country}.toml")
    return RuleSet(country=data["country"], source=data["source"], themes=themes)
