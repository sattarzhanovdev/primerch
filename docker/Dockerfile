FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml README.md /app/
COPY app /app/app
COPY static /app/static

RUN pip install --no-cache-dir -U pip && pip install --no-cache-dir .

ENV PORT=8000
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

