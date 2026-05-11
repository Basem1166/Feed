import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)

# Use patch here to stop the app from connecting to Redis during the unauthorized test
@patch("app.main.r") 
def test_get_feed_no_auth(mock_redis):
    """Verify that the API rejects requests without a token."""
    # Even if we don't use mock_redis in the test, patching it 
    # prevents the app from trying to connect to localhost:6379
    response = client.get("/feed/user123")
    assert response.status_code == 401
    assert response.json()["detail"] == "Authorization header missing"

@patch("app.main.validate_token")
@patch("app.main.r")
def test_get_feed_success(mock_redis, mock_validate):
    """Verify feed retrieval when Auth and Redis are mocked."""
    mock_validate.return_value = {"status": "valid", "user_id": "user123"}
    mock_redis.zrevrange.return_value = [b"post_1", b"post_2"]
    
    headers = {"Authorization": "Bearer fake_token"}
    response = client.get("/feed/user123", headers=headers)
    
    assert response.status_code == 200
    assert response.json()["feed"] == ["post_1", "post_2"]