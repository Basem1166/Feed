import os
import boto3
import json
import requests
import traceback

print("🚀 Worker module loaded", flush=True)

try:
    from .database import add_post_to_feed
    print("✅ Database module imported", flush=True)
except Exception as e:
    print(f"❌ Failed to import database module: {e}", flush=True)
    print(traceback.format_exc(), flush=True)

sqs = boto3.client('sqs', region_name='eu-west-1')

QUEUE_URL        = os.getenv("SQS_QUEUE_URL", "https://sqs.eu-west-1.amazonaws.com/882945281384/feed-events.fifo")
POST_SERVICE_URL = os.getenv("POST_SERVICE_URL", "http://post-service:3001")

def poll_queue():
    print("Starting SQS Polling...", flush=True)
    while True:
        try:
            print("⏳ Waiting for messages...", flush=True)
            response = sqs.receive_message(
                QueueUrl=QUEUE_URL,
                MaxNumberOfMessages=10,
                WaitTimeSeconds=20,
                MessageAttributeNames=['All']
            )

            if 'Messages' not in response:
                print("📭 No messages received", flush=True)
                continue

            for msg in response['Messages']:
                try:
                    print(f"📨 Received message: {msg['Body']}", flush=True)

                    body       = json.loads(msg['Body'])
                    event_type = body.get("type")
                    post_id    = body.get("postId")
                    author_id  = body.get("authorId")

                    print(f"📋 Parsed: type={event_type} postId={post_id} authorId={author_id}", flush=True)

                    if event_type == "POST_CREATED":
                        # Step 1 — get followers from Post Service
                        print(f"📡 Fetching followers for author {author_id}", flush=True)
                        try:
                            resp = requests.get(
                                f"{POST_SERVICE_URL}/follow/{author_id}/followers",
                                timeout=5
                            )
                            resp.raise_for_status()
                            followers = resp.json().get("followers", [])
                            print(f"👥 Found {len(followers)} followers: {followers}", flush=True)
                        except requests.exceptions.RequestException as e:
                            print(f"❌ Failed to fetch followers from Post Service: {e}", flush=True)
                            raise  # don't delete message — let SQS retry

                        # Step 2 — fan out to each follower's feed in Redis
                        for follower_id in followers:
                            print(f"✍️  Writing post to feed:{follower_id}", flush=True)
                            try:
                                add_post_to_feed(
                                    follower_id,
                                    post_id,
                                    body.get("content"),
                                    author_id,
                                    body.get("timestamp")
                                )
                                print(f"✅ Written to feed:{follower_id}", flush=True)
                            except Exception as e:
                                print(f"❌ Failed to write to feed:{follower_id}: {e}", flush=True)
                                print(traceback.format_exc(), flush=True)
                                raise  # don't delete message — let SQS retry

                        print(f"🎉 Fan-out complete: post {post_id} → {len(followers)} followers", flush=True)

                    elif event_type == "POST_LIKED":
                        print(f"👍 POST_LIKED: post {post_id} by {body.get('actorId')}", flush=True)
                        # Feed Service can update like count in Redis here if needed

                    else:
                        print(f"⚠️  Unknown event type: {event_type} — skipping", flush=True)

                    # Only delete if everything succeeded
                    sqs.delete_message(
                        QueueUrl=QUEUE_URL,
                        ReceiptHandle=msg['ReceiptHandle']
                    )
                    print(f"🗑️  Deleted message from queue for {event_type} post {post_id}", flush=True)

                except Exception as e:
                    # Message NOT deleted — SQS will retry automatically
                    # After 3 retries it goes to DLQ
                    print(f"❌ FAILED processing message — will retry:", flush=True)
                    print(traceback.format_exc(), flush=True)

        except Exception as e:
            # Outer loop error — SQS receive failed or connection issue
            print(f"❌ OUTER LOOP ERROR:", flush=True)
            print(traceback.format_exc(), flush=True)
            import time
            time.sleep(5)  # wait before retrying to avoid hammering SQS