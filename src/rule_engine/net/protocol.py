from __future__ import annotations

from dataclasses import dataclass
from typing import Any
import json
import struct

MESSAGE_HEADER = struct.Struct("!I")


@dataclass(slots=True)
class Message:
    type: str
    payload: dict[str, Any]
    request_id: str | None = None

    def to_bytes(self) -> bytes:
        body = json.dumps(
            {
                "type": self.type,
                "payload": self.payload,
                "request_id": self.request_id,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        return MESSAGE_HEADER.pack(len(body)) + body


def decode_message(data: bytes) -> Message:
    payload = json.loads(data.decode("utf-8"))
    return Message(
        type=payload["type"],
        payload=payload.get("payload", {}),
        request_id=payload.get("request_id"),
    )
