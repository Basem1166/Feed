import httpx
import threading 
from fastapi import FastAPI, HTTPException, Header
from contextlib import asynccontextmanager
from .database import get_redis_client
from .consumer import poll_queue 

# Logic to run on startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start SQS Poller in a background thread
    # daemon=True ensures the thread dies when the main process stops
    worker_thread = threading.Thread(target=poll_queue, daemon=True)
    worker_thread.start()
    print("SQS Worker started in background...")
    yield
    print("Shutting down...")

app = FastAPI(lifespan=lifespan)

AUTH_SERVICE_URL = "http://auth-service/validate"

async def validate_token(token: str):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                AUTH_SERVICE_URL, 
                headers={"Authorization": f"Bearer {token}"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid token")
            return response.json() 
        except httpx.RequestError:
            raise HTTPException(status_code=503, detail="Auth Service unavailable")

@app.get("/feed/{user_id}")
async def get_feed(user_id: str, authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    token = authorization.split(" ")[1] if " " in authorization else authorization
    
    # 1. VALIDATE: Call Auth Service
    user_data = await validate_token(token)

    validated_user_id = str(user_data.get("user_id", ""))
    if validated_user_id != str(user_id):
        raise HTTPException(status_code=403, detail="Forbidden: user ID mismatch")
    
    # 2. FETCH: Get data from Redis 
    # This pulls the latest 20 post IDs
    r = get_redis_client()
    post_ids = r.zrevrange(f"feed:{user_id}", 0, 19)
    
    return {
        "user_id": user_id, 
        "feed": post_ids,
        "count": len(post_ids)
    }