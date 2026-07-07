from fastapi import FastAPI, HTTPException, status, Depends

from database import *
from models import *
from schema import *
from userService import *

from typing import List


app = FastAPI()

Base.metadata.create_all(bind= engine)

def get_db():
    db = LocalSession()
    try:
        yield db
    finally:
        db.close()


@app.post("/shipments", response_model= ShipmentRespone, status_code= status.HTTP_201_CREATED)
async def add_shipment(ship: ShipmentCreate, db: Session = Depends(get_db)):
    is_existed = create_shipment(ship, db)
    if is_existed is None:
        raise HTTPException(
            status_code= status.HTTP_400_BAD_REQUEST,
            detail="Mã vận đơn này đã tồn tại!"
        )
    
    return is_existed

@app.get("/shipments", response_model= List[ShipmentRespone], status_code= status.HTTP_200_OK)
async def display(db: Session = Depends(get_db)):
    return get_all_shipment(db)
