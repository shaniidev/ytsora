FROM python:3.13-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY pyproject.toml .
COPY ytsora.py .

# Install the package
RUN pip install --no-cache-dir .

# Create data directory for outputs
RUN mkdir -p /app/data

# Set working directory
WORKDIR /app

# Default command
ENTRYPOINT ["ytsora"]

