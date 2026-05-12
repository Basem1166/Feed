import redis
import os
import json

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

        # Score it by the timestamp (converted to float if needed)
        # For simple sorting, use time.time() or parse your timestamp string
        r.zadd(f"feed:{user_id}", {post_data: 1620000000}) # Replace with actual score
        
        r.zremrangebyrank(f"feed:{user_id}", 0, -101)
        print(f"✅ Success for user {user_id}", flush=True)

    except Exception as e:
        print(f"❌ Redis Connection/Write Error: {e}", flush=True)
        raise