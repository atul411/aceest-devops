FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY app.py .
COPY test_app.py .

# Expose Flask port
EXPOSE 5000

# Default: run the Flask app
CMD ["python", "app.py"]
