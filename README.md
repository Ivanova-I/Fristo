# Fristo

**Fristo** (from the German *Frist*, "deadline") is a Django web app that tracks contracts, cancellation deadlines and official letters, so that no deadline is missed.

You enter a contract once (start date, term, notice period). Fristo calculates the last day to cancel and reminds you before it passes.

Made by **Iva Ivanova** ([GitHub: Ivanova-I](https://github.com/Ivanova-I)) as an individual project for the **Django Advanced** exam at [SoftUni](https://softuni.bg) (December 2026).

---

## Contents

1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [Project structure](#project-structure)
4. [Data model](#data-model)
5. [Users, roles and privacy](#users-roles-and-privacy)
6. [German terms used in Fristo](#german-terms-used-in-fristo)
7. [Local setup](#local-setup)
8. [Environment variables](#environment-variables)
9. [Running the tests](#running-the-tests)
10. [Background tasks (Celery)](#background-tasks-celery)
11. [REST API](#rest-api)
12. [Deployment](#deployment)
13. [Design](#design)
14. [Author](#author)

---

## Features

### Public part (no account needed)
- Home page, "How it works" page with a glossary of German terms, privacy page
- Provider directory *(TODO M4)*
- Register, log in, forgot password (reset link by email, valid for 1 hour)

### Private part (registered users)
- **Contracts:** create, view, edit, delete; category, provider and tags per contract
- **Categories:** own categories with a color and an icon; a category that still has contracts cannot be deleted (clear message instead of an error)
- **Tags:** short labels such as "Yearly"; deleting a tag only removes it from the contracts
- **Deadline logic:** term end, last day to cancel, days left *(TODO M3)*
- **Letters:** official letters with a "respond by" date and status *(TODO M4)*
- **Dashboard:** everything due in the next 30 days *(TODO M5)*
- **Reminders by email** before each deadline *(TODO M6)*
- Profile with avatar upload (max. 2 MB), change password, delete account with all data

### Quality and safety
- Users see **only their own data**. Opening another user's object returns **404**.
- Duplicate names are checked case-insensitively ("Gym" and "gym" are the same category).
- Invalid input never causes a server error: forms show clear messages next to the field.
- All user-facing texts are marked for translation (`{% translate %}`, `gettext_lazy`), so a Bulgarian interface can be added.

---

## Tech stack

| Part | Technology |
| --- | --- |
| Backend | Django 6.1, Python 3.14 |
| Database | PostgreSQL 17 (Docker) |
| Cache and message broker | Redis (Docker) |
| Background tasks | Celery + Celery beat *(TODO M6)* |
| API | Django REST Framework + Simple JWT *(TODO M7)* |
| Settings | django-environ (`.env` file) |
| Frontend | Django templates, own CSS design system, no framework |
| Hosting | AWS EC2, Nginx, Gunicorn *(TODO M8)* |

---

## Project structure

```
Fristo/
├── fristo/          # project settings, root urls, shared mixins (mixins.py)
├── accounts/        # AppUser, register, login, profile, groups
├── contracts/       # Category, Tag, Contract, deadline logic
├── providers/       # Provider model, public provider directory
├── letters/         # Letter CRUD (TODO M4)
├── reminders/       # Celery tasks, ReminderLog (TODO M6)
├── api/             # DRF serializers, API views, permissions (TODO M7)
├── templates/       # base.html, partials, page templates, 404 and 500
├── static/          # css/ design system
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## Data model

| Model | Main fields | Relations |
| --- | --- | --- |
| `AppUser` | AbstractUser + unique email, avatar, reminder days (3–60, default 14) | owns all private data |
| `Category` | name (unique per user, case-insensitive), color, icon | FK user; contracts use `PROTECT` |
| `Tag` | name (unique per user, case-insensitive) | FK user; M2M with contracts |
| `Provider` | name, slug, website, cancellation address, kind | public; contracts use `SET_NULL` |
| `Contract` | name, start date, first term (months), renewal term (months, empty = no auto-renewal), notice period (days), monthly cost (≥ 0, database check constraint), notes, active | FK user, FK category, FK provider (optional), M2M tags |
| `Letter` *(TODO M4)* | title, sender, received on, respond by, status | FK user, M2M related contracts |
| `ReminderLog` *(TODO M6)* | kind, object id, days before, sent at | FK user; unique together, so nothing is sent twice |

### Deadline rule *(TODO M3: confirm once implemented)*

1. **Term end** = start date + first term. If that date has passed and there is a renewal term, renewal terms are added until the end lies in the future.
2. **Last day to cancel** = term end − notice period.
3. **Days left** = last day to cancel − today.

Example: start 1 Jan 2026, first term 24 months, renewal 1 month, notice 30 days → first possible end 1 Jan 2028, then month by month.

Fristo shows "check your contract" next to every calculated date: it is a calculation, not legal advice.

---

## Users, roles and privacy

| Role | Can | Cannot |
| --- | --- | --- |
| Visitor | public pages, register, log in | any private page (redirect to login) |
| User | full CRUD on own categories, tags, contracts, letters; profile | see anyone else's data (404) |
| Editors (group) | add, change, delete providers | see users' contracts and letters |
| Support (group) | view accounts, deactivate spam accounts in admin | change permissions, make itself admin, edit superusers, see contracts and letters |
| Superuser | everything in admin | see contracts and letters (see below) |

The groups and their permissions are created by **data migrations**, so a fresh install has them automatically.

### Privacy by design

- **Category, Tag, Contract and Letter are deliberately not registered in the Django admin.** Not even the site owner can read users' contracts and letters there. This is a privacy feature, not a missing feature.
- Every private view uses `LoginRequiredMixin` and an `OwnerMixin` whose `get_queryset()` filters by `request.user`. Changing an id in the URL returns 404.
- Forms never contain the `user` field; the view sets it.
- ORM only (no raw SQL), CSRF token in every POST form, no `|safe` on user input.
- Secrets live in `.env`, which is never committed.
- Strong password validators; idle logout after 30 minutes and django-axes for failed logins *(TODO M3)*.
- Users can delete their account together with all their data (GDPR).

---

## German terms used in Fristo

The interface is in English. German paperwork terms are explained once:

| German | English |
| --- | --- |
| Frist | deadline |
| Kündigung | cancellation |
| Kündigungsfrist | notice period |
| Mindestlaufzeit | minimum term |
| Verlängerung | renewal |
| Widerspruch | objection |

---

## Local setup

Requirements: Python 3.14, Docker Desktop, Git.

```bash
# 1. Clone
git clone https://github.com/Ivanova-I/fristo.git
cd fristo

# 2. Virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate       # macOS / Linux

# 3. Packages
pip install -r requirements.txt

# 4. Settings: copy the example and fill in your values
copy .env.example .env            # Windows
# cp .env.example .env            # macOS / Linux

# 5. PostgreSQL and Redis
docker compose up -d

# 6. Database
python manage.py migrate
python manage.py createsuperuser

# 7. Run
python manage.py runserver
```

Open http://127.0.0.1:8000/.

The migrations also create the **Editors** and **Support** groups with their permissions.

---

## Environment variables

All settings are read from `.env` (see `.env.example`).

| Variable | Example | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | `change-me` | Django secret key |
| `DEBUG` | `True` | `False` in production |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost` | comma-separated host names |
| `DATABASE_URL` | `postgres://fristo_user:password@localhost:5432/fristo_db` | PostgreSQL connection |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis for Celery *(M6)* |
| `EMAIL_*` | see `.env.example` | email settings; console backend locally |

> **TODO:** check that this table matches `.env.example` exactly.

---

## Running the tests

```bash
python manage.py test
```

*(TODO M3–M7: list the test groups, e.g. deadline logic, privacy (404 for other users), forms, API, reminders, groups.)*

---

## Background tasks (Celery)

*(TODO M6)*

```bash
celery -A fristo worker -l info
celery -A fristo beat -l info
```

---

## REST API

*(TODO M7: endpoints, authentication with JWT, example requests.)*

---

## Deployment

*(TODO M8: AWS EC2, Gunicorn, Nginx, Celery services, HTTPS with Let's Encrypt, `check --deploy`.)*

---

## Design

Own CSS design system, style "calendar pages on paper": warm paper background, navy ink, handwritten font (Caveat) for headings and dates, Nunito for text. Deadlines appear as tilted tear-off calendar pages with a colored month strip and a stamp; colors always come with text ("5 days left").

Accessibility: visible keyboard focus, a label on every input, sufficient contrast, and animations are turned off for users who prefer reduced motion.

*(TODO M8: add screenshots.)*

---

## Author

**Iva Ivanova**
Software Development student at SoftUni (Python and web development)

- GitHub: [Ivanova-I](https://github.com/Ivanova-I)