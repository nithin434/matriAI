FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install Python dependencies
COPY setup.py /app/
COPY *.py /app/
RUN pip install --upgrade pip \
    && pip install --no-cache-dir .

# Re-copy source to ensure local changes bind
COPY . /app/

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
