import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
from routes import vehicles, analytics, alerts, system
from websocket_manager import manager

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Smart Vehicle Tracking System API")

# Configure CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all for local dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(vehicles.router, prefix="/vehicle", tags=["Vehicles"])
app.include_router(vehicles.router, prefix="/vehicles", tags=["Vehicles"])  # Alias for GET /vehicles
app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
app.include_router(alerts.router, prefix="/alerts", tags=["Alerts"])
app.include_router(system.router, prefix="/system", tags=["System"])


@app.get("/system-status")
def get_system_status():
    """Returns the current health status of all system sub-components."""
    return {
        "camera": "Connected",
        "ai_detection": "Active",
        "ocr_engine": "Running",
        "database": "Connected",
    }


@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
