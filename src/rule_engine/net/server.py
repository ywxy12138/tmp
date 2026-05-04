from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from queue import Queue
from threading import Event, Lock, Thread
from typing import Any
import socket
import uuid

from ..engine import RuleEngine
from ..models import load_rule_definition
from ..runtime import Card, PlayerState, TableState
from .protocol import Message, MESSAGE_HEADER, decode_message


@dataclass(slots=True)
class ClientSession:
    socket: socket.socket
    address: tuple[str, int]
    player_id: int
    name: str
    inbox: Queue[Message] = field(default_factory=Queue)
    alive: bool = True
    last_pong: float = 0.0
    lock: Lock = field(default_factory=Lock)


class GameServer:
    def __init__(self, host: str, port: int, rule_path: str | Path) -> None:
        self.host = host
        self.port = port
        self.rule = load_rule_definition(rule_path)
        self.engine = RuleEngine(self.rule)
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sessions: dict[int, ClientSession] = {}
        self.sessions_lock = Lock()
        self.send_lock = Lock()
        self.started = Event()
        self.stopped = Event()
        self.match_result: dict[str, Any] = {}

    def serve_forever(self) -> None:
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen()
        print(f"[server] listening on {self.host}:{self.port}")
        Thread(target=self._accept_loop, daemon=True).start()
        Thread(target=self._heartbeat_loop, daemon=True).start()
        try:
            while not self.stopped.is_set():
                if not self.started.is_set() and self._enough_players():
                    self.started.set()
                    Thread(target=self._run_match, daemon=True).start()
                self.stopped.wait(0.2)
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        self.stopped.set()
        with self.sessions_lock:
            for session in self.sessions.values():
                try:
                    session.socket.close()
                except OSError:
                    pass
            self.sessions.clear()
        try:
            self.server_socket.close()
        except OSError:
            pass

    def _accept_loop(self) -> None:
        while not self.stopped.is_set():
            try:
                client_socket, address = self.server_socket.accept()
            except OSError:
                return
            Thread(target=self._handle_client, args=(client_socket, address), daemon=True).start()

    def _handle_client(self, client_socket: socket.socket, address: tuple[str, int]) -> None:
        try:
            hello = self._recv_message(client_socket)
            if hello.type != "hello":
                client_socket.close()
                return
            player_id = int(hello.payload["player_id"])
            name = str(hello.payload["name"])
            session = ClientSession(socket=client_socket, address=address, player_id=player_id, name=name)
            with self.sessions_lock:
                self.sessions[player_id] = session
            self._send(client_socket, Message(type="welcome", payload={"player_id": player_id, "name": name}))
            while not self.stopped.is_set():
                message = self._recv_message(client_socket)
                if message.type == "pong":
                    session.last_pong = 0.0
                    continue
                session.inbox.put(message)
        except Exception:
            with self.sessions_lock:
                if any(session.socket is client_socket for session in self.sessions.values()):
                    self._mark_offline_by_socket(client_socket)
        finally:
            try:
                client_socket.close()
            except OSError:
                pass

    def _heartbeat_loop(self) -> None:
        while not self.stopped.is_set():
            with self.sessions_lock:
                sessions = list(self.sessions.values())
            for session in sessions:
                if not session.alive:
                    continue
                try:
                    self._send(session.socket, Message(type="ping", payload={"ts": uuid.uuid4().hex}))
                except OSError:
                    session.alive = False
                    self._end_due_to_disconnect()
            self.stopped.wait(5.0)

    def _run_match(self) -> None:
        with self.sessions_lock:
            sessions = [self.sessions[player_id] for player_id in sorted(self.sessions)]
        if len(sessions) < self._player_count():
            self.started.clear()
            return
        players = [PlayerState(player_id=session.player_id, name=session.name) for session in sessions[: self._player_count()]]
        table = self.engine.create_table(players)
        for player in table.players:
            player.hand.clear()
        result = self.engine.run_match(table, request_play=self._request_play, request_action=self._request_action)
        self.match_result = {
            "winner_player_id": result.winner_player_id,
            "is_draw": result.is_draw,
            "events": [
                {"type": event.type, "payload": event.payload} for event in result.events
            ],
        }
        self._broadcast(Message(type="match_result", payload=self.match_result))
        self.stopped.set()

    def _request_play(self, player: PlayerState, hand_cards: list[Card], last_rule_id: str | None) -> list[Card]:
        session = self._session_for_player(player.player_id)
        response = self._request_from_client(
            session,
            "request_play",
            {
                "hand": [card.properties | {"rule_id": card.rule_id} for card in hand_cards],
                "last_rule_id": last_rule_id,
            },
        )
        indices = [int(index) for index in response.get("card_indices", [])]
        chosen: list[Card] = []
        for index in indices:
            if 0 <= index < len(hand_cards):
                chosen.append(hand_cards[index])
        return chosen

    def _request_action(self, player: PlayerState, options: list[dict[str, Any]]) -> int | None:
        session = self._session_for_player(player.player_id)
        response = self._request_from_client(session, "request_action", {"options": options})
        value = response.get("value")
        return None if value is None else int(value)

    def _request_from_client(self, session: ClientSession, message_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        request_id = uuid.uuid4().hex
        self._send(session.socket, Message(type=message_type, payload=payload, request_id=request_id))
        while not self.stopped.is_set():
            try:
                message = session.inbox.get(timeout=0.2)
            except Exception:
                continue
            if message.request_id == request_id and message.type == "reply":
                return message.payload
        return {}

    def _broadcast(self, message: Message) -> None:
        with self.sessions_lock:
            sessions = list(self.sessions.values())
        for session in sessions:
            try:
                self._send(session.socket, message)
            except OSError:
                session.alive = False

    def _session_for_player(self, player_id: int) -> ClientSession:
        with self.sessions_lock:
            return self.sessions[player_id]

    def _enough_players(self) -> bool:
        return len(self.sessions) >= self._player_count()

    def _player_count(self) -> int:
        return int(self.rule.game.get("player_count", 2))

    def _send(self, client_socket: socket.socket, message: Message) -> None:
        data = message.to_bytes()
        with self.send_lock:
            client_socket.sendall(data)

    def _recv_message(self, client_socket: socket.socket) -> Message:
        header = self._recv_exact(client_socket, MESSAGE_HEADER.size)
        if not header:
            raise ConnectionError("socket closed")
        (length,) = MESSAGE_HEADER.unpack(header)
        body = self._recv_exact(client_socket, length)
        if not body:
            raise ConnectionError("socket closed")
        return decode_message(body)

    def _recv_exact(self, client_socket: socket.socket, size: int) -> bytes:
        chunks = bytearray()
        while len(chunks) < size:
            chunk = client_socket.recv(size - len(chunks))
            if not chunk:
                return b""
            chunks.extend(chunk)
        return bytes(chunks)

    def _mark_offline_by_socket(self, client_socket: socket.socket) -> None:
        with self.sessions_lock:
            for session in self.sessions.values():
                if session.socket is client_socket:
                    session.alive = False
                    break
        self._end_due_to_disconnect()

    def _end_due_to_disconnect(self) -> None:
        if not self.stopped.is_set():
            self._broadcast(Message(type="match_result", payload={"winner_player_id": None, "is_draw": True, "reason": "disconnect"}))
            self.stopped.set()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Rule engine TCP server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--rule", default=str(Path(__file__).resolve().parents[3] / "sample_rule.json"))
    args = parser.parse_args()

    GameServer(args.host, args.port, args.rule).serve_forever()


if __name__ == "__main__":
    main()
