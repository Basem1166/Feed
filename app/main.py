import httpx
from fastapi import FastAPI, HTTPException, Header
from .database import r

app = FastAPI()

# URL of the Auth Service in your EKS cluster (likely via K8s service name)
AUTH_SERVICE_URL = "http://auth-service.auth-namespace.svc.cluster.local/validate"

async def validate_token(token: str):
    # The Feed Service acts as a client to the Auth Service
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                AUTH_SERVICE_URL, 
                headers={"Authorization": f"Bearer {token}"}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid or expired token")
            return response.json() # Returns user data if valid
        except httpx.RequestError:
            raise HTTPException(status_code=503, detail="Auth Service unavailable")

@app.get("/feed/{user_id}")
async def get_feed(user_id: str, authorization: str = Header(None)):
    # if not authorization:
    #     raise HTTPException(status_code=401, detail="Authorization header missing")
    
    # # Extract JWT from "Bearer <token>"
    # token = authorization.split(" ")[1] if " " in authorization else authorization
    
    # # 1. VALIDATE: Call Auth Service [cite: 20, 21]
    # await validate_token(token)
    
    # 2. FETCH: Get data from Redis 
    post_ids = r.zrevrange(f"feed:{user_id}", 0, 19)
    return {"user_id": user_id, "feed": post_ids}