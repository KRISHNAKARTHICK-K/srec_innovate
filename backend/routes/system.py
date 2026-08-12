from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Vehicle, Alert

router = APIRouter()

def reset_database(db: Session):
    """
    Safely deletes all records from vehicles and alerts tables
    without modifying the database schema.
    """
    try:
        # Delete all rows, does not drop tables
        db.query(Alert).delete()
        db.query(Vehicle).delete()
        db.commit()
    except Exception as e:
        db.rollback()
        raise e

@router.post("/reset")
def trigger_database_reset(db: Session = Depends(get_db)):
    """
    Endpoint to clear existing vehicle and alert data.
    """
    try:
        reset_database(db)
        return {"message": "Database reset successful"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reset database: {str(e)}")

def clear_all_data(db: Session):
    """
    Safely deletes all records from vehicles and alerts tables
    without modifying the database schema.
    """
    try:
        db.query(Alert).delete()
        db.query(Vehicle).delete()
        db.commit()
    except Exception as e:
        db.rollback()
        raise e

@router.post("/clear-data")
def clear_data_endpoint(db: Session = Depends(get_db)):
    """
    Endpoint to clear all rows in vehicles and alerts tables.
    """
    try:
        clear_all_data(db)
        return {"message": "All vehicle and alert data cleared successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear data: {str(e)}")
