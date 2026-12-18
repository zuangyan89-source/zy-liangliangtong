from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import VehicleModule

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


def override_get_db() -> Generator[Session, None, None]:
    with TestingSessionLocal() as session:
        yield session


Base.metadata.create_all(bind=test_engine)
with TestingSessionLocal() as session:
    session.add_all([
        VehicleModule(code="LCR200J3", name="LCR200J3 型动力集中动车组", description="动力集中动车组专业知识学习模块"),
        VehicleModule(code="25G", name="25G 型普速客车", description="普速客车专业知识学习模块"),
    ])
    session.commit()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_vehicle_modules_are_read_from_database() -> None:
    response = client.get("/api/v1/modules")
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()}
    assert codes == {"LCR200J3", "25G"}
    assert all(item["description"] for item in response.json())
