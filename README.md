# QSTL backend (Phase 2)

Django + DRF + PostgreSQL. API root: `/api/v1/`. Docs (admin or DEBUG only): `/api/docs/`.

## Run locally
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # set DATABASE_URL, SECRET_KEY, DEBUG=True
python manage.py migrate
python manage.py createsuperuser   # the only way to create an administrator
python manage.py runserver
```

## Test
```bash
python manage.py test        # needs a reachable PostgreSQL (uses DATABASE_URL)
```

## Layout
- `config/settings/{base,dev,prod}.py` settings; `manage.py` uses dev, `wsgi.py` uses prod
- `core/` shared permissions, error envelope, pagination, validators, audit mixin
- one app per domain: accounts, catalog, services, cart, orders, payments, cms, team, enquiries, support, notifications, reviews, analytics
- Phase 2 exposes: `health/`, `auth/*`, `admin-auth/*`, `me/`, `me/addresses/`
