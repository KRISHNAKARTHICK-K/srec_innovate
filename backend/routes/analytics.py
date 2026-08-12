from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
import datetime
from database import get_db
from models import Vehicle
from schemas import AnalyticsResponse

router = APIRouter()

@router.get("/", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)):
    today = datetime.datetime.utcnow().date()
    
    # Total vehicles today
    vehicles_today = db.query(Vehicle).filter(
        func.date(Vehicle.entry_time) == today
    ).count()

    # Vehicles currently inside (not COMPLETED/Exited)
    vehicles_inside = db.query(Vehicle).filter(
        Vehicle.status.notin_(["COMPLETED", "Exited"])
    ).count()

    # Completed delivery
    completed_delivery = db.query(Vehicle).filter(
        Vehicle.status == "COMPLETED",
        func.date(Vehicle.entry_time) == today
    ).count()

    # Waiting at gate
    waiting_at_gate = db.query(Vehicle).filter(
        Vehicle.status == "WAITING"
    ).count()

    return AnalyticsResponse(
        vehiclesToday=vehicles_today,
        vehiclesInside=vehicles_inside,
        completedDelivery=completed_delivery,
        waitingAtGate=waiting_at_gate
    )
