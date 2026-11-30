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
- Provider directory
- Register, log in, forgot password (reset link by email, valid for 1 hour)

### Private part (registered users)
- **Dashboard:** start page after login. Shows active contracts whose last day to cancel is in the next 30 days, and open letters with a "respond by" date in the next 30 days (overdue letters included)
- **Contracts:** create, view, edit, delete; category, provider and tags per contract
- **Search, filter and sort:** search in name and notes, filter by category or tag, sort by deadline (default), name or monthly cost. Fristo remembers the last filters in the session; "Reset filters" clears them
- **Deadline logic:** term end, last day to cancel and days left are calculated for every contract
- **Deadline badges:** red for 7 days or less, amber for 30 days or less, green otherwise
- **Categories:** own categories with a color and an icon; a category that still has contracts cannot be deleted (clear message instead of an error)
- **Tags:** short labels such as "Yearly"; deleting a tag only removes it from the contracts
- **Letters:** official letters with a "respond by" date and status
- **Reminders by email:** every morning Fristo emails you when a contract's last day to cancel is exactly your chosen number of days away (3–60, default 14). Each reminder is sent only once
- **Welcome email** after registration (sent in the background)
- Profile with avatar upload (max. 2 MB), change password, delete account with all data

### Quality and safety
- Users see **only their own data**. Opening another user's object returns **404**.
- Duplicate names are checked case-insensitively ("Gym" and "gym" are the same category).
- Invalid input never causes a server error: forms show clear messages next to the field. Invalid search or filter values are ignored.
- All user-facing texts are marked for translation (`{% translate %}`, `gettext_lazy`), so a Bulgarian interface can be added.

---

## Tech stack

| Part | Technology |
| --- | --- |
| Backend | Django 6.1, Python 3.14 |
| Database | PostgreSQL 17 (Docker) |
| Cache and message broker | Redis 7 (Docker) |
| Background tasks | Celery 5.7 + Celery beat |
| API | Django REST Framework |
| Settings | django-environ (`.env` file) |
| Login protection | django-axes, idle logout after 30 minutes |
| Frontend | Django templates, own CSS design system, no framework |
| Hosting | AWS EC2 (Ubuntu 24.04), Gunicorn |

---

## Project structure

```
Fristo/
├── fristo/          # project settings, root urls, shared mixins (mixins.py)
├── accounts/        # AppUser, register, login, profile, groups, idle logout
├── contracts/       # Category, Tag, Contract, deadline logic, dashboard, search
│   └── templatetags/fristo_tags.py   # deadline_badge filter, upcoming_deadlines tag
├── providers/       # Provider model, public provider directory
├── letters/         # Letter CRUD
├── reminders/       # Celery reminder task, ReminderLog
├── api/             # DRF serializers, API views, API tests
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
| `Letter` | title, sender, received on, respond by, status | FK user, M2M related contracts |
| `ReminderLog` | kind, object id, days before, deadline, sent at | FK user; unique constraint on kind + object id + deadline + days before, so a reminder is never sent twice, but a renewed contract still gets the next term's reminder |

### Deadline rule

1. **Term end** = start date + first term. If that date has passed and there is a renewal term, renewal terms are added until the end lies in the future.
2. **Last day to cancel** = term end − notice period. If that day has already passed, Fristo moves on to the next renewal term.
3. **No renewal term** and the term has ended: there is no deadline any more (shown as "no deadline").
4. **Days left** = last day to cancel − today.

Example: start 1 Jan 2026, first term 24 months, renewal 1 month, notice 30 days → term end 1 Jan 2028, last day to cancel 2 Dec 2027. After that, the contract renews month by month.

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
- Forms never contain the `user` field; the view sets it. Category and tag choices in forms only list the user's own objects.
- ORM only (no raw SQL), CSRF token in every POST form, no `|safe` on user input.
- Secrets live in `.env`, which is never committed. The server has its own `SECRET_KEY` and database password.
- Strong password validators, idle logout after 30 minutes, django-axes blocks repeated failed logins.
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
git clone https://github.com/Ivanova-I/Fristo.git
cd Fristo

# 2. Virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate       # macOS / Linux

# 3. Packages
pip install -r requirements.txt

# 4. Settings: copy the example and fill in your values
copy .env.example .env            # Windows
# cp .env.example .env            # macOS / Linux

# 5. PostgreSQL and Redis (containers fristo_db and fristo_redis)
docker compose up -d

# 6. Database
python manage.py migrate
python manage.py createsuperuser

# 7. Run
python manage.py runserver
```

Open http://127.0.0.1:8000/.

The migrations also create the **Editors** and **Support** groups with their permissions.

Note for Windows: if you update `requirements.txt`, write it as plain text, because PowerShell's `>` writes UTF-16:

```powershell
pip freeze | Set-Content -Encoding ascii requirements.txt
```

---

## Environment variables

All settings are read from `.env` (see `.env.example`).

