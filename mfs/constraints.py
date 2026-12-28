"""Which entities show an action in the right-click menu."""
from __future__ import annotations

from typing import Iterable

from maltego.model.input_constraints import EntitySatisfiesAny, EntityTypeConstraint


def any_of(types: Iterable[str]) -> EntitySatisfiesAny:
    return EntitySatisfiesAny(constraints=[EntityTypeConstraint(entity_type=t) for t in types])
