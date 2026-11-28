FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY datasets datasets
COPY backend backend
RUN python datasets/build_dataset.py && python backend/app/services/ml/train.py
WORKDIR /app/backend
ENV DATABASE_URL=sqlite:////data/cybershield.db
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && python scripts/seed.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
