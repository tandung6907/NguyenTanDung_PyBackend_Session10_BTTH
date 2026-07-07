from datetime import datetime, timezone
from typing import Any, List, Optional

from fastapi import FastAPI, status, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# Cấu hình kết nối MySQL bằng SQLAlchemy ORM
DATABASE_URL = "mysql+pymysql://Ntdung:123456@localhost:3306/db_user"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ShipmentModel(Base):
    __tablename__ = "shipments"
    id = Column(Integer, primary_key=True)
    tracking_number = Column(String(50), unique=True, nullable=False)
    status = Column(String(50), default="PREPARING")


Base.metadata.create_all(bind=engine)


# Hàm Dependency cung cấp Database Session cho API
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Pydantic Schema (Request / Response)
class ShipmentCreateRequest(BaseModel):
    tracking_number: str = Field(..., min_length=1, max_length=50, description="Mã vận đơn cần đăng ký")


class ShipmentPublicResponse(BaseModel):
    id: int
    tracking_number: str
    status: str


# Response Envelope chuẩn 6 trường
def build_envelope(
    success: bool,
    status_code: int,
    message: str,
    data: Optional[Any] = None,
    error_code: Optional[str] = None,
) -> dict:
    """Đóng gói phản hồi JSON theo cấu trúc thống nhất 6 trường."""
    return {
        "success": success,
        "status_code": status_code,
        "message": message,
        "data": data,
        "error_code": error_code,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# Khởi tạo FastAPI App
app = FastAPI(title="Shipment Tracking API")


# Custom exception handler cho HTTPException để đồng bộ envelope 6 trường
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"message": exc.detail, "error_code": "HTTP_ERROR"}
    return JSONResponse(
        status_code=exc.status_code,
        content=build_envelope(
            success=False,
            status_code=exc.status_code,
            message=detail.get("message", "Đã xảy ra lỗi"),
            data=None,
            error_code=detail.get("error_code", "HTTP_ERROR"),
        ),
    )


# Custom exception handler cho lỗi validate dữ liệu đầu vào
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=build_envelope(
            success=False,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            message="Dữ liệu đầu vào không hợp lệ",
            data=None,
            error_code="VALIDATION_ERROR",
        ),
    )


# Chức năng 1: POST /shipments - Đăng ký mã vận đơn mới
@app.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(payload: ShipmentCreateRequest, db: Session = Depends(get_db)):
    # Bước 1: Kiểm tra tracking_number đã tồn tại trong hệ thống chưa
    existing_shipment = db.query(ShipmentModel).filter(
        ShipmentModel.tracking_number == payload.tracking_number
    ).first()

    if existing_shipment is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Mã vận đơn này đã được khởi tạo trước đó",
                "error_code": "TRACKING_NUMBER_DUPLICATED",
            },
        )

    # Bước 2: Dữ liệu hợp lệ, tiến hành INSERT bản ghi mới
    new_shipment = ShipmentModel(tracking_number=payload.tracking_number)

    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment)

    response_data = ShipmentPublicResponse(
        id=new_shipment.id,
        tracking_number=new_shipment.tracking_number,
        status=new_shipment.status,
    )

    return build_envelope(
        success=True,
        status_code=status.HTTP_201_CREATED,
        message="Đăng ký mã vận đơn thành công",
        data=response_data.model_dump(),
        error_code=None,
    )

# Chức năng 2: GET /shipments - Lấy danh sách toàn bộ mã vận đơn
@app.get("/shipments", status_code=status.HTTP_200_OK)
def get_all_shipments(db: Session = Depends(get_db)):
    all_shipments = db.query(ShipmentModel).all()

    response_data: List[dict] = [
        ShipmentPublicResponse(
            id=shipment.id,
            tracking_number=shipment.tracking_number,
            status=shipment.status,
        ).model_dump()
        for shipment in all_shipments
    ]

    return build_envelope(
        success=True,
        status_code=status.HTTP_200_OK,
        message="Lấy danh sách mã vận đơn thành công",
        data=response_data,
        error_code=None,
    )