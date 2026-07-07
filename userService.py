from models import shipmentModel
from schema import ShipmentCreate
from sqlalchemy.orm import Session

def create_shipment(ship: ShipmentCreate, db: Session):
    is_exist = db.query(shipmentModel).filter(shipmentModel.tracking_number == ship.tracking_number).first()
    if is_exist:
        return None
    
    new_shipment = shipmentModel(tracking_number=ship.tracking_number)
    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment)

    return new_shipment

def get_all_shipment(db:Session):
    return db.query(shipmentModel).all()

