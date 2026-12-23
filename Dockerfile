# Use the official Python image as the base image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Copy only the requirements file first (for better caching)
COPY requirements.txt .

# Install dependencies in a single RUN command to reduce layers.
# gunicorn and eventlet are pinned in requirements.txt; don't install them here as well.
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy the application code (excluding files in .dockerignore)
COPY . .

# Run as a user without root rights. The code stays owned by root, so the server can't change it.
# SQLite writes its -wal and -shm files next to the database, so the whole directory must be writable.
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin chsh \
    && install -d -o chsh -g chsh /data
ENV DATABASE_URL=sqlite:////data/quiz_app.db
USER chsh

# Expose the port the app runs on
EXPOSE 8080

# Set the command to run the application
CMD ["gunicorn", "wsgi:app", "--worker-class", "eventlet", "--bind", "0.0.0.0:8080"]
