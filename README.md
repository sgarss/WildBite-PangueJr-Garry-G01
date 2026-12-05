# WildBite

WildBite is a food pre-ordering system for the CIT-U canteen. Students can create an account and order ahead, while canteen staff manage orders from their own dashboard. It is built with Django and uses Supabase PostgreSQL as the database.

## Live Demo

**Deployment link:** https://wildbite-canteen.vercel.app

### Test accounts

| Role | Email | Password |
|---|---|---|
| Staff | `kirt@gmail.com` | `Lr1ryr11` |
| Student | `cerio@gmail.com` | `Yr1ryr11` |

These are shared test accounts for checking the project, so anyone with this page can use them. Please don't change their passwords. The student account has sample orders in every status (Pending, Preparing, Ready for pickup and Completed).

## Project Structure

```
WildBite-PangueJr-Garry-G01/
├── .github/workflows/ # Keep-alive check that visits the live site twice a day
├── accounts/          # User accounts: registration, login, roles, profiles
├── menu/              # Categories and menu items, menu search
├── orders/            # Food ordering: orders, order items, status history, payments
├── static/            # CSS and JavaScript files
├── templates/         # HTML pages (Django templates)
├── wildbite/          # Project settings, main URL routes and the /health/ page
├── .env.example       # Template for the environment variables
├── .python-version    # Python version used on Vercel
├── manage.py          # Django command-line tool
├── requirements.txt   # Python packages needed by the project
└── vercel.json        # Vercel settings (only the main branch is deployed)
```

## Prerequisites

