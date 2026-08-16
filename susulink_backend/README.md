# SusuLink Backend

Production-ready Django backend for the SusuLink digital susu platform.

## Requirements

- Python 3.12+
- PostgreSQL 16+
- Redis 7+
- Docker (optional)

## Local Setup

```bash
git clone <repository-url>
cd susulink_backend

python -m venv venv
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate  # Windows

pip install -r requirements/development.txt

cp .env.example .env
# Edit .env with your local settings

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Docker

```bash
docker compose up --build
```

## Management Commands

```bash
python manage.py seed_dev_data  # Seed development data
```

## API Documentation

- Swagger UI: http://localhost:8000/api/docs/
- ReDoc: http://localhost:8000/api/redoc/
- Schema: http://localhost:8000/api/schema/

## Health Checks

- http://localhost:8000/api/v1/health/
- http://localhost:8000/api/v1/health/ready/
