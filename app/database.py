import redis
import os

# Using Amazon ElastiCache (Redis) environment variables
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
r = redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True)

def add_post_to_feed(user_id, post_id, timestamp):
    # Key format: feed:user_123
    # ZADD provides native idempotency
    r.zadd(f"feed:{user_id}", {post_id: timestamp})
    
    # Optional: Keep only the latest 100 posts to save memory
    r.zremrangebyrank(f"feed:{user_id}", 0, -101)