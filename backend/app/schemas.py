from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    display_name: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600


class MaterialDraftCreate(BaseModel):
    board_code: str = Field(min_length=1, max_length=40)
    module_code: str | None = Field(default=None, max_length=40)
    title: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=60)

    @field_validator("board_code", "module_code", "title", "category")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("字段不能为空")
        return cleaned
