from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine, get_db
from app.models import VehicleModule


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Local development bootstrap. Production schema changes should use Alembic.
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        existing = set(session.scalars(select(VehicleModule.code)).all())
        defaults = [
            ("LCR200J3", "LCR200J3 型动力集中动车组", "动力集中动车组专业知识学习模块"),
            ("25G", "25G 型普速客车", "普速客车专业知识学习模块"),
        ]
        for code, name, description in defaults:
            if code not in existing:
                session.add(VehicleModule(code=code, name=name, description=description))
        session.commit()
    yield


app = FastAPI(
    title="ZY 车辆亮亮通 API",
    version="0.2.0",
    description="动客车专业知识学习平台 API",
    lifespan=lifespan,
)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "zy-liangliangtong-api"}


@app.get("/api/v1/modules", tags=["modules"])
def list_vehicle_modules(db: Session = Depends(get_db)) -> list[dict[str, str]]:
    modules = db.scalars(
        select(VehicleModule).where(VehicleModule.status == "active").order_by(VehicleModule.sort_order, VehicleModule.code)
    ).all()
    return [
        {"code": item.code, "name": item.name, "description": item.description or ""}
        for item in modules
    ]
