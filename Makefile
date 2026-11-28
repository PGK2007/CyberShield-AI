.PHONY: setup train seed test dev-backend dev-frontend migrate

setup:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

train:
	python datasets/build_dataset.py
	python backend/app/services/ml/train.py

migrate:
	cd backend && alembic upgrade head

seed: migrate
	cd backend && python scripts/seed.py

test:
	cd backend && pytest -v

dev-backend:
	cd backend && uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev
