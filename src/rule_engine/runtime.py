from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import random


@dataclass(slots=True)
class Card:
    rule_id: str
    properties: dict[str, int]


@dataclass(slots=True)
class HandCard:
    card: Card
    source_index: int


@dataclass(slots=True)
class PlayerState:
    player_id: int
    name: str
    online: bool = True
    default_properties: dict[str, int] = field(default_factory=dict)
    user_properties: dict[str, int] = field(default_factory=dict)
    hand: list[HandCard] = field(default_factory=list)
    last_action: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class TableState:
    deck: list[Card]
    players: list[PlayerState]
    current_player_index: int = 0
    last_played_player_index: int | None = None
    last_played_cards: list[Card] = field(default_factory=list)
    last_played_rule_id: str | None = None
    last_successful_action_index: int | None = None
    last_successful_action_result: Any = None

    def current_player(self) -> PlayerState:
        return self.players[self.current_player_index]

    def advance(self) -> None:
        if self.players:
            self.current_player_index = (self.current_player_index + 1) % len(self.players)


@dataclass(slots=True)
class MatchEvent:
    type: str
    payload: dict[str, Any]


@dataclass(slots=True)
class MatchResult:
    winner_player_id: int | None
    is_draw: bool
    events: list[MatchEvent] = field(default_factory=list)


@dataclass(slots=True)
class RuntimeContext:
    table: TableState
    rng: random.Random = field(default_factory=random.Random)
    events: list[MatchEvent] = field(default_factory=list)

    def emit(self, event_type: str, **payload: Any) -> None:
        self.events.append(MatchEvent(event_type, payload))
