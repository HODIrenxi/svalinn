FROM python:3.11-slim

WORKDIR /app

# Copy project files
COPY pyproject.toml .
COPY *.py .

# Install Python dependencies
RUN pip install --no-cache-dir .

# Expose proxy port
EXPOSE 8080

# Health check using Python instead of curl
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

# Run the server
CMD ["python", "server.py"]
