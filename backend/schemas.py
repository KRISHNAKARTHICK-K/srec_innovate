from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# Request Schemas
class VehicleEventCreate(BaseModel):
    plate: str
    status: str
    confidence: Optional[float] = None

# Response Schemas
class VehicleResponse(BaseModel):
    id: int
    plate_number: str
    driver_name: Optional[str] = None
    entry_time: datetime
    exit_time: Optional[datetime] = None
    dock: Optional[str] = None
    status: str
    wait_time: int
    confidence: Optional[float] = None

    class Config:
        from_attributes = True

class AlertResponse(BaseModel):
    id: int
    plate_number: Optional[str] = None
    alert_type: str
    message: str
    severity: str
    timestamp: datetime

    class Config:
        from_attributes = True

class AnalyticsResponse(BaseModel):
    vehiclesToday: int
    vehiclesInside: int
    completedDelivery: int
    waitingAtGate: int
