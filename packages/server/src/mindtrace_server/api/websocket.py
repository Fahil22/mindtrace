"""
WebSocket API for real-time trace streaming.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Any, Dict, List
import json
import asyncio


router = APIRouter()


class ConnectionManager:
    """
    Manages WebSocket connections for real-time span streaming.
    
    Supports per-connection filtering by trace_id or agent_id.
    """
    
    def __init__(self):
        self.active_connections: List[Dict[str, Any]] = []
    
    async def connect(self, websocket: WebSocket, filters: Dict[str, Any] = None):
        """Accept and register a new connection."""
        await websocket.accept()
        self.active_connections.append({
            "websocket": websocket,
            "filters": filters or {},
        })
    
    def disconnect(self, websocket: WebSocket):
        """Remove a connection."""
        self.active_connections = [
            conn for conn in self.active_connections
            if conn["websocket"] != websocket
        ]
    
    async def broadcast(self, message: Dict[str, Any]) -> None:
        """Broadcast message to all matching connections."""
        for conn in self.active_connections:
            try:
                # Check filters
                if self._matches_filters(message, conn["filters"]):
                    await conn["websocket"].send_json(message)
            except Exception:
                pass
    
    def _matches_filters(self, message: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """Check if message matches connection filters."""
        if not filters:
            return True
        
        data = message.get("data", {})
        
        # Check trace_id filter
        if "trace_id" in filters:
            if data.get("traceId") != filters["trace_id"]:
                return False
        
        # Check agent_id filter
        if "agent_id" in filters:
            attrs = data.get("attributes", {})
            if attrs.get("mindtrace.agent.id") != filters["agent_id"]:
                return False
        
        return True


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket):
    """
    Real-time span streaming via WebSocket.
    
    Clients can send filter commands to control which spans they receive:
    - {"type": "subscribe", "trace_id": "..."} - Subscribe to specific trace
    - {"type": "subscribe", "agent_id": "..."} - Subscribe to specific agent
    - {"type": "unsubscribe"} - Clear filters (receive all)
    
    Server sends:
    - {"type": "span", "data": {...}} - New span data
    - {"type": "heartbeat"} - Keep-alive heartbeat
    """
    filters = {}
    await manager.connect(websocket, filters)
    
    try:
        while True:
            try:
                # Receive messages from client (filter commands)
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0
                )
                
                try:
                    message = json.loads(data)
                    msg_type = message.get("type")
                    
                    if msg_type == "subscribe":
                        # Update filters
                        if "trace_id" in message:
                            filters["trace_id"] = message["trace_id"]
                        if "agent_id" in message:
                            filters["agent_id"] = message["agent_id"]
                        
                        # Update connection filters
                        for conn in manager.active_connections:
                            if conn["websocket"] == websocket:
                                conn["filters"] = filters
                                break
                        
                        await websocket.send_json({
                            "type": "subscribed",
                            "filters": filters,
                        })
                    
                    elif msg_type == "unsubscribe":
                        filters.clear()
                        for conn in manager.active_connections:
                            if conn["websocket"] == websocket:
                                conn["filters"] = filters
                                break
                        
                        await websocket.send_json({
                            "type": "unsubscribed",
                        })
                    
                    elif msg_type == "ping":
                        await websocket.send_json({"type": "pong"})
                        
                except json.JSONDecodeError:
                    pass
                    
            except asyncio.TimeoutError:
                # Send heartbeat on timeout
                try:
                    await websocket.send_json({"type": "heartbeat"})
                except Exception:
                    break
                    
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)


@router.websocket("/ws/trace/{trace_id}")
async def websocket_trace_stream(websocket: WebSocket, trace_id: str):
    """
    WebSocket stream for a specific trace.
    
    Automatically subscribes to spans for the given trace_id.
    """
    filters = {"trace_id": trace_id}
    await manager.connect(websocket, filters)
    
    try:
        # Send confirmation
        await websocket.send_json({
            "type": "subscribed",
            "trace_id": trace_id,
        })
        
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0
                )
                
                message = json.loads(data)
                if message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
                    
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "heartbeat"})
            except json.JSONDecodeError:
                pass
                
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)


def get_connection_manager() -> ConnectionManager:
    """Get the global connection manager for broadcasting."""
    return manager
