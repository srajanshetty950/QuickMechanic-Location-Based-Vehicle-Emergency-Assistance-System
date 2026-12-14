<<<<<<< HEAD
# QuickMechanic Django + MySQL

QuickMechanic is a role-based roadside assistance demo built with Django, Jinja templates and MySQL. It includes customer, mechanic and app-admin screens.

## Main features

- Customer and mechanic registration without OTP verification
- Forgot Password with reset OTP and new password screen
- Customer garage, emergency booking, maintenance reminders and symptom helper
- Admin approval for mechanics and admin-created mechanic accounts
- Mechanic availability, service acceptance and booking status updates
- Live mechanic GPS sharing, OpenStreetMap tracking and Google Maps directions links
- Real-time-style customer-mechanic chat using authenticated polling
- Booking notifications for assignment, chat messages, status changes, estimates and invoices
- Repair estimate submission with customer approve/reject
- Final invoice submission with customer approve/reject
- Customer ratings and reviews after completed services

## Requirements

- Python 3.10+
- MySQL Server
- A browser that supports geolocation for live GPS sharing

## MySQL setup

Create the database before running migrations:

```sql
CREATE DATABASE quickmechanic_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

The default local database settings are:

- database: `quickmechanic_db`
- user: `root`
- password: `Shetty@123`
- host: `127.0.0.1`
- port: `3306`

You can override them with environment variables:

```bat
set MYSQL_DATABASE=quickmechanic_db
set MYSQL_USER=root
set MYSQL_PASSWORD=your_password
set MYSQL_HOST=127.0.0.1
set MYSQL_PORT=3306
```

## Run on Windows

Open a terminal in the `QuickMechanic_Django` folder:

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py create_qm_admin --name Admin --mobile 9999999999 --password ChangeMe123
python manage.py runserver
```

Then open:

```text
http://127.0.0.1:8000/
```

## Run customer, mechanic and admin side by side

On Windows, double-click `Run QuickMechanic - 3 Roles.bat`. It starts the Django server if needed and opens three browser windows at the customer, mechanic and admin login pages. Each window uses its own persistent browser profile, so signing in or out in one role does not affect the others. All three use the same Django server and database, so changes are shared; pages that poll for updates refresh automatically. If startup fails, the command window stays open with the error. Django output is saved in `runserver.log` and `runserver-error.log`.

The launcher uses Microsoft Edge or Google Chrome, whichever it finds first. Browser profiles are stored under `%LOCALAPPDATA%\QuickMechanic\BrowserProfiles`.

## Local check without MySQL

For a quick syntax/template/database check without MySQL, use SQLite temporarily:

```bat
set QM_SQLITE=1
python manage.py migrate
python manage.py check
```

Unset `QM_SQLITE` when you want to use MySQL again.

## Notes

- OTP values are displayed in the app for development. Connect an SMS provider before production.
- Browser GPS usually works on `localhost` or HTTPS.
- The live chat, notifications and tracking use browser polling, so they work without Django Channels or Redis.
- Before public deployment, add CSRF protection, HTTPS, secure cookies, stricter `ALLOWED_HOSTS`, rate limiting and production logging.
=======
# QuickMechanic-Location-Based-Vehicle-Emergency-Assistance-System
A full-stack, location-based web application that connects stranded vehicle owners with nearby mechanics in real time during roadside emergencies and breakdowns.
>>>>>>> d5948aae9665670d3c75837f78342e5461fb3aa1
