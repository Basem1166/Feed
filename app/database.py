import redis
import os
import json
from datetime import datetime

# Move the host to a variable, but don't connect yet
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")

def get_redis_client():
    return redis.Redis(
        host=REDIS_HOST, 
        port=6379, 
        decode_responses=True, 
        socket_timeout=2, 
        socket_connect_timeout=2,
        ssl=True,
        ssl_cert_reqs=None,
        retry_on_timeout=True
    )

def add_post_to_feed(user_id, post_id, content, author_id, timestamp):
    # Move the connection INSIDE the function
    print(f"🔗 Connecting to Redis at {REDIS_HOST}...", flush=True)
    
    try:
        r = get_redis_client()

        print(f"📝 Adding post {post_id} to feed: {user_id}", flush=True)
        
        # We store the whole JSON string so the Feed API doesn't have to query RDS later
        post_data = json.dumps({
            "post_id": post_id,
            "content": content,
            "author_id": author_id,
            "timestamp": timestamp
        })

        # Score by post timestamp so feed ordering reflects real publish time.
        try:
            score = float(timestamp)
        except (TypeError, ValueError):
            try:
                score = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00")).timestamp()
            except ValueError as exc:
                raise ValueError(f"Invalid timestamp format: {timestamp}") from exc

        r.zadd(f"feed:{user_id}", {post_data: score})
        
        r.zremrangebyrank(f"feed:{user_id}", 0, -101)
        print(f"✅ Success for user {user_id}", flush=True)

    except Exception as e:
        print(f"❌ Redis Connection/Write Error: {e}", flush=True)
        raise