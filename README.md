# Feed Microservice (Cloud)

FastAPI-based feed service that:
- Consumes `POST_CREATED` events from AWS SQS
- Fans out posts to followers in Redis sorted feeds
- Exposes a feed read API for clients
- Is containerized with Docker and deployed to EKS via GitHub Actions

## Project Structure

```text
.
├── app/
│   ├── main.py         # FastAPI app and /feed endpoint
│   ├── consumer.py     # SQS polling worker
│   └── database.py     # Redis client + feed write logic
├── k8s/
│   ├── deployment.yaml # Feed service deployment (2 replicas)
│   └── service.yaml    # LoadBalancer service
├── tests/
│   └── test_feed.py    # API tests
├── Dockerfile
├── requirements.txt
└── .github/workflows/deploy.yml
```

## Tech Stack

- Python 3.11
- FastAPI + Uvicorn
- Redis
- AWS SQS (boto3)
- Docker
- Kubernetes (EKS)
- GitHub Actions (CI/CD)

## How It Works

1. On service startup, a background thread starts `poll_queue()` from `app/consumer.py`.
2. The consumer pulls events from SQS (`feed-events.fifo`).
3. For each `POST_CREATED` event:
   - Post is added to author feed.
   - Post is fanned out to each follower feed.
4. Feed data is stored in Redis sorted sets keyed as `feed:{user_id}`.
5. API `GET /feed/{user_id}` returns the latest 20 feed entries.

## Prerequisites

- Python 3.11+
- Redis instance reachable from this service
- AWS credentials configured (for SQS access)

## Local Development

### 1) Install dependencies

```bash
pip install -r requirements.txt
```

### 2) Set environment variables

```bash
# Required for Redis reads/writes
export REDIS_HOST=localhost

# Required for SQS consumer
export SQS_QUEUE_URL=https://sqs.eu-west-1.amazonaws.com/<account-id>/feed-events.fifo
```

On Windows PowerShell:

```powershell
$env:REDIS_HOST="localhost"
$env:SQS_QUEUE_URL="https://sqs.eu-west-1.amazonaws.com/<account-id>/feed-events.fifo"
```

### 3) Run the API

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## API

### GET `/feed/{user_id}`

Returns the latest feed entries for a user.

Headers:
- `Authorization: Bearer <token>`

Example:

```bash
curl -H "Authorization: Bearer <token>" http://localhost:8000/feed/user123
```

Example response:

```json
{
  "user_id": "user123",
  "feed": [
    "{\"post_id\":\"p1\",\"content\":\"Hello\",\"author_id\":\"a1\",\"timestamp\":\"2026-05-12T10:00:00Z\"}"
  ],
  "count": 1
}
```

## Run Tests

```bash
python -m pytest tests/
```

## Docker

Build image:

```bash
docker build -t feed-service:local .
```

Run container:

```bash
docker run --rm -p 8000:8000 \
  -e REDIS_HOST=<your-redis-host> \
  -e SQS_QUEUE_URL=<your-sqs-url> \
  feed-service:local
```

## Kubernetes (EKS)

Apply manifests:

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

Restart deployment after updates:

```bash
kubectl rollout restart deployment/feed-service
```

Check status:

```bash
kubectl get pods -l app=feed-service
kubectl get svc feed-service
```

## CI/CD

GitHub Actions workflow: `.github/workflows/deploy.yml`

Pipeline on push to `main`:
1. Run tests
2. Build and push Docker image to ECR
3. Deploy to EKS (`kubectl apply` + rollout restart)

Required GitHub secrets:
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`

## Notes

- Redis connections are configured with SSL enabled in `app/database.py`.
- The consumer runs continuously in a daemon thread inside the API process.
