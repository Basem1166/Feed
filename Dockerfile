# Stage 1: Build stage
FROM python:3.11-slim as builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# Install directly into a specific folder we control
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: Runtime stage
FROM python:3.11-slim
WORKDIR /app

# Copy the actual library files into the standard system path
COPY --from=builder /install /usr/local
COPY . .

# Standard Python behavior
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# Now 'httpx' is in /usr/local/lib/python3.11/site-packages, 
# which Python looks at by default! No PYTHONPATH needed.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]