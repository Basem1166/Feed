import os
import boto3
import json
from .database import add_post_to_feed

sqs = boto3.client('sqs', region_name='us-east-1')
QUEUE_URL = os.getenv("SQS_QUEUE_URL")

def poll_queue():
    while True:
        response = sqs.receive_message(
            QueueUrl=QUEUE_URL,
            MaxNumberOfMessages=10,
            WaitTimeSeconds=20
        )
        
        if 'Messages' in response:
            for msg in response['Messages']:
                body = json.loads(msg['Body'])
                # Assuming the event contains: post_id, author_id, followers_list
                for follower_id in body['followers']:
                    add_post_to_feed(follower_id, body['post_id'], body['timestamp'])
                
                # Delete message after processing
                sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg['ReceiptHandle'])