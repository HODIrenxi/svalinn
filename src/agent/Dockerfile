FROM python:3.11-slim

WORKDIR /app

# Install HTTP client
RUN pip install --no-cache-dir httpx>=0.26.0

# Copy simulator
COPY simulator.py .

# Run simulator
CMD ["python", "-u", "simulator.py"]
