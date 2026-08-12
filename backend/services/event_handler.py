from sqlalchemy.orm import Session
import datetime
from models import Vehicle, Alert
from schemas import VehicleEventCreate
from websocket_manager import manager


async def process_vehicle_event(event: VehicleEventCreate, db: Session):
    # Try to find existing active vehicle
    vehicle = db.query(Vehicle).filter(
        Vehicle.plate_number == event.plate,
        Vehicle.status.notin_(["COMPLETED", "Exited"])
    ).first()

    current_time = datetime.datetime.utcnow()

    if not vehicle:
        # Create new vehicle entry
        vehicle = Vehicle(
            plate_number=event.plate,
            status=event.status,
            confidence=event.confidence,
            entry_time=current_time,
            wait_time=0
        )
        db.add(vehicle)
    else:
        # Update existing vehicle
        vehicle.status = event.status
        if event.confidence is not None:
            vehicle.confidence = event.confidence

        # Calculate wait time dynamically
        if event.status in ["WAITING", "ALERT"]:
            vehicle.wait_time = int((current_time - vehicle.entry_time).total_seconds())

        # If Exited or COMPLETED, mark exit time
        if event.status in ["EXIT", "Exited", "COMPLETED"]:
            vehicle.exit_time = current_time
            vehicle.status = "Exited" if event.status in ["EXIT", "Exited"] else "COMPLETED"

    db.commit()
    db.refresh(vehicle)

    # Broadcast vehicle update — entry_time in ISO format for timezone-safe parsing
    websocket_payload = {
        "type": "VEHICLE_UPDATE",
        "vehicle": {
            "id": vehicle.id,
            "plate_number": vehicle.plate_number,
            "driver_name": vehicle.driver_name,
            "entry_time": vehicle.entry_time.isoformat() if vehicle.entry_time else None,
            "exit_time": vehicle.exit_time.isoformat() if vehicle.exit_time else None,
            "dock": vehicle.dock,
            "status": vehicle.status,
            "wait_time": vehicle.wait_time,
            "confidence": vehicle.confidence,
        },
    }
    print(f"[DEBUG BACKEND] Broadcasting VEHICLE_UPDATE: {vehicle.plate_number}")
    await manager.broadcast(websocket_payload)

    # Also broadcast updated analytics so the frontend KPI cards stay current
    today = current_time.date()
    from sqlalchemy import func
    vehicles_today = db.query(Vehicle).filter(
        func.date(Vehicle.entry_time) == today
    ).count()
    vehicles_inside = db.query(Vehicle).filter(
        Vehicle.status.notin_(["COMPLETED", "Exited"])
    ).count()
    completed_delivery = db.query(Vehicle).filter(
        Vehicle.status == "COMPLETED",
        func.date(Vehicle.entry_time) == today
    ).count()
    waiting_at_gate = db.query(Vehicle).filter(
        Vehicle.status == "WAITING"
    ).count()

    analytics_payload = {
        "type": "ANALYTICS_UPDATE",
        "analytics": {
            "vehiclesToday": vehicles_today,
            "vehiclesInside": vehicles_inside,
            "completedDelivery": completed_delivery,
            "waitingAtGate": waiting_at_gate,
        }
    }
    await manager.broadcast(analytics_payload)

    # Check for alerts based on status
    if event.status == "ALERT":
        alert = Alert(
            plate_number=vehicle.plate_number,
            alert_type="Wait Time Exceeded",
            message=f"Vehicle {vehicle.plate_number} has been waiting too long at the gate.",
            severity="Red",
            timestamp=current_time
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)

        alert_payload = {
            "type": "NEW_ALERT",
            "alert": {
                "id": alert.id,
                "plate_number": alert.plate_number,
                "alert_type": alert.alert_type,
                "message": alert.message,
                "severity": alert.severity,
                "timestamp": alert.timestamp.isoformat()
            }
        }
        await manager.broadcast(alert_payload)

    return vehicle
