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

@patch("app.main.validate_token")
@patch("app.main.get_redis_client")
def test_get_feed_success(mock_get_redis, mock_validate):
    """Verify feed retrieval when Auth and Redis are mocked."""
    mock_validate.return_value = {"status": "valid", "user_id": "user123"}
    mock_redis.zrevrange.return_value = [b"post_1", b"post_2"]
    
    headers = {"Authorization": "Bearer fake_token"}
    response = client.get("/feed/user123", headers=headers)
    
    assert response.status_code == 200
    assert response.json()["feed"] == ["post_1", "post_2"]