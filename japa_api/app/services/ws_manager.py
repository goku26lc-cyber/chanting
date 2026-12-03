from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    """Tracks open sockets per auth_user id (a user may be on several devices).

    NOTE: in-memory => correct for ONE server process. For several workers/servers,
    back `send_to_user` with Redis pub/sub (see README).
    """

    def __init__(self) -> None:
        self._sockets: dict[int, set[WebSocket]] = defaultdict(set)

    async def connect(self, user_key: int, ws: WebSocket) -> None:
        await ws.accept()
        self._sockets[user_key].add(ws)

    def disconnect(self, user_key: int, ws: WebSocket) -> None:
        self._sockets[user_key].discard(ws)
        if not self._sockets[user_key]:
            self._sockets.pop(user_key, None)

    async def send_to_user(self, user_key: int, payload: dict, exclude: WebSocket | None = None) -> None:
        for ws in list(self._sockets.get(user_key, ())):
            if ws is exclude:
                continue
            try:
                await ws.send_json(payload)
            except Exception:  # dead socket
                self.disconnect(user_key, ws)

    def is_online(self, user_key: int) -> bool:
        return bool(self._sockets.get(user_key))


manager = ConnectionManager()
