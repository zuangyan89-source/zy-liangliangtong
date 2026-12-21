from collections.abc import Generator
from io import BytesIO
from uuid import uuid4

from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app, get_private_storage
from app.models import Board, FaultLevelEntry, Material, MaterialPage, MaterialVersion, User, VehicleModule
from app.security import create_access_token, hash_password

test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)


def override_get_db() -> Generator[Session, None, None]:
    with TestingSessionLocal() as session:
        yield session


Base.metadata.create_all(bind=test_engine)
with TestingSessionLocal() as session:
    session.add_all([
        Board(code="ground_staff", name="地勤组", description="地勤学习资料与题库", sort_order=1),
        Board(code="train_crew", name="乘务组", description="乘务作业指导书与题库", sort_order=2),
        Board(code="safety_management", name="安全管理", description="安全资料与红线管理办法", sort_order=3),
        Board(code="fault_levels", name="故障等级", description="故障等级查找", sort_order=4),
    ])
    session.add_all([
        VehicleModule(code="LCR200J3", name="LCR200J3 型动力集中动车组", description="动力集中动车组专业知识学习模块"),
        VehicleModule(code="25G", name="25G 型普速客车", description="普速客车专业知识学习模块"),
    ])
    session.commit()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)



class MemoryObjectStorage:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}

    def put_object(self, key: str, body: bytes, content_type: str) -> None:
        self.objects[key] = (body, content_type)

    def delete_object(self, key: str) -> None:
        self.objects.pop(key, None)


def make_test_pdf(page_count: int = 2) -> bytes:
    writer = PdfWriter()
    for _ in range(page_count):
        writer.add_blank_page(width=300, height=400)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()



def test_pdf_upload_fails_closed_without_private_storage_configuration(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    for name in ("S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY"):
        monkeypatch.delenv(name, raising=False)
    with TestingSessionLocal() as session:
        admin = User(
            email=f"no-storage-admin-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="管理员",
            role="admin",
        )
        session.add(admin)
        session.flush()
        material = Material(
            board_code="ground_staff",
            module_code="LCR200J3",
            title="未配置存储的资料",
            category="作业指导书",
            status="draft",
            created_by=admin.id,
        )
        session.add(material)
        session.commit()
        admin_id, material_id = admin.id, material.id

    response = client.post(
        f"/api/v1/admin/materials/{material_id}/versions",
        headers={"Authorization": f"Bearer {create_access_token(admin_id)}"},
        files={"file": ("guide.pdf", make_test_pdf(), "application/pdf")},
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "私有对象存储尚未配置"


def test_admin_pdf_upload_persists_private_object_and_page_provenance(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    with TestingSessionLocal() as session:
        admin = User(
            email=f"pdf-admin-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="资料管理员",
            role="admin",
        )
        session.add(admin)
        session.flush()
        material = Material(
            board_code="ground_staff",
            module_code="LCR200J3",
            title="测试 PDF 资料",
            category="作业指导书",
            status="draft",
            created_by=admin.id,
        )
        session.add(material)
        session.commit()
        admin_id, material_id = admin.id, material.id

    storage = MemoryObjectStorage()
    monkeypatch.setitem(app.dependency_overrides, get_private_storage, lambda: storage)
    response = client.post(
        f"/api/v1/admin/materials/{material_id}/versions",
        headers={"Authorization": f"Bearer {create_access_token(admin_id)}"},
        files={"file": ("../guide.pdf", make_test_pdf(3), "application/pdf")},
    )
    assert response.status_code == 201
    result = response.json()
    assert result["version_number"] == 1
    assert result["original_filename"] == "guide.pdf"
    assert result["page_count"] == 3
    assert result["status"] == "draft"
    assert "storage_key" not in result
    assert len(storage.objects) == 1

    with TestingSessionLocal() as session:
        version = session.scalar(
            select(MaterialVersion).where(MaterialVersion.material_id == material_id)
        )
        assert version is not None
        assert version.sha256 == result["sha256"]
        pages = session.scalars(
            select(MaterialPage)
            .where(MaterialPage.version_id == version.id)
            .order_by(MaterialPage.page_number)
        ).all()
        assert [page.page_number for page in pages] == [1, 2, 3]
        assert all(page.extracted_text == "" for page in pages)


def test_pdf_upload_rejects_non_admin_and_invalid_file(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    with TestingSessionLocal() as session:
        learner = User(
            email=f"pdf-learner-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="普通职工",
            role="learner",
        )
        admin = User(
            email=f"pdf-check-admin-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="管理员",
            role="admin",
        )
        session.add_all([learner, admin])
        session.flush()
        material = Material(
            board_code="ground_staff",
            module_code="25G",
            title="待上传资料",
            category="专业知识资料",
            status="draft",
            created_by=admin.id,
        )
        session.add(material)
        session.commit()
        learner_id, admin_id, material_id = learner.id, admin.id, material.id

    storage = MemoryObjectStorage()
    monkeypatch.setitem(app.dependency_overrides, get_private_storage, lambda: storage)
    url = f"/api/v1/admin/materials/{material_id}/versions"
    denied = client.post(
        url,
        headers={"Authorization": f"Bearer {create_access_token(learner_id)}"},
        files={"file": ("guide.pdf", make_test_pdf(), "application/pdf")},
    )
    assert denied.status_code == 403
    bad_mime = client.post(
        url,
        headers={"Authorization": f"Bearer {create_access_token(admin_id)}"},
        files={"file": ("guide.pdf", make_test_pdf(), "text/plain")},
    )
    assert bad_mime.status_code == 415
    bad_content = client.post(
        url,
        headers={"Authorization": f"Bearer {create_access_token(admin_id)}"},
        files={"file": ("fake.pdf", b"not a PDF", "application/pdf")},
    )
    assert bad_content.status_code == 422
    assert storage.objects == {}


def test_pdf_upload_requires_draft_material(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    with TestingSessionLocal() as session:
        admin = User(
            email=f"published-admin-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="管理员",
            role="admin",
        )
        session.add(admin)
        session.flush()
        material = Material(
            board_code="train_crew",
            module_code=None,
            title="已发布资料",
            category="作业指导书",
            status="published",
            created_by=admin.id,
        )
        session.add(material)
        session.commit()
        admin_id, material_id = admin.id, material.id

    storage = MemoryObjectStorage()
    monkeypatch.setitem(app.dependency_overrides, get_private_storage, lambda: storage)
    response = client.post(
        f"/api/v1/admin/materials/{material_id}/versions",
        headers={"Authorization": f"Bearer {create_access_token(admin_id)}"},
        files={"file": ("guide.pdf", make_test_pdf(), "application/pdf")},
    )
    assert response.status_code == 409
    assert storage.objects == {}


def test_health_check() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_four_learning_boards_are_returned_in_order() -> None:
    response = client.get("/api/v1/boards")
    assert response.status_code == 200
    assert [item["code"] for item in response.json()] == [
        "ground_staff", "train_crew", "safety_management", "fault_levels"
    ]


def test_vehicle_modules_are_read_from_database() -> None:
    response = client.get("/api/v1/modules")
    assert response.status_code == 200
    assert {item["code"] for item in response.json()} == {"LCR200J3", "25G"}


def test_admin_login_and_profile(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    email = f"admin-{uuid4().hex[:10]}@example.com"
    with TestingSessionLocal() as session:
        admin = User(
            email=email,
            password_hash=hash_password("SafeAdminPassphrase2026"),
            display_name="系统管理员",
            role="admin",
        )
        session.add(admin)
        session.commit()
        admin_id = admin.id

    login = client.post("/api/v1/auth/login", json={"email": email, "password": "SafeAdminPassphrase2026"})
    assert login.status_code == 200
    profile = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert profile.status_code == 200
    assert profile.json()["id"] == admin_id
    assert profile.json()["role"] == "admin"
    assert "password_hash" not in profile.json()


def test_public_self_registration_is_disabled() -> None:
    response = client.post("/api/v1/auth/register", json={
        "email": "staff@example.com", "password": "SafePassphrase2026", "display_name": "职工"
    })
    assert response.status_code == 404


def test_non_admin_user_cannot_obtain_interactive_login(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    email = f"legacy-{uuid4().hex[:8]}@example.com"
    with TestingSessionLocal() as session:
        session.add(User(
            email=email,
            password_hash=hash_password("LegacyPassphrase2026"),
            display_name="历史普通账号",
            role="learner",
        ))
        session.commit()

    response = client.post("/api/v1/auth/login", json={
        "email": email, "password": "LegacyPassphrase2026"
    })
    assert response.status_code == 403

def test_profile_requires_login() -> None:
    assert client.get("/api/v1/auth/me").status_code == 401


def test_material_catalog_is_scoped_to_board_and_only_published(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    with TestingSessionLocal() as session:
        owner = User(email=f"owner-{uuid4().hex[:8]}@example.com", password_hash="not-used", display_name="管理员", role="admin")
        learner = User(email=f"learner-{uuid4().hex[:8]}@example.com", password_hash="not-used", display_name="学员", role="learner")
        session.add_all([owner, learner])
        session.flush()
        published = Material(
            board_code="ground_staff", module_code="LCR200J3",
            title="LCR200J3 专项检修作业指导书", category="作业指导书",
            status="published", created_by=owner.id,
        )
        draft = Material(
            board_code="train_crew", module_code=None,
            title="乘务组待审核资料", category="动集作业指导书",
            status="draft", created_by=owner.id,
        )
        session.add_all([published, draft])
        session.flush()
        session.add(MaterialVersion(
            material_id=published.id, version_number=1, original_filename="guide.pdf",
            mime_type="application/pdf", byte_size=1024, sha256="a" * 64,
            storage_key=f"materials/{published.id}/v1.pdf", uploaded_by=owner.id,
        ))
        session.commit()
        admin_id, learner_id, published_id = owner.id, learner.id, published.id

    response = client.get("/api/v1/materials?board_code=ground_staff&module_code=LCR200J3")
    assert response.status_code == 200
    published_result = next(item for item in response.json() if item["id"] == published_id)
    assert published_result["board_code"] == "ground_staff"
    assert published_result["latest_version"] == 1
    assert "storage_key" not in published_result

    admin_response = client.get(
        "/api/v1/admin/materials?board_code=train_crew",
        headers={"Authorization": f"Bearer {create_access_token(admin_id)}"},
    )
    assert admin_response.status_code == 200
    assert len(admin_response.json()) == 1
    assert admin_response.json()[0]["status"] == "draft"

    learner_response = client.get(
        "/api/v1/admin/materials",
        headers={"Authorization": f"Bearer {create_access_token(learner_id)}"},
    )
    assert learner_response.status_code == 403



def test_fault_level_search_returns_only_published_source_tracked_entries() -> None:
    with TestingSessionLocal() as session:
        published = FaultLevelEntry(
            title="测试故障等级条目",
            symptoms="测试车辆出现某种故障现象",
            keywords="测试关键词",
            vehicle_scope="LCR200J3",
            system_scope="测试系统",
            fault_level="待正式资料核定",
            criteria="此处仅为自动化测试数据",
            source_page="测试页",
            status="published",
        )
        draft = FaultLevelEntry(
            title="不应公开的草稿",
            symptoms="草稿故障",
            keywords="草稿",
            fault_level="未审核",
            criteria="草稿依据",
            status="draft",
        )
        session.add_all([published, draft])
        session.commit()

    response = client.get("/api/v1/fault-levels?q=测试关键词")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "测试故障等级条目"
    assert response.json()[0]["source_page"] == "测试页"
    assert client.get("/api/v1/fault-levels?q=草稿").json() == []



def test_fuzzy_material_search_matches_titles_and_categories_only_when_published() -> None:
    with TestingSessionLocal() as session:
        admin = User(
            email=f"search-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="资料管理员",
            role="admin",
        )
        session.add(admin)
        session.flush()
        limit_doc = Material(
            board_code="ground_staff",
            module_code="LCR200J3",
            title="LCR200J3 运用限度表",
            category="检修限度",
            status="published",
            created_by=admin.id,
        )
        rule_doc = Material(
            board_code="safety_management",
            title="安全生产红线管理办法",
            category="管理办法",
            status="published",
            created_by=admin.id,
        )
        hidden_doc = Material(
            board_code="safety_management",
            title="内部待审核限度草稿",
            category="限度",
            status="draft",
            created_by=admin.id,
        )
        session.add_all([limit_doc, rule_doc, hidden_doc])
        session.commit()

    limits = client.get("/api/v1/search?q=限度")
    assert limits.status_code == 200
    assert any(item["title"] == "LCR200J3 运用限度表" for item in limits.json())
    assert all(item["title"] != "内部待审核限度草稿" for item in limits.json())

    rules = client.get("/api/v1/search?q=红线管理办法")
    assert rules.status_code == 200
    assert len(rules.json()) == 1
    assert rules.json()[0]["board_name"] == "安全管理"

    scoped = client.get("/api/v1/search?q=限度&board_code=ground_staff")
    assert scoped.status_code == 200
    assert all(item["board_code"] == "ground_staff" for item in scoped.json())


def test_fuzzy_material_search_can_match_indexed_pdf_text() -> None:
    with TestingSessionLocal() as session:
        admin = User(
            email=f"pdf-search-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="资料管理员",
            role="admin",
        )
        session.add(admin)
        session.flush()
        material = Material(
            board_code="ground_staff",
            module_code="LCR200J3",
            title="专项检修指导书",
            category="作业指导书",
            status="published",
            created_by=admin.id,
        )
        session.add(material)
        session.flush()
        session.add(MaterialVersion(
            material_id=material.id,
            version_number=1,
            original_filename="inspection.pdf",
            mime_type="application/pdf",
            byte_size=2048,
            sha256="b" * 64,
            storage_key=f"materials/{material.id}/v1.pdf",
            uploaded_by=admin.id,
            extracted_text="轮对踏面擦伤运用限度应按正式技术文件核对",
        ))
        session.commit()

    response = client.get("/api/v1/search?q=轮对踏面擦伤")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "专项检修指导书"


def test_admin_can_create_only_unpublished_material_drafts(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    with TestingSessionLocal() as session:
        admin = User(
            email=f"draft-admin-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="资料管理员",
            role="admin",
        )
        learner = User(
            email=f"draft-learner-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="普通学员",
            role="learner",
        )
        session.add_all([admin, learner])
        session.commit()
        admin_id, learner_id = admin.id, learner.id

    payload = {
        "board_code": "ground_staff",
        "module_code": "LCR200J3",
        "title": "新建检修作业指导书",
        "category": "作业指导书",
    }
    assert client.post("/api/v1/admin/materials", json=payload).status_code == 401

    learner_response = client.post(
        "/api/v1/admin/materials",
        json=payload,
        headers={"Authorization": f"Bearer {create_access_token(learner_id)}"},
    )
    assert learner_response.status_code == 403

    admin_response = client.post(
        "/api/v1/admin/materials",
        json=payload,
        headers={"Authorization": f"Bearer {create_access_token(admin_id)}"},
    )
    assert admin_response.status_code == 201
    created = admin_response.json()
    assert created["status"] == "draft"
    assert created["title"] == payload["title"]
    assert created["id"]

    # A draft must never appear in the learner-facing catalog or fuzzy search.
    assert all(item["id"] != created["id"] for item in client.get("/api/v1/materials").json())
    assert all(item["id"] != created["id"] for item in client.get("/api/v1/search?q=新建检修").json())


def test_admin_draft_creation_rejects_unknown_board_or_module(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-secret-key-with-sufficient-length")
    with TestingSessionLocal() as session:
        admin = User(
            email=f"invalid-draft-{uuid4().hex[:8]}@example.com",
            password_hash="not-used",
            display_name="管理员",
            role="admin",
        )
        session.add(admin)
        session.commit()
        admin_id = admin.id

    headers = {"Authorization": f"Bearer {create_access_token(admin_id)}"}
    base_payload = {"title": "测试资料", "category": "作业指导书"}
    bad_board = client.post(
        "/api/v1/admin/materials",
        json={**base_payload, "board_code": "unknown"},
        headers=headers,
    )
    assert bad_board.status_code == 422

    bad_module = client.post(
        "/api/v1/admin/materials",
        json={**base_payload, "board_code": "ground_staff", "module_code": "unknown"},
        headers=headers,
    )
    assert bad_module.status_code == 422
