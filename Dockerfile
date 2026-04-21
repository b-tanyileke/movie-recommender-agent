# 1. Start with a lightweight, official Python image
FROM python:3.11-slim

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Copy just the requirements first (this makes rebuilding faster)
COPY requirements.txt .

# 4. Install the dependencies
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the rest of application code into the container
COPY . .

# 6. Expose the ports we will need (8000 for API, 8501 for UI, 6006 for Phoenix)
EXPOSE 8000 8501 6006