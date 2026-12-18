from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_vehicle_modules_seed() -> None:
    response = client.get("/api/v1/modules")
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()}
    assert codes == {"LCR200J3", "25G"}
