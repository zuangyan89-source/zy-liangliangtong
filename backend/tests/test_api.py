from collections.abc import Generator
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Material, MaterialVersion, User, VehicleModule
from app.security import create_access_token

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


def test_registration_login_and_profile(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    email = f"learner-{uuid4().hex[:10]}@example.com"
    registration = client.post(
        "/api/v1/auth/register",
        json={"email": email.upper(), "password": "SafePassphrase2026", "display_name": "学习用户"},
    )
    assert registration.status_code == 201
    user = registration.json()
    assert user["email"] == email
    assert user["role"] == "learner"
    assert "password" not in user
    assert "password_hash" not in user

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SafePassphrase2026"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    profile = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json()["id"] == user["id"]
    assert profile.json()["role"] == "learner"


def test_registration_rejects_short_password() -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "123", "display_name": "测试"},
    )
    assert response.status_code == 422


def test_profile_requires_login() -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_material_catalog_only_returns_published_records(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    with TestingSessionLocal() as session:
        owner = User(
            email=f"material-owner-{uuid4().hex[:8]}@example.com",
            password_hash="not-used-in-this-test",
            display_name="资料管理员",
            role="admin",
        )
        learner = User(
            email=f"material-learner-{uuid4().hex[:8]}@example.com",
            password_hash="not-used-in-this-test",
            display_name="普通学员",
            role="learner",
        )
        session.add_all([owner, learner])
        session.flush()

        published = Material(
            module_code="LCR200J3",
            title="厨房设备专项检修作业指导书",
            category="作业指导书",
            status="published",
            created_by=owner.id,
        )
        draft = Material(
            module_code="25G",
            title="尚未审核的资料",
            category="作业指导书",
            status="draft",
            created_by=owner.id,
        )
        session.add_all([published, draft])
        session.flush()
        session.add(
            MaterialVersion(
                material_id=published.id,
                version_number=1,
                original_filename="guide.pdf",
                mime_type="application/pdf",
                byte_size=1024,
                sha256="a" * 64,
                storage_key=f"materials/{published.id}/v1.pdf",
                uploaded_by=owner.id,
            )
        )
        session.commit()
        admin_id = owner.id
        learner_id = learner.id

    response = client.get("/api/v1/materials?module_code=LCR200J3")
    assert response.status_code == 200
    records = response.json()
    assert len(records) == 1
    assert records[0]["title"] == "厨房设备专项检修作业指导书"
    assert records[0]["latest_version"] == 1
    assert "storage_key" not in records[0]

    admin_token = create_access_token(admin_id)
    admin_response = client.get(
        "/api/v1/admin/materials",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_response.status_code == 200
    assert len(admin_response.json()) == 2
    assert {item["status"] for item in admin_response.json()} == {"published", "draft"}

    learner_token = create_access_token(learner_id)
    learner_response = client.get(
        "/api/v1/admin/materials",
        headers={"Authorization": f"Bearer {learner_token}"},
    )
    assert learner_response.status_code == 403