- **Python 3.10 or newer** ([download](https://www.python.org/downloads/))
- **Git** ([download](https://git-scm.com/downloads))
- **Supabase PostgreSQL credentials** (database host, user, password and port)

To check if Python and Git are installed:

```
python --version
git --version
```

## Local Setup

### 1. Clone the repository

```
git clone https://github.com/sgarss/WildBite-PangueJr-Garry-G01.git
cd WildBite-PangueJr-Garry-G01
```

### 2. Create and activate a virtual environment

**Windows (PowerShell)**

```
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux**

```
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` at the start of your terminal line.

> On Windows, if PowerShell says running scripts is disabled, run
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.

### 3. Install the dependencies

```
pip install -r requirements.txt
```

### 4. Set up the environment variables

Copy `.env.example` to a new file named `.env`:

**Windows**

```
copy .env.example .env
```

**macOS / Linux**

```
cp .env.example .env
```

Open `.env` and fill in each value:

| Key | What to put |
|---|---|
| `SECRET_KEY` | A long random string (see below) |
| `DEBUG` | `True` for local development, `False` to see the custom error pages |
| `ALLOWED_HOSTS` | Host names the site answers to, usually `127.0.0.1,localhost` |
| `CSRF_TRUSTED_ORIGINS` | Leave empty locally. Online: full site addresses, e.g. `https://example.com` |
| `SECURE_SSL` | `False` locally. `True` online to turn on HTTPS redirects and secure cookies |
| `DB_NAME` | Database name, usually `postgres` |
| `DB_USER` | Supabase database user |
| `DB_PASSWORD` | Supabase database password |
| `DB_HOST` | Supabase host (click **Connect** in Supabase and use the Session pooler details) |
| `DB_PORT` | Database port, usually `5432` |
| `CONN_MAX_AGE` | Seconds to reuse a database connection: `60` locally, `0` on Vercel |

To generate a `SECRET_KEY`:

```
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Never commit the `.env` file. It is already listed in `.gitignore`.

### 5. Run the database migrations

```
python manage.py migrate
```

This creates or updates the tables in Supabase.

### 6. Start the server

```
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser. Press `Ctrl+C` in the terminal to stop the server.

### Optional: create an admin account

```
python manage.py createsuperuser
```

Log in at http://127.0.0.1:8000/admin/ to manage users and create canteen staff accounts.

### Optional: check the error pages

With `DEBUG=True` Django shows its detailed debug pages. To see WildBite's own error pages, set `DEBUG=False` in `.env` and start the server with `python manage.py runserver`. WhiteNoise keeps serving the CSS and JavaScript while `DEBUG` is off. Then open a page that doesn't exist, such as http://127.0.0.1:8000/nope/, to see the custom 404 page. Set `DEBUG=True` again when you're done.

### Optional: add sample data

```
python manage.py add_sample_data --student cerio@gmail.com --staff kirt@gmail.com
```

Use the emails of an existing student account and staff account. This adds sample categories and menu items, plus one order for the student in each status that is still missing. It goes through the same steps as real students and staff, and running it again adds nothing new. Existing menu items are not changed.

## Core Feature: Food Ordering

Students order food from the canteen ahead of time and pick it up when it's ready. They pay in cash on pickup.

**Students**
- Browse the menu, search by name and filter by category or availability
- Place an order with one or more available items and get an order number (for example `WB-261118-001`)
- Track the order status (Pending → Preparing → Ready for pickup → Completed) and see its history
- Edit or cancel an order while it is still Pending
- See past orders under **My Orders → Order history**

**Canteen staff**
- Add, edit and delete categories and menu items, and mark items available or unavailable
- View all orders, search by order number and filter by status or date
- Move an order to the next status (each change is saved with the staff member and time)
- Record the cash payment when the student picks up the order, then mark it Completed
- See a sales report for any date range: orders and paid sales per day, and the most ordered item in each category

**Rules**
- Only available items can be ordered, and each order needs at least one item
- Each order item keeps the price at the time of ordering, so later price changes don't affect it
- Status only moves forward, and an order can only be Completed after it is paid
- Students can only see and change their own orders
- Cancelling an order asks for confirmation first, and the same order form can't be submitted twice
- A category with items, or a menu item that is part of an order, can't be deleted (mark the item unavailable instead)

The data is stored in Supabase in the `categories`, `menu_items`, `orders`, `order_items`, `order_status_history` and `payments` tables.

### Try the ordering flow

1. Finish the Local Setup steps above, including `python manage.py migrate`.
2. Create a staff account: run `python manage.py createsuperuser` (superusers have the STAFF role), or add a user with the **Staff** role in http://127.0.0.1:8000/admin/.
3. Log in as staff, open **Categories** and add a few (for example Rice Meals and Drinks), then open **Menu Items** and add items.
4. Register a student account, open **Menu**, click **Order now**, enter quantities and place the order.
5. Log in as staff again, open **Orders**, and move the order to Preparing and then Ready for pickup.
6. Click **Record cash payment**, then **Mark as Completed**. The student sees each change under **My Orders**.

## Deployment (Vercel + Supabase)

The live site runs on [Vercel](https://vercel.com) (free Hobby plan) and uses the same Supabase PostgreSQL database. Vercel deploys the `main` branch automatically after every merge.

**How it runs**
- Vercel finds `manage.py`, reads `WSGI_APPLICATION` from the settings and runs `wildbite/wsgi.py` as a Python serverless function. This is Vercel's production server, so `runserver` and gunicorn are not used.
- During the build, Vercel installs `requirements.txt` and runs `collectstatic` into `STATIC_ROOT` (`staticfiles/`), then serves `/static/` from its CDN. WhiteNoise serves the same files when the app runs anywhere else with `DEBUG=False`.
- Each request opens a short database connection (`CONN_MAX_AGE=0`) through Supabase's **transaction pooler** (port `6543`), which is built for many short-lived connections.
- The site's domain is added to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` automatically from Vercel's `VERCEL_PROJECT_PRODUCTION_URL` and `VERCEL_URL` values.

### Steps

1. **Supabase:** click **Connect** and copy the **Transaction pooler** host and user. The port is `6543`.
2. **Vercel:** log in with GitHub, click **Add New → Project** and import this repository. Vercel detects Django on its own, so leave the build settings unchanged.
3. Add these **Environment Variables** before deploying (the values are never committed):

   | Key | Value on Vercel |
   |---|---|
   | `SECRET_KEY` | A new random key, different from the local one |
   | `DEBUG` | `False` |
   | `SECURE_SSL` | `True` |
   | `CONN_MAX_AGE` | `0` |
   | `DB_NAME` | `postgres` |
   | `DB_USER` | Transaction pooler user |
   | `DB_PASSWORD` | Supabase database password |
   | `DB_HOST` | Transaction pooler host |
   | `DB_PORT` | `6543` |

4. Click **Deploy**.
5. In **Settings → Functions**, set the **Function Region** to the one closest to the Supabase database (Singapore, `sin1`, for `ap-southeast-1`), then redeploy.
6. In **Settings → Deployment Protection**, keep **Standard Protection** so the production link stays public.

**Migrations** are not run by Vercel. After changing a model, run `python manage.py migrate` locally. Local development and the live site use the same Supabase database.

**Only `main` is deployed.** `vercel.json` skips preview builds for other branches, so work in progress never touches the live database.

### Keeping the site awake

Supabase pauses free projects after about a week without activity. The GitHub Actions workflow in `.github/workflows/keep-alive.yml` visits https://wildbite-canteen.vercel.app/health/ twice a day. That page runs one small database query and shows `ok`, or `database unavailable` with status 503. To run it by hand, open the **Actions** tab, choose **Keep alive** and click **Run workflow**. GitHub turns off scheduled workflows after 60 days without commits. If that happens, click **Enable workflow** on the same page.

## Running the Tests

With the virtual environment active and `.env` filled in, run:

```
python manage.py test
```

This runs every test in `accounts`, `menu`, `orders` and `wildbite` (error pages, production settings and the health page). To run one app only, add its name, for example `python manage.py test orders`.

The tests use a separate Supabase test database (`test_` + your `DB_NAME`), never your real data and never SQLite. The first run creates it. After that it is reused, because the Supabase connection pooler doesn't allow dropping it (see `wildbite/test_runner.py`). A full run takes a few minutes because every query goes to Supabase.

A passing run ends with:

```
Ran ... tests in ...s

OK
```

### What the tests cover

| Area | Examples |
|---|---|
| Valid input | Registering, logging in, editing the profile, adding menu items, placing an order and taking it from Pending to Completed |
| Invalid input | Wrong quantities, empty orders, prices of zero, duplicate names, bad contact numbers, bad report dates and filters |
| Login required | Every page and action redirects to the login page when not logged in |
| Blocked access | Students can't open, edit or cancel another student's order, and can't use staff pages; staff can't use student pages |
| Invalid IDs | Missing or non-numeric IDs show the 404 page |
| Safe changes | Actions that change data only accept POST with a CSRF token, delete and cancel ask for confirmation, and double submits are ignored |
| Business rules | Status only moves forward, an order is paid before it is completed, and prices are saved at the time of ordering |
| Database | Tables, constraints and ON DELETE rules match the design |
| Error pages | Custom 404, 500 and expired form pages, with no error details shown |
| Deployment | CSS loads with `DEBUG` off, the settings work with the transaction pooler, `/health/` shows 503 without details when the database fails |
| Sample data | The sample data command adds each order through the real steps, adds nothing on a second run and stops if an account is missing |

The security checks for the core feature are in `orders/tests_security.py`.
