import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app

client = TestClient(app)

def test_get_feed_no_auth():
    """Verify that the API rejects requests without a token."""
    response = client.get("/feed/user123")
    assert response.status_code == 401 [cite: 20]
    assert response.json()["detail"] == "Authorization header missing"

@patch("app.main.validate_token")
@patch("app.main.r")
def test_get_feed_success(mock_redis, mock_validate):
    """Verify feed retrieval when Auth and Redis are working."""
    # Mock Auth to return success
    mock_validate.return_value = {"status": "valid"}
    
    # Mock Redis to return a list of post IDs
    mock_redis.zrevrange.return_value = ["post_1", "post_2"]
    
    headers = {"Authorization": "Bearer fake_token"}
    response = client.get("/feed/user123", headers=headers)
    
    assert response.status_code == 200
    assert response.json()["feed"] == ["post_1", "post_2"]
    mock_redis.zrevrange.assert_called_once_with("feed:user123", 0, 19)