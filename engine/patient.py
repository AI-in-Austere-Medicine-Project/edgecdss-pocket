"""The patient and the request a session builds up turn by turn (moved from engine/session.py,
layout batch 6, 2026-12-06; engine.session still exports every name)."""
import dataclasses
from typing import Optional

from engine import words
from grammar.parser import Age, Parsed

PEDIATRIC_WEIGHT_CEILING_KG = 40.0  # EdgeCDSS openai_client: not spoken, a gate


@dataclasses.dataclass
class Patient:
    weight: Optional[object] = None
    estimate_kg: Optional[float] = None
    age: Optional[Age] = None
    child_said: bool = False
    adult_said: bool = False
    conditions: list = dataclasses.field(default_factory=list)

    @property
    def weight_kg(self) -> Optional[float]:
        return self.weight.kg if self.weight else None

    @property
    def is_child(self) -> bool:
        return self.age.years < 18 if self.age else self.child_said

    @property
    def known(self) -> bool:
        return bool(self.weight or self.age or self.child_said or self.adult_said)

    def apply(self, p: Parsed) -> None:
        # A child word with no weight of its own drops a carried weight a child cannot have (at or above
        # the child ceiling), so the weight is asked again; a carried weight that fits a child stays
        # (owner, 2026-12-13). A child age (under 18) does the same (owner, 2026-12-21).
        if (p.child or (p.age and p.age.years < 18)) and not p.weight:
            if self.weight_kg is not None and self.weight_kg >= PEDIATRIC_WEIGHT_CEILING_KG:
                self.weight = None
            if self.estimate_kg is not None and self.estimate_kg >= PEDIATRIC_WEIGHT_CEILING_KG:
                self.estimate_kg = None
        if p.weight:
            if p.weight.estimated:
                self.estimate_kg = p.weight.kg
            else:
                self.weight, self.estimate_kg = p.weight, None
        if p.age:
            self.age = p.age
        self.child_said = self.child_said or p.child
        self.adult_said = self.adult_said or p.adult
        self.conditions += [c for c in dict.fromkeys(p.conditions) if c not in self.conditions]
        # A hedged weight is not good enough to dose from and is good enough to gate from.
        for kg in (self.weight_kg, self.estimate_kg):
            if kg is not None and kg < PEDIATRIC_WEIGHT_CEILING_KG:
                self.child_said = True

    def said(self) -> list:
        parts = []
        if self.is_child:
            parts.append("child")
        if self.age:
            parts.append(f"{words.num(self.age.value)} {self.age.unit}")
        if self.weight:
            w = self.weight
            parts.append(f"{words.num(w.value)} {w.unit}")
            if w.unit == "pounds":
                parts.append(f"{words.num(w.kg)} kilos")
        elif self.adult_said and not self.age and not self.is_child:
            parts.append("adult")
        return parts + self.conditions


@dataclasses.dataclass
class Request:
    heard: Optional[str] = None
    drug: Optional[str] = None
    options: tuple = ()
    cls: Optional[str] = None
    route: Optional[str] = None
    route_options: tuple = ()     # a confusable route pair heard: "IM or IN?" first
    labels: list = dataclasses.field(default_factory=list)
    said: list = dataclasses.field(default_factory=list)   # the indication as said
    asked: bool = False       # "Which indication" was just asked
    stated: list = dataclasses.field(default_factory=list)
    stated_vial: list = dataclasses.field(default_factory=list)
    # A drug said at a procedure step that names it: only the step's signed entries (Q5).
    only: tuple = ()
    step: tuple = ()          # (procedure, step id), for the log
    step_held: str = ""       # a drug the step names with no signed entry: it holds

    @property
    def empty(self) -> bool:
        return not (self.drug or self.options or self.cls or self.route or self.labels
                    or self.stated or self.stated_vial)
