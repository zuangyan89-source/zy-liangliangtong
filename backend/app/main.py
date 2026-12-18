from fastapi import Depends, FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import VehicleModule

app = FastAPI(
    title="ZY 车辆亮亮通 API",
    version="0.3.0",
    description="动客车专业知识学习平台 API",
)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "zy-liangliangtong-api"}


@app.get("/api/v1/modules", tags=["modules"])
def list_vehicle_modules(db: Session = Depends(get_db)) -> list[dict[str, str]]:
    modules = db.scalars(
        select(VehicleModule)
        .where(VehicleModule.status == "active")
        .order_by(VehicleModule.sort_order, VehicleModule.code)
    ).all()
    return [
        {"code": item.code, "name": item.name, "description": item.description or ""}
        for item in modules
    ]
