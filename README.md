# EventHub Backend

Django 5 + Django REST Framework backend for the EventHub conference platform.

## Features
- Email-based custom user model (`accounts.User`, no username)
- Models: `Category`, `Event`, `Registration`
- Optimized ORM (`select_related` / `prefetch_related` in `EventQuerySet`)
- Q-object and F-expression queries
- REST API with token authentication, filtering, search, ordering, pagination

## Setup
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations accounts events
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_data
python manage.py runserver
```

## API
| Method | URL | Description |
|---|---|---|
| POST | /api/auth/register/ | Register (email + password) |
| POST | /api/auth/login/ | Login, returns token |
| GET | /api/auth/me/ | Current user |
| GET/POST | /api/events/ | List (filter) / create |
| GET/PUT/PATCH/DELETE | /api/events/{id}/ | Retrieve / update / delete |
| GET | /api/events/cheap-or-webdev/ | Q object query |
| GET | /api/events/overbooked/ | F expression query |
| POST | /api/events/{id}/register/ | Register current user |
| GET/POST | /api/categories/ | Categories (write = staff only) |

Filters: `?category=web-dev&min_price=10&max_price=100&search=django&ordering=-price`

Authenticated requests need the header `Authorization: Token <token>`.

## ORM demo
```bash
python manage.py demo_queries
```
