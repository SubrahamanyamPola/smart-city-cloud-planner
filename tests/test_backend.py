from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_submit_plan_validation():
    response = client.post('/api/plan', json={'city': 'Dublin', 'budget_eur': 0, 'days': 2, 'interests': []})
    assert response.status_code == 422
