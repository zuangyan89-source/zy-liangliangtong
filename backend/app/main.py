import os
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Board, FaultLevelEntry, Material, MaterialVersion, User, VehicleModule
from app.schemas import LoginRequest, MaterialDraftCreate, RegisterRequest, TokenResponse, UserResponse
from app.security import create_access_token, decode_access_token, hash_password, verify_password

app = FastAPI(
    title="ZY 车辆亮亮通 API",
    version="0.6.0",
    description="由地勤组、乘务组、安全管理、故障等级四个板块组成的专业学习平台",
)
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
bearer_scheme = HTTPBearer(auto_error=False)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "zy-liangliangtong-api"}


@app.get("/api/v1/boards", tags=["catalog"])
def list_learning_boards(db: Session = Depends(get_db)) -> list[dict[str, str | int]]:
    boards = db.scalars(
        select(Board).where(Board.status == "active").order_by(Board.sort_order)
    ).all()
    return [
        {"code": item.code, "name": item.name, "description": item.description, "sort_order": item.sort_order}
        for item in boards
    ]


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


@app.get("/api/v1/materials", tags=["materials"])
def list_published_materials(
    db: Session = Depends(get_db),
    board_code: Annotated[str | None, Query(max_length=40)] = None,
    module_code: Annotated[str | None, Query(max_length=40)] = None,
    category: Annotated[str | None, Query(max_length=60)] = None,
) -> list[dict]:
    statement = (
        select(Material)
        .options(selectinload(Material.versions))
        .where(Material.status == "published")
    )
    if board_code:
        statement = statement.where(Material.board_code == board_code)
    if module_code:
        statement = statement.where(Material.module_code == module_code)
    if category:
        statement = statement.where(Material.category == category)
    materials = db.scalars(statement.order_by(Material.updated_at.desc()).limit(100)).all()
    return [
        {
            "id": item.id,
            "board_code": item.board_code,
            "module_code": item.module_code,
            "title": item.title,
            "category": item.category,
            "latest_version": item.versions[-1].version_number if item.versions else None,
            "updated_at": item.updated_at.isoformat() if item.updated_at else None,
        }
        for item in materials
    ]


@app.get("/api/v1/search", tags=["search"])
def search_materials(
    q: Annotated[str, Query(min_length=1, max_length=120)],
    db: Session = Depends(get_db),
    board_code: Annotated[str | None, Query(max_length=40)] = None,
) -> list[dict]:
    """Fuzzy substring search over published material titles and categories."""
    terms = [term.strip() for term in q.split() if term.strip()]
    statement = (
        select(Material)
        .options(selectinload(Material.versions))
        .where(Material.status == "published")
    )
    if board_code:
        statement = statement.where(Material.board_code == board_code)
    for term in terms:
        pattern = f"%{term}%"
        statement = statement.where(or_(
            Material.title.ilike(pattern),
            Material.category.ilike(pattern),
            Material.versions.any(MaterialVersion.extracted_text.ilike(pattern)),
        ))
    materials = db.scalars(statement.order_by(Material.updated_at.desc()).limit(50)).all()
    board_names = {
        "ground_staff": "地勤组",
        "train_crew": "乘务组",
        "safety_management": "安全管理",
        "fault_levels": "故障等级",
    }
    return [
        {
            "id": item.id,
            "board_code": item.board_code,
            "board_name": board_names.get(item.board_code, item.board_code),
            "module_code": item.module_code,
            "title": item.title,
            "category": item.category,
            "latest_version": item.versions[-1].version_number if item.versions else None,
        }
        for item in materials
    ]


@app.get("/api/v1/fault-levels", tags=["fault-levels"])
def search_fault_levels(
    db: Session = Depends(get_db),
    q: Annotated[str | None, Query(max_length=120)] = None,
    vehicle_scope: Annotated[str | None, Query(max_length=160)] = None,
) -> list[dict]:
    statement = select(FaultLevelEntry).where(
        FaultLevelEntry.board_code == "fault_levels",
        FaultLevelEntry.status == "published",
    )
    if q and q.strip():
        keyword = f"%{q.strip()}%"
        statement = statement.where(or_(
            FaultLevelEntry.title.ilike(keyword),
            FaultLevelEntry.symptoms.ilike(keyword),
            FaultLevelEntry.keywords.ilike(keyword),
            FaultLevelEntry.criteria.ilike(keyword),
        ))
    if vehicle_scope:
        statement = statement.where(FaultLevelEntry.vehicle_scope.ilike(f"%{vehicle_scope.strip()}%"))
    entries = db.scalars(statement.order_by(FaultLevelEntry.title).limit(100)).all()
    return [
        {
            "id": item.id,
            "title": item.title,
            "symptoms": item.symptoms,
            "keywords": item.keywords,
            "vehicle_scope": item.vehicle_scope,
            "system_scope": item.system_scope,
            "fault_level": item.fault_level,
            "criteria": item.criteria,
            "source_page": item.source_page,
        }
        for item in entries
    ]


@app.post("/api/v1/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["auth"])
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="该邮箱已注册")
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
        role="learner",
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="该邮箱已注册") from None
    db.refresh(user)
    return user


@app.post("/api/v1/auth/login", response_model=TokenResponse, tags=["auth"])
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="邮箱或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已停用")
    try:
        token = create_access_token(user.id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="服务端尚未配置登录密钥") from exc
    return TokenResponse(access_token=token)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="请先登录", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = decode_access_token(credentials.credentials)
        user_id = claims.get("sub")
        if not user_id:
            raise ValueError("Missing subject")
    except (jwt.InvalidTokenError, ValueError, RuntimeError):
        raise HTTPException(status_code=401, detail="登录凭证无效或已过期", headers={"WWW-Authenticate": "Bearer"}) from None
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="账号不可用")
    return user


def get_current_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="仅管理员可以访问")
    return current_user


@app.get("/api/v1/admin/materials", tags=["admin"])
def list_all_materials(
    _: Annotated[User, Depends(get_current_admin)],
    db: Session = Depends(get_db),
    board_code: Annotated[str | None, Query(max_length=40)] = None,
    module_code: Annotated[str | None, Query(max_length=40)] = None,
    material_status: Annotated[str | None, Query(alias="status", max_length=20)] = None,
) -> list[dict]:
    statement = select(Material).options(selectinload(Material.versions))
    if board_code:
        statement = statement.where(Material.board_code == board_code)
    if module_code:
        statement = statement.where(Material.module_code == module_code)
    if material_status:
        statement = statement.where(Material.status == material_status)
    materials = db.scalars(statement.order_by(Material.updated_at.desc()).limit(200)).all()
    return [
        {
            "id": item.id,
            "board_code": item.board_code,
            "module_code": item.module_code,
            "title": item.title,
            "category": item.category,
            "status": item.status,
            "versions": len(item.versions),
            "latest_version": item.versions[-1].version_number if item.versions else None,
            "updated_at": item.updated_at.isoformat() if item.updated_at else None,
        }
        for item in materials
    ]


@app.post("/api/v1/admin/materials", status_code=status.HTTP_201_CREATED, tags=["admin"])
def create_material_draft(
    payload: MaterialDraftCreate,
    current_admin: Annotated[User, Depends(get_current_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Create draft metadata; file upload and publication are separate reviewed steps."""
    board = db.get(Board, payload.board_code)
    if not board or board.status != "active":
        raise HTTPException(status_code=422, detail="板块不存在或已停用")
    if payload.module_code:
        module = db.scalar(
            select(VehicleModule).where(
                VehicleModule.code == payload.module_code,
                VehicleModule.status == "active",
            )
        )
        if not module:
            raise HTTPException(status_code=422, detail="车型模块不存在或已停用")

    material = Material(
        board_code=payload.board_code,
        module_code=payload.module_code,
        title=payload.title,
        category=payload.category,
        status="draft",
        created_by=current_admin.id,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return {
        "id": material.id,
        "board_code": material.board_code,
        "module_code": material.module_code,
        "title": material.title,
        "category": material.category,
        "status": material.status,
    }


@app.get("/api/v1/auth/me", response_model=UserResponse, tags=["auth"])
def get_profile(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    return current_user
