from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal
import json

PropertyType = Literal["int", "enum"]
ComponentId = str
NodeMap = dict[str, dict[str, Any]]


@dataclass(slots=True)
class EnumOption:
    display: str
    value: int


@dataclass(slots=True)
class PropertySpec:
    type: PropertyType
    default: int
    config: list[EnumOption] = field(default_factory=list)


@dataclass(slots=True)
class MethodSpec:
    parameters: dict[str, dict[str, Any]] = field(default_factory=dict)
    returns: str | None = None
    flow: NodeMap = field(default_factory=dict)


@dataclass(slots=True)
class ClassSpec:
    default_properties: dict[str, PropertySpec] = field(default_factory=dict)
    user_properties: dict[str, PropertySpec] = field(default_factory=dict)
    methods: dict[str, MethodSpec] = field(default_factory=dict)


@dataclass(slots=True)
class CardSetSpec:
    name: str
    properties: dict[str, PropertySpec] = field(default_factory=dict)
    build_flow: NodeMap = field(default_factory=dict)
    compare_flow: NodeMap = field(default_factory=dict)
    successors: list[str] = field(default_factory=list)


@dataclass(slots=True)
class RuleDefinition:
    classes: dict[str, ClassSpec] = field(default_factory=dict)
    cardsets: dict[str, CardSetSpec] = field(default_factory=dict)
    match_flow: NodeMap = field(default_factory=dict)
    end_flow: NodeMap = field(default_factory=dict)
    game: dict[str, Any] = field(default_factory=dict)


def _parse_property_spec(payload: dict[str, Any]) -> PropertySpec:
    config = [EnumOption(**item) for item in payload.get("config", [])]
    return PropertySpec(type=payload["type"], default=payload["default"], config=config)


def load_rule_definition(path: str | Path) -> RuleDefinition:
    data = json.loads(Path(path).read_text(encoding="utf-8"))

    classes = {
        name: ClassSpec(
            default_properties={
                prop_name: _parse_property_spec(prop_payload)
                for prop_name, prop_payload in class_payload.get("default_properties", {}).items()
            },
            user_properties={
                prop_name: _parse_property_spec(prop_payload)
                for prop_name, prop_payload in class_payload.get("user_properties", {}).items()
            },
            methods={
                method_name: MethodSpec(
                    parameters=method_payload.get("parameters", {}),
                    returns=method_payload.get("returns"),
                    flow=method_payload.get("flow", {}),
                )
                for method_name, method_payload in class_payload.get("methods", {}).items()
            },
        )
        for name, class_payload in data.get("classes", {}).items()
    }

    cardsets = {
        name: CardSetSpec(
            name=cardset_payload["name"],
            properties={
                prop_name: _parse_property_spec(prop_payload)
                for prop_name, prop_payload in cardset_payload.get("properties", {}).items()
            },
            build_flow=cardset_payload.get("build_flow", {}),
            compare_flow=cardset_payload.get("compare_flow", {}),
            successors=list(cardset_payload.get("successors", [])),
        )
        for name, cardset_payload in data.get("cardsets", {}).items()
    }

    return RuleDefinition(
        classes=classes,
        cardsets=cardsets,
        match_flow=data.get("match_flow", {}),
        end_flow=data.get("end_flow", {}),
        game=data.get("game", {}),
    )
