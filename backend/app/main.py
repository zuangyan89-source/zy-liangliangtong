from fastapi import FastAPI

app = FastAPI(
    title="ZY 车辆亮亮通 API",
    version="0.1.0",
    description="动客车专业知识学习平台 API（开发骨架）",
)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "zy-liangliangtong-api"}


@app.get("/api/v1/modules", tags=["modules"])
def list_vehicle_modules() -> list[dict[str, str]]:
    """Temporary seed response; will be replaced by database-backed records."""
    return [
        {
            "code": "LCR200J3",
            "name": "LCR200J3 型动力集中动车组",
        },
        {
            "code": "25G",
            "name": "25G 型普速客车",
        },
    ]
