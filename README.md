# Fristo

**Fristo** (from the German *Frist*, "deadline") is a Django web app that tracks contracts, cancellation deadlines and official letters, so that no deadline is missed.

You enter a contract once (start date, term, notice period). Fristo calculates the last day to cancel and reminds you before it passes.

Made by **Iva Ivanova** ([GitHub: Ivanova-I](https://github.com/Ivanova-I)) as an individual project for the **Django Advanced** exam at [SoftUni](https://softuni.bg) (December 2026).

> **Note:** This repository is the exam version of Fristo, including the fixes from the examiners' feedback. Development of Fristo as a product continues in a private repository. The code here is published for viewing only, see [LICENSE](LICENSE).
---

## Live demo

**http://56.228.115.106** (open with `http://`, the demo server has no HTTPS)

> If Chrome shows "This site can't be reached", click the address bar, make sure it starts with `http://` (not `https://`) and press Enter.

| Role | Username | Password | What to try |
|---|---|---|---|
| User | `demo_user` | `FristoDemo2026!` | Dashboard (stats widget), contracts, letters, categories, tags |
| Editor | `demo_editor` | `FristoDemo2026!` | Add, edit and delete providers |
| Support | `demo_support` | `FristoDemo2026!` | Admin panel: view users, deactivate accounts (no access to contracts or letters) |

The demo server runs with `DEBUG=False`, Gunicorn, Nginx, PostgreSQL, Redis and Celery.

### Known limitations of the demo server
- **No HTTPS.** HTTPS is not required for this assignment. Because of that, the HTTPS-only settings (`SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS) are off. With a domain and a certificate they can be turned on.
- **Emails are printed to the server log** (console email backend) instead of being sent. A real SMTP backend can be set in `.env`.

## Contents

1. [Live demo](#live-demo)
2. [Screenshots](#screenshots)
3. [Features](#features)
4. [Tech stack](#tech-stack)
5. [Project structure](#project-structure)
6. [Data model](#data-model)
7. [Users, roles and privacy](#users-roles-and-privacy)
8. [German terms used in Fristo](#german-terms-used-in-fristo)
9. [Local setup](#local-setup)
10. [Environment variables](#environment-variables)
11. [Running the tests](#running-the-tests)
12. [Background tasks (Celery)](#background-tasks-celery)
13. [REST API](#rest-api)
14. [Deployment](#deployment)
15. [Design](#design)
16. [Author](#author)

---

## Screenshots

**User (`demo_user`):** dashboard with the stats widget (loaded from `/api/stats/` with JavaScript `fetch()`), the next cancellation deadline and the letters to answer:

![Dashboard as User](docs/screenshots/demo_user.png)

**Editor (`demo_editor`):** provider directory with add, edit and delete:

![Providers as Editor](docs/screenshots/demo_editor.png)

**Support (`demo_support`):** the admin shows only user accounts, no contracts or letters:

![Admin as Support](docs/screenshots/demo_support.png)

---

## Features

### Public part (no account needed)
- Home page, "How it works" page with a glossary of German terms, privacy page
- Provider directory
- Register, log in, forgot password (reset link by email, valid for 1 hour)

### Private part (registered users)
- **Dashboard:** start page after login. An overview widget shows the number of active contracts, the total monthly cost and the next deadline (loaded from the REST API with JavaScript). Below it: active contracts whose last day to cancel is in the next 30 days, and open letters with a "respond by" date in the next 30 days (overdue letters included)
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
| Frontend | Django templates, own CSS design system, vanilla JavaScript (stats widget), no framework |
| Hosting | AWS EC2 (Ubuntu 24.04), Gunicorn, Nginx |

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
├── static/          # css/ design system, js/stats_widget.js
├── docs/screenshots/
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
| `Letter` | title, sender, received on, respond by, responded on, status | FK user, M2M related contracts |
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

The groups and their permissions are created by **data migrations** (`accounts/migrations/0003`, `0004`, `0006`), so a fresh install has them automatically. The migrations create the model permissions first, so this also works on an empty database. Tests check both groups' permissions.

### Privacy by design

- **Category, Tag, Contract and Letter are deliberately not registered in the Django admin.** Not even the site owner can read users' contracts and letters there. This is a privacy feature, not a missing feature.
- Every private view uses `LoginRequiredMixin` and an `OwnerMixin` whose `get_queryset()` filters by `request.user`. Changing an id in the URL returns 404.
- Forms never contain the `user` field; the view sets it. Category and tag choices in forms only list the user's own objects.
- ORM only (no raw SQL), CSRF token in every POST form, no `|safe` on user input. The stats widget writes data with `textContent`, never `innerHTML`.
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

The migrations also create the **Editors** and **Support** groups with their permissions. To try a role locally, register a user, then in the admin add the user to the group and tick "Staff status".

Note for Windows: if you update `requirements.txt`, write it as plain text, because PowerShell's `>` writes UTF-16:

```powershell
pip freeze | Set-Content -Encoding ascii requirements.txt
```

---

## Environment variables

All settings are read from `.env` (see `.env.example`).

| Variable | Example | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | `change-me` | Django secret key (use a long random value in production) |
| `DEBUG` | `True` | `False` in production |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost` | comma-separated host names |
| `POSTGRES_DB` | `fristo_db` | database name |
| `POSTGRES_USER` | `fristo_user` | database user |
| `POSTGRES_PASSWORD` | `change-me` | database password |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Redis for Celery (default if not set) |
| `IDLE_TIMEOUT` | `1800` | seconds without activity before automatic logout (default 1800 = 30 minutes) |

Email: locally and on the demo server, emails are printed to the console or server log (console backend). For real emails, configure an SMTP backend.

---

## Running the tests

```bash
python manage.py test
```

96 tests, among them:

- **Deadline logic:** term end, last day to cancel, days left, contracts without renewal
- **Privacy:** another user's contract, category or letter returns 404; forms only offer the user's own categories and tags
- **Dashboard:** only own contracts and open letters in the 30-day window, overdue letters included
- **Search and filters:** search, category and tag filters, sorting, invalid values are ignored, filters are remembered in the session, "Reset filters" clears them
- **Deadline badges:** colors for 7 and 30 days
- **Accounts:** idle logout (idle user logged out, active user stays logged in), failed logins (django-axes), welcome email (task, registration view, retry on mail errors, deleted user), Editors and Support group permissions
- **Reminders:** a reminder is sent once on the right day, and not on another day; a failed mail asks for a retry and writes no log, a retry sends exactly once, and one failed mail does not stop the others
- **Providers:** list and detail are public, an unknown slug returns 404; visitors are redirected to login and normal users get 403 on create, edit and delete; Editors can create, edit and delete; duplicate names (case-insensitive), names without Latin letters and invalid websites are refused
- **REST API:** providers are public, search and ordering work, an invalid ordering value is ignored; contracts need a login (403), list only the user's own contracts, another user's contract returns 404, and the owner field is never in the response; letter status changes (200, other user 404, invalid value 400); contract create and update; stats endpoint; token login (valid 200, wrong password 400), token requests see only own contracts, another user's contract returns 404, an invalid token is refused, and a token can create a contract without CSRF

---

## Background tasks (Celery)

Celery uses Redis as message broker (`CELERY_BROKER_URL`) and the same time zone as Django (`TIME_ZONE`, UTC).

| Task | When | What it does |
| --- | --- | --- |
| `reminders.tasks.send_deadline_reminders` | every day at 07:00 UTC (08:00 Berlin), Celery beat | goes through all active contracts and emails the owner when the days left equal the user's reminder days. Before sending, it checks `ReminderLog`; after sending, it writes a log row. Running it twice on the same day sends nothing new. If a mail fails, the other reminders are still sent and the task retries up to 5 times (after 1, 2, 4, 8, 16 minutes) with the same date; already sent reminders are skipped |
| `accounts.tasks.send_welcome_email` | after registration (`.delay()`) | sends a welcome email, so registration does not wait for the mail server. Retries automatically on mail errors (up to 5 times, growing wait, max 15 minutes) |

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

- **Authentication:** two ways.
    - **Session:** the normal Fristo login. Log in on the site, then open the API in the same browser (the dashboard widget uses this).
    - **Token:** for scripts and other clients without a browser. `POST /api/token/` with `username` and `password` returns a token; send it in every request as the header `Authorization: Token <token>`. Token requests need no CSRF token. django-axes also protects this endpoint.
- **Permissions:** private by default (`IsAuthenticated`). Without a login, private endpoints return **403**.
- **Privacy:** private endpoints filter by `request.user` in `get_queryset()`. Another user's id returns **404**, and the owner field is never in the response.
- **Pagination:** 10 items per page (`?page=2`); an invalid page returns 404.

| Method | URL | Access | What it does |
| --- | --- | --- | --- |
| POST | `/api/token/` | public | get your API token with `username` and `password`; wrong login returns 400 |
| GET | `/api/providers/` | public | provider directory; `?search=` (name), `?ordering=name`, `-name`, `kind` |
| GET | `/api/contracts/` | owner | own contracts, newest first, with `days_left` and `last_day_to_cancel` |
| POST | `/api/contracts/` | owner | create a contract; the category must belong to the user (otherwise 400) |
| GET | `/api/contracts/<id>/` | owner | one own contract |
| PUT / PATCH | `/api/contracts/<id>/` | owner | update an own contract |
| DELETE | `/api/contracts/<id>/` | owner | delete an own contract |
| PATCH | `/api/letters/<id>/status/` | owner | change a letter's status: `open`, `answered` or `done`; other values return 400 |
| GET | `/api/stats/` | owner | active contracts, total monthly cost, next deadline (used by the dashboard widget) |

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

Example: `GET /api/stats/`

```json
{
    "active_contracts": 2,
    "total_monthly_cost": "75.00",
    "next_deadline": {
        "name": "Test gym",
        "date": "2027-11-01"
    }
}
```

`next_deadline` is `null` when no active contract has a deadline.

Example with a token (PowerShell):

```powershell
curl.exe -X POST http://56.228.115.106/api/token/ -d "username=demo_user" -d "password=FristoDemo2026!"
curl.exe http://56.228.115.106/api/stats/ -H "Authorization: Token <your token>"
```

Example: `PATCH /api/letters/3/status/` with `{"status": "done"}` returns `{"id": 3, "title": "...", "status": "done"}`.

---

## Deployment

Fristo runs on an **AWS EC2** instance (t3.micro, region Stockholm, Ubuntu 24.04 LTS). **Nginx** serves static and media files and passes all other requests to **Gunicorn**, which runs as a systemd service. The instance has 1 GB of RAM, so a **2 GB swap file** is set up for Celery.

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

- The server `.env` has its own long, random `SECRET_KEY`, its own database password, and `DEBUG=False`.
- SSH is only open for the owner's IP address.
- `python manage.py check --deploy` passes except for the HTTPS-only settings and the console email backend (see [Known limitations](#known-limitations-of-the-demo-server)).
- Never run `do-release-upgrade` on the server.

### Background tasks on the server

Redis runs on the server. The Celery worker and Celery beat run as two systemd services, `celery-worker` and `celery-beat`, so they start again after a reboot. After changing a task, restart them:

```bash
sudo systemctl restart celery-worker celery-beat
sudo systemctl status celery-worker celery-beat --no-pager
```

### Next steps after the exam

A domain name, HTTPS with Let's Encrypt, the HTTPS-only security settings, and a real SMTP email backend.

---

## Design

Own CSS design system, style "calendar pages on paper": warm paper background, navy ink, handwritten font (Caveat) for headings and dates, Nunito for text. Deadlines appear as tilted tear-off calendar pages with a colored month strip and a stamp; colors always come with text ("5 days left").

Accessibility: visible keyboard focus, a label on every input, sufficient contrast, and animations are turned off for users who prefer reduced motion.

See [Screenshots](#screenshots).

---

## Author

**Iva Ivanova**
Software Development student at SoftUni (Python and web development)

- GitHub: [Ivanova-I](https://github.com/Ivanova-I)
