from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from threading import Event, Thread
from typing import Any
import argparse
import socket

from .protocol import Message, MESSAGE_HEADER, decode_message


@dataclass(slots=True)
class PendingRequest:
    request_id: str
    response: dict[str, Any] | None = None


class GameClient:
    def __init__(self, host: str, port: int, player_id: int, name: str) -> None:
        self.host = host
        self.port = port
        self.player_id = player_id
        self.name = name
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.running = Event()

    def run(self) -> None:
        self.socket.connect((self.host, self.port))
        self._send(Message(type="hello", payload={"player_id": self.player_id, "name": self.name}))
        self.running.set()
        Thread(target=self._listen_loop, daemon=True).start()
        try:
            while self.running.is_set():
                self.running.wait(0.5)
        finally:
            self.socket.close()

    def _listen_loop(self) -> None:
        try:
            while self.running.is_set():
                message = self._recv_message()
                if message.type == "ping":
                    self._send(Message(type="pong", payload={"ok": True}, request_id=message.request_id))
                elif message.type == "welcome":
                    print(f"[client {self.player_id}] connected as {self.name}")
                elif message.type == "request_play":
                    response = self._handle_play(message.payload)
                    self._send(Message(type="reply", payload=response, request_id=message.request_id))
                elif message.type == "request_action":
                    response = self._handle_action(message.payload)
                    self._send(Message(type="reply", payload=response, request_id=message.request_id))
                elif message.type == "match_result":
                    print(f"[client {self.player_id}] match result: {message.payload}")
                    self.running.clear()
                else:
                    print(f"[client {self.player_id}] event: {message.type} {message.payload}")
        except Exception as exc:
            print(f"[client {self.player_id}] disconnected: {exc}")
            self.running.clear()

    def _handle_play(self, payload: dict[str, Any]) -> dict[str, Any]:
        hand = payload.get("hand", [])
        print(f"\n[client {self.player_id}] 你的手牌:")
        for index, card in enumerate(hand):
            print(f"  [{index}] {card}")
        raw = input("输入要出的牌索引，逗号分隔，直接回车代表过牌: ").strip()
        if not raw:
            if not hand:
                return {"card_indices": []}
            best_index = max(
                range(len(hand)),
                key=lambda index: int(hand[index].get("point", 0)),
            )
            return {"card_indices": [best_index]}
        return {"card_indices": [int(item.strip()) for item in raw.split(",") if item.strip()]}

    def _handle_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        options = payload.get("options", [])
        print(f"\n[client {self.player_id}] 可选动作:")
        for index, option in enumerate(options):
            print(f"  [{index}] {option}")
        raw = input("输入动作编号，回车代表无选择: ").strip()
        if not raw:
            return {"value": 0} if options else {"value": None}
        return {"value": int(raw)}

    def _send(self, message: Message) -> None:
        self.socket.sendall(message.to_bytes())

    def _recv_message(self) -> Message:
        header = self._recv_exact(MESSAGE_HEADER.size)
        if not header:
            raise ConnectionError("socket closed")
        (length,) = MESSAGE_HEADER.unpack(header)
        body = self._recv_exact(length)
        if not body:
            raise ConnectionError("socket closed")
        return decode_message(body)

    def _recv_exact(self, size: int) -> bytes:
        chunks = bytearray()
        while len(chunks) < size:
            chunk = self.socket.recv(size - len(chunks))
            if not chunk:
                return b""
            chunks.extend(chunk)
        return bytes(chunks)


def main() -> None:
    parser = argparse.ArgumentParser(description="Rule engine TCP client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--player-id", type=int, required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()

    GameClient(args.host, args.port, args.player_id, args.name).run()


if __name__ == "__main__":
    main()
