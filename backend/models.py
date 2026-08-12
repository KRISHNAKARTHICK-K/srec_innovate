from sqlalchemy import Column, Integer, String, Float, DateTime, Enum
import datetime
from database import Base
import enum

class VehicleStatus(str, enum.Enum):
    Arrived = "Arrived"
    WAITING = "WAITING"
    Loading = "Loading"
    COMPLETED = "COMPLETED"
    Exited = "Exited"
    ALERT = "ALERT"

class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    plate_number = Column(String(50), index=True)
    driver_name = Column(String(100), nullable=True)
    entry_time = Column(DateTime, default=datetime.datetime.utcnow)
    exit_time = Column(DateTime, nullable=True)
    dock = Column(String(50), nullable=True)
    status = Column(String(50), default="Arrived")
    wait_time = Column(Integer, default=0) # wait time in seconds
    confidence = Column(Float, nullable=True)

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    plate_number = Column(String(50), index=True, nullable=True)
    alert_type = Column(String(100))
    message = Column(String(255))
    severity = Column(String(50)) # Red, Yellow, Green
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
