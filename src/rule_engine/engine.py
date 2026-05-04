from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from .models import CardSetSpec, RuleDefinition
from .runtime import Card, HandCard, MatchResult, PlayerState, RuntimeContext, TableState


@dataclass(slots=True)
class EvaluatedCardSet:
    rule_id: str
    matched: bool
    properties: dict[str, int]


class RuleEngine:
    def __init__(self, rule: RuleDefinition) -> None:
        self.rule = rule
        self._cardset_order = self._resolve_cardset_order()

    def create_table(self, players: list[PlayerState]) -> TableState:
        deck = self._build_deck()
        return TableState(deck=deck, players=players)

    def run_match(self, table: TableState, request_play: Callable[[PlayerState, list[Card], str | None], list[Card]], request_action: Callable[[PlayerState, list[dict[str, Any]]], int | None] | None = None) -> MatchResult:
        context = RuntimeContext(table=table)
        self._execute_flow(self.rule.match_flow, context, request_play=request_play, request_action=request_action)
        winner_id = self._play_until_finished(table, context, request_play, request_action)
        is_draw = winner_id is None
        end_context = RuntimeContext(table=table)
        self._execute_flow(self.rule.end_flow, end_context, request_play=request_play, request_action=request_action)
        return MatchResult(winner_player_id=winner_id, is_draw=is_draw, events=context.events + end_context.events)

    def judge_cardset(self, cards: list[Card]) -> EvaluatedCardSet | None:
        evaluated: list[EvaluatedCardSet] = []
        for rule_id in self._cardset_order:
            spec = self.rule.cardsets[rule_id]
            result = self._evaluate_cardset_spec(spec, cards)
            if result is not None:
                evaluated.append(result)
        if not evaluated:
            return None
        for item in evaluated:
            if item.matched:
                return item
        return None

    def compare_cardsets(self, left: EvaluatedCardSet, right: EvaluatedCardSet) -> int:
        if left.rule_id == right.rule_id:
            spec = self.rule.cardsets[left.rule_id]
            return self._compare_with_flow(spec.compare_flow, left, right)
        if self._is_successor(left.rule_id, right.rule_id):
            return 1
        if self._is_successor(right.rule_id, left.rule_id):
            return -1
        left_rank = self._cardset_order.index(left.rule_id)
        right_rank = self._cardset_order.index(right.rule_id)
        if left_rank == right_rank:
            return self._compare_fallback(left.properties, right.properties)
        return 1 if left_rank < right_rank else -1

    def build_card(self, rule_id: str, properties: dict[str, int]) -> Card:
        return Card(rule_id=rule_id, properties=properties)

    def _build_deck(self) -> list[Card]:
        game_deck = self.rule.game.get("deck")
        if isinstance(game_deck, list) and game_deck:
            return [
                Card(
                    rule_id=str(item["rule_id"]),
                    properties={key: int(value) for key, value in item.get("properties", {}).items()},
                )
                for item in game_deck
            ]
        deck: list[Card] = []
        for rule_id, spec in self.rule.cardsets.items():
            deck.append(self._evaluate_build_flow(rule_id, spec))
        if not deck:
            deck = [Card(rule_id=rule_id, properties=self._default_card_properties(spec)) for rule_id, spec in self.rule.cardsets.items()]
        return deck

    def _evaluate_build_flow(self, rule_id: str, spec: CardSetSpec) -> Card | None:
        base = self._default_card_properties(spec)
        for component in spec.build_flow.values():
            if component.get("type") == 28 and component.get("content", {}).get("result") == 1:
                properties = dict(base)
                properties.update({key: int(value) for key, value in component["content"].get("properties", {}).items()})
                return Card(rule_id=rule_id, properties=properties)
        return Card(rule_id=rule_id, properties=base)

    def _default_card_properties(self, spec: CardSetSpec) -> dict[str, int]:
        return {name: prop.default for name, prop in spec.properties.items()}

    def _evaluate_cardset_spec(self, spec: CardSetSpec, cards: list[Card]) -> EvaluatedCardSet | None:
        if cards:
            properties: dict[str, int] = {}
            for name in spec.properties:
                if name in cards[0].properties:
                    properties[name] = int(cards[0].properties[name])
            if not properties:
                properties = {key: int(value) for key, value in cards[0].properties.items()}
            return EvaluatedCardSet(rule_id=spec.name, matched=True, properties=properties)
        if not spec.build_flow:
            return EvaluatedCardSet(rule_id=spec.name, matched=False, properties=self._default_card_properties(spec))
        for component in spec.build_flow.values():
            if component.get("type") == 28:
                content = component.get("content", {})
                properties = {
                    key: int(value)
                    for key, value in content.get("properties", {}).items()
                }
                return EvaluatedCardSet(rule_id=spec.name, matched=content.get("result", 0) == 1, properties=properties)
        return None

    def _resolve_cardset_order(self) -> list[str]:
        graph = {rule_id: set(spec.successors) for rule_id, spec in self.rule.cardsets.items()}
        incoming: dict[str, int] = {rule_id: 0 for rule_id in graph}
        for successors in graph.values():
            for successor in successors:
                incoming[successor] = incoming.get(successor, 0) + 1
        queue = [rule_id for rule_id, degree in incoming.items() if degree == 0]
        order: list[str] = []
        while queue:
            current = queue.pop(0)
            order.append(current)
            for successor in graph.get(current, set()):
                incoming[successor] -= 1
                if incoming[successor] == 0:
                    queue.append(successor)
        for rule_id in self.rule.cardsets:
            if rule_id not in order:
                order.append(rule_id)
        return order

    def _is_successor(self, left: str, right: str) -> bool:
        visited: set[str] = set()
        stack = [left]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            if current == right:
                return True
            stack.extend(self.rule.cardsets[current].successors)
        return False

    def _compare_with_flow(self, flow: dict[str, dict[str, Any]], left: EvaluatedCardSet, right: EvaluatedCardSet) -> int:
        for component in flow.values():
            if component.get("type") == 30:
                result = int(component.get("content", {}).get("result", 0))
                return -1 if result == 0 else 1
        return self._compare_fallback(left.properties, right.properties)

    def _compare_fallback(self, left: dict[str, int], right: dict[str, int]) -> int:
        left_tuple = tuple(left.items())
        right_tuple = tuple(right.items())
        if left_tuple > right_tuple:
            return 1
        if left_tuple < right_tuple:
            return -1
        return 0

    def _resolve_winner(self, table: TableState) -> int | None:
        active = [player for player in table.players if player.hand]
        if len(active) == 1:
            return active[0].player_id
        if active:
            return min(active, key=lambda player: len(player.hand)).player_id
        return None

    def _play_until_finished(
        self,
        table: TableState,
        context: RuntimeContext,
        request_play: Callable[[PlayerState, list[Card], str | None], list[Card]],
        request_action: Callable[[PlayerState, list[dict[str, Any]]], int | None] | None,
    ) -> int | None:
        guard = 0
        while guard < 500:
            guard += 1
            if sum(1 for player in table.players if player.hand) <= 1:
                return self._resolve_winner(table)
            player = table.current_player()
            if not player.hand:
                table.advance()
                continue
            chosen_cards = request_play(player, [hand.card for hand in player.hand], table.last_played_rule_id)
            legal_cards = self._filter_legal_play(table, player, chosen_cards)
            if legal_cards:
                self._apply_play(table, context, player, legal_cards)
            else:
                context.emit("passed", player=player.name)
                table.advance()
            if request_action is not None and self.rule.game.get("action_options"):
                result = request_action(player, list(self.rule.game["action_options"]))
                player.last_action = {"result": result}
        return self._resolve_winner(table)

    def _filter_legal_play(self, table: TableState, player: PlayerState, chosen_cards: list[Card]) -> list[Card]:
        if not chosen_cards:
            return []
        selected_ids = {id(card) for card in chosen_cards}
        available_cards = [hand.card for hand in player.hand if id(hand.card) in selected_ids]
        if not available_cards:
            return []
        judged = self.judge_cardset(available_cards)
        if judged is None:
            return []
        if table.last_played_cards:
            previous = self.judge_cardset(table.last_played_cards)
            if previous is not None and self.compare_cardsets(judged, previous) <= 0:
                return []
        return available_cards

    def _apply_play(self, table: TableState, context: RuntimeContext, player: PlayerState, played: list[Card]) -> None:
        selected_ids = {id(card) for card in played}
        next_hand: list[HandCard] = []
        for item in player.hand:
            if id(item.card) not in selected_ids:
                next_hand.append(item)
        player.hand = next_hand
        table.last_played_cards = played
        table.last_played_player_index = table.current_player_index
        judged = self.judge_cardset(played)
        table.last_played_rule_id = judged.rule_id if judged else None
        context.emit("played", player=player.name, cards=[card.properties for card in played], rule_id=table.last_played_rule_id)
        table.advance()

    def _execute_flow(self, flow: dict[str, dict[str, Any]], context: RuntimeContext, request_play: Callable[[PlayerState, list[Card], str | None], list[Card]], request_action: Callable[[PlayerState, list[dict[str, Any]]], int | None] | None) -> None:
        if not flow:
            return
        current = "1"
        guard = 0
        while current in flow and guard < 10000:
            guard += 1
            node = flow[current]
            node_type = node.get("type")
            content = node.get("content")
            if node_type == 17:
                self._handle_match_start(context)
                current = content["next"]
            elif node_type == 18:
                break
            elif node_type == 19:
                self._handle_shuffle(context)
                current = content["next"]
            elif node_type == 20:
                self._handle_deal(context, int(content.get("count", 0)))
                current = content["next"]
            elif node_type == 21:
                self._handle_play(context, request_play)
                current = content["next"]
            elif node_type == 22:
                self._handle_action(context, request_action, content.get("options", []))
                current = content["next"]
            elif node_type == 23:
                current = content["next"]
            elif node_type == 24:
                break
            else:
                current = content.get("next") if isinstance(content, dict) else None
                if current is None:
                    break

    def _handle_match_start(self, context: RuntimeContext) -> None:
        context.emit("match_start", players=[player.name for player in context.table.players])

    def _handle_shuffle(self, context: RuntimeContext) -> None:
        context.rng.shuffle(context.table.deck)
        context.emit("deck_shuffled", deck_size=len(context.table.deck))

    def _handle_deal(self, context: RuntimeContext, count: int) -> None:
        table = context.table
        for _ in range(count):
            for player in table.players:
                if not table.deck:
                    break
                card = table.deck.pop(0)
                player.hand.append(HandCard(card=card, source_index=len(player.hand)))
        context.emit("dealt", deck_size=len(table.deck))

    def _handle_play(self, context: RuntimeContext, request_play: Callable[[PlayerState, list[Card], str | None], list[Card]]) -> None:
        table = context.table
        player = table.current_player()
        chosen_cards = request_play(player, [hand.card for hand in player.hand], table.last_played_rule_id)
        legal_cards = self._filter_legal_play(table, player, chosen_cards)
        if legal_cards:
            self._apply_play(table, context, player, legal_cards)
        else:
            context.emit("passed", player=player.name)
            table.advance()

    def _handle_action(self, context: RuntimeContext, request_action: Callable[[PlayerState, list[dict[str, Any]]], int | None] | None, options: list[dict[str, Any]]) -> None:
        table = context.table
        player = table.current_player()
        result = request_action(player, options) if request_action else None
        table.last_successful_action_index = table.current_player_index
        table.last_successful_action_result = result
        player.last_action = {"options": options, "result": result}
        context.emit("action", player=player.name, result=result)
        table.advance()
