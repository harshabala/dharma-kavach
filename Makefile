.PHONY: up down logs test api-test web-install migrate doctor fmt lint

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

migrate:
	cd apps/api && uv run alembic upgrade head

api-install:
	cd apps/api && uv sync --extra dev

web-install:
	cd apps/web && npm install

test: api-test

api-test:
	cd apps/api && uv run pytest -q

fmt:
	cd apps/api && uv run ruff format .
	cd apps/api && uv run ruff check --fix .

lint:
	cd apps/api && uv run ruff check .
	cd apps/api && uv run ruff format --check .

doctor:
	curl -sf http://localhost:8000/health && echo " health ok"
	curl -sf http://localhost:8000/ready && echo " ready ok"
	curl -sf http://localhost:3000 >/dev/null && echo " web ok"
