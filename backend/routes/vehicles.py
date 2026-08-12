from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from schemas import VehicleResponse, VehicleEventCreate
from models import Vehicle
from services.event_handler import process_vehicle_event

router = APIRouter()

@router.post("/event", response_model=VehicleResponse)
async def create_vehicle_event(event: VehicleEventCreate, db: Session = Depends(get_db)):
    print(f"[DEBUG BACKEND] Received event: plate={event.plate}, status={event.status}")
    vehicle = await process_vehicle_event(event, db)
    return vehicle

@router.get("/", response_model=List[VehicleResponse])
def get_vehicles(db: Session = Depends(get_db)):
    vehicles = db.query(Vehicle).order_by(Vehicle.entry_time.desc()).all()
    return vehicles
