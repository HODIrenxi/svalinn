FROM python:3.11-slim

WORKDIR /app

# Install Docker client
RUN pip install --no-cache-dir \
    docker>=7.0.0 \
    structlog>=24.1.0

# Copy watchdog code
COPY watchdog.py .

# Run as daemon
CMD ["python", "-u", "watchdog.py"]
