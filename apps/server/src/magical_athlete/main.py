from pathlib import Path
from typing import Annotated
from urllib.parse import urlparse

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import TypeAdapter, ValidationError

from .config import settings
from .protocol import ClientIntent, ErrorMessage, JoinRoomIntent
from .rooms import InMemoryRoomRepository, RoomError, RoomManager


app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

repository = InMemoryRoomRepository()
rooms = RoomManager(repository)
intent_adapter = TypeAdapter(ClientIntent)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/rooms", status_code=201)
async def create_room() -> dict[str, str]:
    room = await repository.create(settings.room_code_length)
    return {"roomId": room.id}


def origin_allowed(origin: str | None, host: str | None) -> bool:
    """Allow listed origins, plus same-origin pages served through the gateway.

    Friends usually open the game via the host's LAN address or a tunnel
    (http://192.168.x.y:8080, https://xyz.trycloudflare.com), which no fixed
    list can predict. A page whose origin matches the Host it connects to is
    the game itself, so it is safe to accept.
    """
    if origin is None:
        return False
    if origin in settings.allowed_origins:
        return True
    return host is not None and urlparse(origin).netloc.lower() == host.lower()


@app.websocket("/ws")
async def room_socket(websocket: WebSocket) -> None:
    origin = websocket.headers.get("origin")
    if not origin_allowed(origin, websocket.headers.get("host")):
        await websocket.close(code=1008, reason="origin not allowed")
        return
    await websocket.accept()
    room = None
    player_id = None
    try:
        raw = await websocket.receive_json()
        intent = intent_adapter.validate_python(raw)
        if not isinstance(intent, JoinRoomIntent):
            await websocket.send_json(
                ErrorMessage(code="JOIN_REQUIRED", message="第一条消息必须加入房间").model_dump(
                    by_alias=True
                )
            )
            await websocket.close(code=1008)
            return

        room, player_id = await rooms.join(websocket, intent)
        while True:
            raw = await websocket.receive_json()
            intent = intent_adapter.validate_python(raw)
            if isinstance(intent, JoinRoomIntent):
                await websocket.send_json(
                    ErrorMessage(code="ALREADY_JOINED", message="已经加入房间").model_dump(
                        by_alias=True
                    )
                )
                continue
            await rooms.handle_intent(room, player_id, intent)
            if room.member(player_id) is None:
                break
    except ValidationError:
        await websocket.send_json(
            ErrorMessage(code="INVALID_MESSAGE", message="消息格式无效").model_dump(by_alias=True)
        )
    except RoomError as error:
        await websocket.send_json(
            ErrorMessage(code=error.code, message=str(error)).model_dump(by_alias=True)
        )
        await websocket.close(code=1008)
    except WebSocketDisconnect:
        pass
    finally:
        if room is not None and player_id is not None:
            await rooms.disconnect(room, player_id, websocket)


# Registered last so /api and /ws keep priority over the static catch-all.
if settings.static_dir and Path(settings.static_dir).is_dir():
    app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="web")
