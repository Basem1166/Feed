import os
import boto3
import json
# Assuming this handles your Redis/RDS logic
from .database import add_post_to_feed 

# 1. Match the region from Rehab's message
sqs = boto3.client('sqs', region_name='eu-west-1') 
QUEUE_URL = os.getenv("SQS_QUEUE_URL", "https://sqs.eu-west-1.amazonaws.com/882945281384/feed-events.fifo")

def poll_queue():
    print("Starting SQS Polling...")
    while True:
        try:
            print("!!! WORKER THREAD IS STARTING NOW !!!", flush=True)
            response = sqs.receive_message(
                QueueUrl=QUEUE_URL,
                MaxNumberOfMessages=1, 
                WaitTimeSeconds=5,
                MessageAttributeNames=['All']
            )
            
            if 'Messages' in response:
                # Inside your message loop in consumer.py
                for msg in response['Messages']:
                    try:
                        body = json.loads(msg['Body'])
                        event_type = body.get("type")
                        post_id = body.get("postId")
                        # Extract the missing pieces:
                        author_id = body.get("authorId")
                        content = body.get("content", "")
                        timestamp = body.get("timestamp")

                        if event_type == "POST_CREATED":
                            print(f"🚀 Processing POST_CREATED for post {post_id}", flush=True)
                            
                            # NOW PASS ALL 5 ARGUMENTS IN THE CORRECT ORDER:
                            # 1. user_id (follower), 2. post_id, 3. content, 4. author_id, 5. timestamp
                            add_post_to_feed(author_id, post_id, content, author_id, timestamp)
                            
                            print(f"✅ Successfully processed post {post_id}", flush=True)

                        sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg['ReceiptHandle'])

                    except Exception as e:
                        print(f"❌ Error processing message: {e}", flush=True)
        except Exception as e:
            print(f"Error occurred while polling SQS: {e}",flush=True)