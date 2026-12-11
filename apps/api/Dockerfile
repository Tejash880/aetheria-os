FROM python:3.11-slim

RUN useradd --create-home --shell /bin/bash aetheria
WORKDIR /app

COPY --chown=aetheria:aetheria . .
RUN pip install --no-cache-dir .

USER aetheria

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
