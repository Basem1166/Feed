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
                for msg in response['Messages']:
                    try:
                        body = json.loads(msg['Body'])
                        event_type = body.get("type")
                        post_id = body.get("postId")
                        print(f"Received {event_type} for post {post_id}", flush=True)
                        # Logic: If a post is created, we need to push it to followers
                        if event_type == "POST_CREATED":
                            # In a real app, you'd fetch followers from RDS here
                            # For now, let's assume 'actorId' is the person to update
                            add_post_to_feed(body['actorId'], post_id, body['timestamp'])
                        
                        # 2. Critical: Always delete from SQS after success
                        sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg['ReceiptHandle'])
                        print(f"Processed {event_type} for post {post_id}",flush=True)
                        
                    except Exception as e:
                        print(f"Error processing message: {e}",flush=True)
        except Exception as e:
            print(f"Error occurred while polling SQS: {e}",flush=True)