| Variable | Example | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | `change-me` | Django secret key |
| `DEBUG` | `True` | `False` in production |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost` | comma-separated host names |
| `POSTGRES_DB` | `fristo_db` | database name |
| `POSTGRES_USER` | `fristo_user` | database user |
| `POSTGRES_PASSWORD` | `change-me` | database password |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Redis for Celery (default if not set) |
| `IDLE_TIMEOUT` | `1800` | seconds without activity before automatic logout (default 1800 = 30 minutes) |

Email: locally, emails are printed in the terminal (console backend). *(TODO M8: real SMTP settings.)*

---

## Running the tests

```bash
python manage.py test
```

49 tests, among them:

- **Deadline logic:** term end, last day to cancel, days left, contracts without renewal
- **Privacy:** another user's contract, category or letter returns 404; forms only offer the user's own categories and tags
- **Dashboard:** only own contracts and open letters in the 30-day window, overdue letters included
- **Search and filters:** search, category and tag filters, sorting, invalid values are ignored, filters are remembered in the session, "Reset filters" clears them
- **Deadline badges:** colors for 7 and 30 days
- **Accounts:** idle logout (idle user logged out, active user stays logged in), failed logins (django-axes), welcome email (task and registration view)
- **Reminders:** a reminder is sent once on the right day, and not on another day
- **REST API:** providers are public, search and ordering work, an invalid ordering value is ignored; contracts need a login (403), list only the user's own contracts, another user's contract returns 404, and the owner field is never in the response

---

## Background tasks (Celery)

Celery uses Redis as message broker (`CELERY_BROKER_URL`) and the same time zone as Django (`TIME_ZONE`, UTC).

| Task | When | What it does |
| --- | --- | --- |
| `reminders.tasks.send_deadline_reminders` | every day at 07:00 UTC (08:00 Berlin), Celery beat | goes through all active contracts and emails the owner when the days left equal the user's reminder days. Before sending, it checks `ReminderLog`; after sending, it writes a log row. Running it twice on the same day sends nothing new |
| `accounts.tasks.send_welcome_email` | after registration (`.delay()`) | sends a welcome email, so registration does not wait for the mail server |

The worker and beat need Redis. Start Redis with `docker compose up -d`, then in two terminals:

```bash
# Windows needs the solo pool
celery -A fristo worker --pool=solo -l info

# macOS / Linux / server
celery -A fristo worker -l info

# Scheduler
celery -A fristo beat -l info
```

---

## REST API

All endpoints are under `/api/` and return JSON. Opened in a browser, Django REST Framework shows a browsable page.

- **Authentication:** the normal Fristo login (session). Log in on the site, then open the API in the same browser.
- **Permissions:** private by default (`IsAuthenticated`). Without a login, private endpoints return **403**.
- **Privacy:** private endpoints filter by `request.user` in `get_queryset()`. Another user's id returns **404**, and the owner field is never in the response.
- **Pagination:** 10 items per page (`?page=2`); an invalid page returns 404.

| Method | URL | Access | What it does |
| --- | --- | --- | --- |
| GET | `/api/providers/` | public | provider directory; `?search=` (name), `?ordering=name`, `-name`, `kind` |
| GET | `/api/contracts/` | owner | own contracts, newest first, with `days_left` and `last_day_to_cancel` |
| GET | `/api/contracts/<id>/` | owner | one own contract |
| PATCH | `/api/letters/<id>/status/` | owner | change a letter's status: `open`, `answered` or `done`; other values return 400 |

*(TODO M7: contract create and update, stats endpoint.)*

Example: `GET /api/providers/?search=tel`

```json
{
    "count": 1,
    "next": null,
    "previous": null,
    "results": [
        {
            "name": "Telekom",
            "slug": "telekom",
            "website": "https://www.telekom.de",
            "cancellation_address": "",
            "kind": "telephone",
            "kind_display": "Telephone"
        }
    ]
}
```

Example: `PATCH /api/letters/3/status/` with `{"status": "done"}` returns `{"id": 3, "title": "...", "status": "done"}`.

---

## Deployment

Fristo runs on an **AWS EC2** instance (t3.micro, region Stockholm, Ubuntu 24.04 LTS) with **Gunicorn** as a systemd service. The instance has 1 GB of RAM, so a **2 GB swap file** is set up for Celery.

### Update the server

```bash
cd ~/fristo
git pull
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl restart gunicorn
sudo systemctl status gunicorn --no-pager
```

With `DEBUG=False`, Django caches templates, so restart Gunicorn after every template change too.

### Security notes

- The server `.env` has its own `SECRET_KEY` and database password, and `DEBUG=False`.
- SSH is only open for the owner's IP address.
- Never run `do-release-upgrade` on the server.

### Background tasks on the server

Redis runs on the server. The Celery worker and Celery beat run as two systemd services, `celery-worker` and `celery-beat`, so they start again after a reboot. After changing a task, restart them:

```bash
sudo systemctl restart celery-worker celery-beat
sudo systemctl status celery-worker celery-beat --no-pager
```

*(TODO M8: domain, Nginx, HTTPS with Let's Encrypt, `python manage.py check --deploy`.)*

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
