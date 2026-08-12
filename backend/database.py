from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Assuming a local MySQL instance with a `vehicle_monitoring` database
# Modify credentials as needed: mysql+pymysql://username:password@host/database
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:Krishna%402005@localhost/vehicle_monitoring"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
