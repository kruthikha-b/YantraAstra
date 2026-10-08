FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency specifications and install
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source tree
COPY . /app/

ENV PYTHONPATH=/app
ENV PORT=5001

EXPOSE 5001

CMD ["python3", "-m", "backend.app"]
