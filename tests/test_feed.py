import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch
from app.main import app

client = TestClient(app)

# Use patch here to stop the app from connecting to Redis during the unauthorized test
@patch('app.main.get_redis_client')
def test_get_feed_success(mock_get_redis, client):
    # Create a mock Redis instance
    mock_redis = MagicMock()
    # Make the function return your mock instance
    mock_get_redis.return_value = mock_redis
    
    # Setup what zrevrange should return
    mock_redis.zrevrange.return_value = [b'{"post_id": "123", "content": "hello"}']
    
    response = client.get("/feed/3", headers={"Authorization": "Bearer ..."})
    assert response.status_code == 200

from unittest.mock import MagicMock, patch

@patch("app.main.validate_token")
@patch("app.main.get_redis_client")
def test_get_feed_success(mock_get_redis, mock_validate):
    """Verify feed retrieval when Auth and Redis are mocked."""
    
    # 1. Setup the Auth mock
    mock_validate.return_value = {"status": "valid", "user_id": "user123"}
    
    # 2. CREATE the mock Redis instance
    mock_redis = MagicMock()
    
    # 3. Tell the patched factory to return this mock instance
    mock_get_redis.return_value = mock_redis
    
    # 4. Now you can safely define behavior for mock_redis
    mock_redis.zrevrange.return_value = [b"post_1", b"post_2"]
    
    headers = {"Authorization": "Bearer fake_token"}
    response = client.get("/feed/user123", headers=headers)
    
    assert response.status_code == 200
    assert response.json()["feed"] == ["post_1", "post_2"]


@patch("app.main.validate_token")
@patch("app.main.get_redis_client")
def test_get_feed_user_mismatch_returns_forbidden(mock_get_redis, mock_validate):
    mock_validate.return_value = {"status": "valid", "user_id": "user123"}

    mock_redis = MagicMock()
    mock_get_redis.return_value = mock_redis

    headers = {"Authorization": "Bearer fake_token"}
    response = client.get("/feed/other-user", headers=headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "Forbidden: user ID mismatch"