from typing import Any

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from app.middleware.entitlements import EffectiveEntitlement, require_entitlement

router = APIRouter(prefix="/api/sync", tags=["sync"])

_ACTIVE_CONNECTIONS: list[WebSocket] = []


class SyncPushPayload(BaseModel):
    client_id: str
    mutations: list[dict[str, Any]]


@router.post("/push")
async def push_offline_mutations(
    payload: SyncPushPayload,
    _: EffectiveEntitlement = Depends(require_entitlement("pro", feature_key="cloud_sync")),
):
    """Pro-gated cross-platform background sync endpoint for IndexedDB mutation queues."""
    return {
        "status": "synced",
        "client_id": payload.client_id,
        "accepted_count": len(payload.mutations),
    }


@router.websocket("/ws/{user_id}")
async def sync_websocket(websocket: WebSocket, user_id: str):
    await websocket.accept()
    _ACTIVE_CONNECTIONS.append(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            for conn in list(_ACTIVE_CONNECTIONS):
                if conn is not websocket:
                    await conn.send_json({"user_id": user_id, "event": data})
    except WebSocketDisconnect:
        if websocket in _ACTIVE_CONNECTIONS:
            _ACTIVE_CONNECTIONS.remove(websocket)
