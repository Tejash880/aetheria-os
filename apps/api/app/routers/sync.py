from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from jose import JWTError
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.core.database import get_session
from app.core.security import decode_access_token_user_id
from app.middleware.entitlements import EffectiveEntitlement, require_entitlement, resolve_entitlement
from app.models import User

router = APIRouter(prefix="/api/sync", tags=["sync"])

_USER_CONNECTIONS: dict[str, set[WebSocket]] = defaultdict(set)


class SyncPushPayload(BaseModel):
    client_id: str = Field(min_length=1, max_length=64)
    mutations: list[dict[str, Any]] = Field(max_length=200)


@router.post("/push")
async def push_offline_mutations(
    payload: SyncPushPayload,
    _: EffectiveEntitlement = Depends(require_entitlement("pro", feature_key="cloud_sync")),
):
    return {
        "status": "synced",
        "client_id": payload.client_id,
        "accepted_count": len(payload.mutations),
    }


@router.websocket("/ws/{user_id}")
async def sync_websocket(
    websocket: WebSocket,
    user_id: str,
    token: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
):
    """Authenticated, Pro-gated, strictly tenant-isolated real-time sync channel."""
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing auth token")
        return

    try:
        token_uid = decode_access_token_user_id(token)
    except (JWTError, ValueError):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid auth token")
        return

    if str(token_uid) != user_id:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Forbidden cross-tenant channel")
        return

    user = (await session.execute(select(User).where(User.id == token_uid))).scalar_one_or_none()
    if not user or not user.is_active:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Inactive user")
        return

    _, ent = await resolve_entitlement(session, user)
    if not ent.is_pro:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Pro entitlement required")
        return

    await websocket.accept()
    _USER_CONNECTIONS[user_id].add(websocket)
    try:
        while True:
            try:
                data = await websocket.receive_json()
            except ValueError:
                await websocket.send_json({"error": "Invalid JSON frame"})
                continue

            for conn in list(_USER_CONNECTIONS[user_id]):
                if conn is not websocket:
                    try:
                        await conn.send_json({"user_id": user_id, "event": data})
                    except Exception:
                        _USER_CONNECTIONS[user_id].discard(conn)
    except WebSocketDisconnect:
        pass
    finally:
        _USER_CONNECTIONS[user_id].discard(websocket)
        if not _USER_CONNECTIONS[user_id]:
            _USER_CONNECTIONS.pop(user_id, None)
