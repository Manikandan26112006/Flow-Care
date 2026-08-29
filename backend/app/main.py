import os
import sys
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Add current path
sys.path.insert(0, os.path.dirname(__file__))

from app.core.config import settings
from app.core.websockets import ws_manager
from app.db.database import engine, Base
from app.api import departments, patients, queue, emergency, billing, ml_analytics, prescriptions, notifications, ai

# Ensure DB tables exist
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS setup for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(departments.router, prefix=settings.API_V1_STR, tags=["Departments"])
app.include_router(patients.router, prefix=settings.API_V1_STR, tags=["Patients"])
app.include_router(queue.router, prefix=settings.API_V1_STR, tags=["Queue"])
app.include_router(emergency.router, prefix=settings.API_V1_STR, tags=["Emergency"])
app.include_router(billing.router, prefix=settings.API_V1_STR, tags=["Billing & Pharmacy"])
app.include_router(ml_analytics.router, prefix=settings.API_V1_STR, tags=["ML Analytics"])
app.include_router(prescriptions.router, prefix=settings.API_V1_STR, tags=["Prescriptions"])
app.include_router(notifications.router, prefix=settings.API_V1_STR, tags=["Notifications"])
app.include_router(ai.router, prefix=settings.API_V1_STR, tags=["AI Predictions & Recommendations"])

@app.get("/")
def root():
    return {
        "app": settings.PROJECT_NAME,
        "status": "online",
        "docs": "/docs"
    }

# Keep original websocket for compatibility
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        await websocket.send_json({
            "type": "CONNECT_ACK",
            "message": "Connected to FlowCare Realtime WebSocket Engine"
        })
        while True:
            # Keep connection open and receive ping/pong or client events
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        print(f"[WebSocket Loop Error] {e}")
        ws_manager.disconnect(websocket)

# New Websocket endpoint requested by user: /ws/queue
@app.websocket("/ws/queue")
async def websocket_queue_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        await websocket.send_json({
            "type": "CONNECT_ACK",
            "message": "Connected to FlowCare /ws/queue realtime feed"
        })
        while True:
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        print(f"[WebSocket/Queue Loop Error] {e}")
        ws_manager.disconnect(websocket)
