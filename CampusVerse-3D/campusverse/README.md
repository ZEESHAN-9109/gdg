# CampusVerse 3D — Smart Campus Management Platform

A futuristic, fully functional campus platform for **students, faculty and administrators**, built with
**Python + Django + SQLite + Django Templates + Bootstrap 5 + Bootstrap Icons** and a **pure-CSS 3D campus**
(perspective, `transform-style: preserve-3d`, gradients). No React/Vue/Node/Tailwind. The only JavaScript is
~40 lines of vanilla JS for live countdowns and toast dismissal.

| Module | What it does |
|---|---|
| **Smart Class Scheduler** | Daily/weekly timetable, add/edit/delete classes, overlap detection (student, classroom, faculty), next class, highlighted free periods, filters (day/subject/classroom), alternative-slot suggestions, published schedule changes |
| **Campus Event Radar** | Category filters, details, register/cancel, participant counts, capacity & deadline rules, "today" highlight, live countdown, interest-based recommendations, notifications on create/update/cancel/approaching start |
| **Lost & Found Hub** | Lost/found reports with photo upload, search & filters, visual cards, claim requests, reporter approve/reject, mark returned, private contact info, intelligent match score |
| **3D Campus Dashboard** | Clickable CSS-3D buildings, heatmap halos, camera presets (Iso/Orbit/Top), today's timetable, next class, events, notifications, recent items, quick actions, activity summary |

---

## ⚡ Fastest path: install + run everything in one go

1. Install **Python 3.10–3.13** (see the checklist below). On Windows, tick **"Add python.exe to PATH"**.
2. Get the project onto your PC (section 2) and open the `campusverse` folder (the one with `manage.py`).
3. Run the one-click script. It creates the virtual environment, installs every package, builds the SQLite database, loads demo data and starts the server:
   - **Windows**: double-click **`setup_windows.bat`** (or run `setup_windows.bat` in Command Prompt).
   - **macOS / Linux**: `bash setup_mac_linux.sh`
4. Open **http://127.0.0.1:8000/** and log in as `student / Student@123` (or `faculty / Faculty@123`, `admin / Admin@123`).

Re-running the script is safe. It reuses the existing `venv` and skips seeding if data already exists.
The manual, step-by-step version of the same process is in section 3.

---

## 1. Install checklist

### A. Software to install on your PC (once)

| # | Software | Required? | Version | Download | Verify |
|---|---|---|---|---|---|
| 1 | **Python** (includes `pip`, `venv` and SQLite) | ✅ Required | 3.10, 3.11, 3.12 or 3.13 (3.11 recommended) | https://www.python.org/downloads/ | `python --version` (Windows) · `python3 --version` (macOS/Linux) |
| 2 | **Git** | Only for the GitHub route | any recent | https://git-scm.com/downloads | `git --version` |
| 3 | **A modern browser** | ✅ Required | Chrome / Edge / Firefox / Safari (latest) | — | — |
| 4 | **VS Code** (code editor) | Optional | any | https://code.visualstudio.com/ | — |
| 5 | **DB Browser for SQLite** (view `db.sqlite3`) | Optional | any | https://sqlitebrowser.org/ | — |

Linux only: on Ubuntu/Debian, install the venv module with `sudo apt install python3-venv python3-pip`.

### B. Python packages installed *inside* the virtual environment

These come from `requirements.txt`, so `pip install -r requirements.txt` installs all of them. Never install them globally.

| Package | Version | Why it is needed |
|---|---|---|
| **Django** | `>=5.2,<5.3` (tested 5.2.19) | Web framework: ORM, authentication, permissions, templates, forms, admin, CSRF |
| **Pillow** | `>=10.1` (tested 13.0.0) | `ImageField` photo uploads in Lost & Found + generated demo photos |
| **tzdata** | `>=2024.1` (tested 2026.6) | Time-zone data for `CAMPUS_TIME_ZONE` (required on Windows) |
| asgiref | auto (tested 3.13.0) | Django dependency |
| sqlparse | auto (tested 0.6.1) | Django dependency |

### C. Things you do NOT need to install
Node.js / npm, MySQL / PostgreSQL, Docker, Redis, any cloud account or API key. SQLite ships with Python, and
Bootstrap 5.3, Bootstrap Icons and the fonts are bundled in `static/vendor` and `static/fonts`, so the app runs fully offline.

### D. Virtual environment cheat-sheet

| Action | Windows (PowerShell) | Windows (cmd) | macOS / Linux |
|---|---|---|---|
| Create | `python -m venv venv` | `python -m venv venv` | `python3 -m venv venv` |
| Activate | `.\venv\Scripts\Activate.ps1` | `venv\Scripts\activate.bat` | `source venv/bin/activate` |
| Install packages | `pip install -r requirements.txt` | same | same |
| List installed | `pip list` | same | same |
| Deactivate | `deactivate` | `deactivate` | `deactivate` |

When the venv is active, your prompt starts with `(venv)`.

---

## 2. Get the project onto your PC

The Django project is the **`campusverse/`** folder. That is the only folder you need on your PC.
(The `backend/` and `frontend/` folders in the hosted workspace are hosting wrappers for the online preview only.)

### Option A — via GitHub (recommended)
1. In the Emergent workspace, click **"Save to GitHub"** (top bar), pick or create a repository and push.
2. On your PC, open a terminal (Windows: *PowerShell*; macOS: *Terminal*; Linux: your shell).
3. Clone the repository and go into the Django folder:
   ```bash
   git clone https://github.com/<your-username>/<your-repo>.git
   cd <your-repo>/campusverse
   ```

### Option B — download a ZIP
1. Use **Download code** in the Emergent workspace (or *Code → Download ZIP* on your GitHub repo).
2. Extract the ZIP, then open a terminal **inside the extracted `campusverse` folder** (the one that contains `manage.py`).

> Check: running `ls` (macOS/Linux) or `dir` (Windows) must show `manage.py`, `requirements.txt` and the app folders.

---

## 3. Step-by-step setup & run

### Windows (PowerShell)
```powershell
# 1. go to the project folder (the one with manage.py)
cd path\to\campusverse

# 2. create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1
#   If you see "running scripts is disabled", run this once and retry:
#   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 3. install dependencies (Django + Pillow)
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. create the SQLite database tables
python manage.py migrate

# 5. load realistic demo data + demo accounts
python manage.py seed_campus

# 6. start the server
python manage.py runserver
```

### macOS / Linux
```bash
cd path/to/campusverse
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_campus
python manage.py runserver
```

### 7. Open the app
Go to **http://127.0.0.1:8000/** and log in with a demo account:

| Role | Username | Password |
|---|---|---|
| Student | `student` | `Student@123` |
| Faculty | `faculty` | `Faculty@123` |
| Administrator | `admin` | `Admin@123` |

More demo users: `dr.iyer` (faculty, `Faculty@123`), and students `diya`, `kabir`, `sara`, `rohan`, `priya` (all `Student@123`).
The admin account is also a Django superuser, so it can open the raw data console at **/django-admin/**.

Stop the server with `Ctrl + C`. Next time you only need to run **step 2 (activate)** and **step 6 (runserver)**.

---

## 4. Useful commands

| Command | Purpose |
|---|---|
| `python manage.py seed_campus` | Seed buildings, rooms, two weeks of timetable, events, lost & found and users (skips if already seeded) |
| `python manage.py seed_campus --reset` | Wipe the demo data and re-seed, which refreshes the dates relative to today |
| `python manage.py send_reminders` | Generate "starting soon" notifications for events (next 24 h) and classes (next 60 min). Safe to run repeatedly; schedule it with cron or Windows Task Scheduler if you like |
| `python manage.py test` | Run the automated tests (19 tests: scheduling conflicts, event registration, lost-item claims) |
| `python manage.py createsuperuser` | Create your own administrator |
| `python manage.py runserver 0.0.0.0:8000` | Serve on your LAN so phones on the same Wi-Fi can open `http://<your-PC-IP>:8000` |

Reminders are also generated automatically on page loads (at most once a minute) by `notifications.middleware.ReminderMiddleware`,
so you don't need a background job for the demo.

---

## 5. Detailed file structure

```
campusverse/
├── manage.py                     # Django command-line entry point
├── requirements.txt              # Django 5.2 + Pillow (image uploads) + tzdata
├── setup_windows.bat             # one-click: venv → install → migrate → seed → runserver (Windows)
├── setup_mac_linux.sh            # same for macOS / Linux
├── .gitignore                    # excludes venv/, db.sqlite3, uploaded media, caches
├── README.md                     # this file
├── db.sqlite3                    # created by `migrate` (not committed)
├── campusverse/                  # project configuration package
│   ├── settings.py               # apps, SQLite, templates, static/media, auth, CSRF, reminder windows
│   ├── urls.py                   # root URL routing (+ dashboards, media serving, /django-admin/)
│   ├── wsgi.py / asgi.py         # server entry points
├── accounts/                     # users, roles, profile & settings
│   ├── models.py                 # Profile (role, department, year, interests…) + manage_users permission
│   ├── roles.py                  # role helpers, role → Django Group/permission map, @role_required
│   ├── signals.py                # auto-create Profile, sync groups/is_staff, create role groups after migrate
│   ├── forms.py                  # login, registration, profile, password and role forms
│   ├── views.py / urls.py        # login, logout, register, profile, admin user management
│   ├── context_processors.py     # exposes user_role / is_admin_role… to every template
│   └── admin.py, migrations/
├── campus/                       # buildings, classrooms, 3D map, dashboards
│   ├── models.py                 # Building (kind, map_x/y, width/depth/height, colour) & Classroom
│   ├── services.py               # live building stats + CSS heatmap level (idle/low/medium/high)
│   ├── dashboard.py              # student / faculty / admin dashboards + role router
│   ├── views.py / urls.py        # landing, 3D map, building detail, admin building/room CRUD, 404
│   ├── forms.py                  # building & classroom forms (map bounds validation)
│   ├── utils.py                  # BootstrapFormMixin (Bootstrap classes + data-testid) & paginate()
│   └── management/commands/seed_campus.py   # realistic sample data generator
├── scheduler/                    # Smart Class Scheduler
│   ├── models.py                 # ClassSession (+ DB constraints) & Enrollment (unique per student)
│   ├── services.py               # ★ scheduling algorithm: conflicts, free windows, slot suggestions
│   ├── forms.py                  # class form with conflict detection, smart-slot & filter forms
│   ├── views.py / urls.py        # timetable (day/week), add/edit/delete, smart scheduling page
│   └── tests.py                  # scheduling conflict tests
├── events/                       # Campus Event Radar
│   ├── models.py                 # Event (categories, deadline, capacity) & EventRegistration (unique)
│   ├── services.py               # counts, notifications, ★ interest-based recommendations
│   ├── forms.py, views.py, urls.py
│   └── tests.py                  # registration / capacity / deadline / reminder tests
├── lostfound/                    # Lost & Found Hub
│   ├── models.py                 # ItemReport (photo, private contact) & Claim (unique per user/item)
│   ├── services.py               # ★ lost↔found matching score + search filters
│   ├── forms.py, views.py, urls.py
│   └── tests.py                  # matching + claim approval/privacy tests
├── notifications/                # unified in-app notification center
│   ├── models.py                 # Notification (kind, link, read flag, dedupe key)
│   ├── services.py               # notify() helper (bulk, idempotent)
│   ├── reminders.py              # "approaching start time" reminders for events & classes
│   ├── middleware.py             # runs reminders lazily on page loads
│   ├── context_processors.py     # unread count + bell dropdown items
│   ├── views.py / urls.py        # center, open, mark read/all, delete
│   └── management/commands/send_reminders.py
├── templates/
│   ├── base.html                 # shared layout: glowing nav, bell with pulse badge, toasts, footer
│   ├── 403.html, 404.html
│   ├── includes/                 # campus_map.html (3D engine markup), event/item cards, timeline,
│   │                             # form_fields.html (generic Bootstrap form renderer), pagination
│   ├── registration/             # login.html, register.html
│   ├── dashboard/                # _layout.html + student.html, faculty.html, admin.html
│   ├── campus/                   # landing, map, building_detail, manage, form
│   ├── scheduler/                # timetable, class_form, class_confirm_delete, smart
│   ├── events/                   # list, detail, form, registrations
│   ├── lostfound/                # list, form, detail, moderation
│   ├── notifications/center.html
│   └── accounts/                 # profile.html, users_manage.html
├── static/
│   ├── css/base.css              # design tokens, glassmorphism, nav, buttons, forms, badges
│   ├── css/campus3d.css          # ★ CSS-only isometric 3D campus engine + heatmap + camera presets
│   ├── css/modules.css           # timetable, event cards, lost & found, notifications, landing
│   ├── js/app.js                 # live countdowns, toast auto-dismiss, confirm dialogs
│   ├── fonts/                    # Space Grotesk, DM Sans, JetBrains Mono (woff2, offline)
│   ├── images/
│   └── vendor/                   # Bootstrap 5.3 + Bootstrap Icons (offline copies)
└── media/                        # uploaded item photos (Django media storage)
```

---

## 6. How the smart features work

**Scheduling algorithm (`scheduler/services.py`)**
- Uses half-open intervals `[start, end)`: two classes conflict when `s1 < e2 and s2 < e1`, so back-to-back classes are allowed.
- `find_conflicts()` checks the proposed slot against the **classroom**, the **faculty member** and **every enrolled student** (cancelled classes are ignored).
- `suggest_slots()` merges everyone's busy intervals plus the room's bookings, finds free windows within 08:00–18:00 (skipping Sundays and past times), and ranks slots by how close they are to the preferred start.
- `free_classrooms()` lists rooms that are free at the exact time. A partial `UniqueConstraint(classroom, date, start_time)` and a `CheckConstraint(end > start)` protect the database too.

**Matching score (`lostfound/services.py`)**: Category match 40 + keyword overlap 35 (item name and description, stop-words removed) + date proximity 15 + same building 10 (or same type of building 4) = **0–100%**. Strong matches (≥ 60%) notify both reporters. Contact details are revealed only to the reporter, admins and a claimant whose claim the reporter approved.

**Event recommendations (`events/services.py`)**: Profile interests +50, past registrations in the category +10 each (up to 30), happening this week +10, popularity up to +10. Full or closed events are skipped.

**Heatmap (`campus/services.py`)**: activity = classes today × 2 + events this week × 3 + open items. The level relative to the busiest building drives a cyan, amber or violet pulsing halo in pure CSS.

---

## 7. Roles & permissions

Roles are stored on `Profile.role` and mirrored to Django **Groups** with real **permissions**. Views use
`@login_required`, `@permission_required(...)` and a custom `@role_required(...)` decorator, plus object-level checks.

| Capability | Student | Faculty | Admin |
|---|:-:|:-:|:-:|
| Personal timetable, add/edit/delete own classes | ✅ | ✅ | ✅ |
| Manage assigned classes, enroll students, publish schedule changes | — | ✅ | ✅ |
| Register / cancel for events | ✅ | — | — |
| Publish / edit / cancel own events, view registrations | — | ✅ | ✅ (all events) |
| Report items, submit claims, approve/reject claims on own reports | ✅ | ✅ | ✅ |
| Moderate lost & found (hide/unhide/delete) | — | — | ✅ |
| Manage users & roles, buildings & classrooms | — | — | ✅ |

New sign-ups are always students. An admin can promote users from **Manage users**.

---

## 8. Five-minute hackathon demo workflow

1. **Landing (logged out)**: show the 3D campus, switch the camera between *Iso / Orbit / Top*, and point out the heat halos.
2. **Log in as `student`**: the dashboard shows the next class countdown, today's timeline with green free periods, recommendations and potential lost-item matches.
3. **Click the Central Library building**: you get its classroom schedules, events at the venue and items reported there. Click a room to open its full schedule.
4. **Timetable → Add class**: pick a time that overlaps an existing class. The form blocks it, lists the conflicts and offers **suggested free slots** and **free rooms**. Click a suggestion and save.
5. **Events**: filter *Hackathon*, open *HackVerse*, **Register** (the participant count goes up), then cancel the registration.
6. **Lost & Found → "Blue Milton water bottle"**: show the **match score** breakdown against the found bottle. Open the found bottle: contact details are hidden and your claim is *pending*.
7. **Log in as `diya`** (the finder): approve the claim. Back as `student`, the contact details are now visible and a notification has arrived.
8. **Log in as `faculty`**: create an event (all students are notified), view registrations, edit a class with "publish change" ticked (enrolled students are notified).
9. **Log in as `admin`**: open the command center, the activity heatmap, the user role changes, the building editor (move a building's `map_x` and watch it move on the 3D map) and moderation.

---

## 9. Configuration (optional environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `DJANGO_SECRET_KEY` | dev key | **Set this in production** |
| `DJANGO_DEBUG` | `1` | `0` to disable debug pages |
| `DJANGO_ALLOWED_HOSTS` | `*` | Comma-separated host names |
| `CAMPUS_TIME_ZONE` | `UTC` | e.g. `Asia/Kolkata`, which controls "today", countdowns and reminders. Run `seed_campus --reset` after changing it |
| `CAMPUSVERSE_DB` | `./db.sqlite3` | Path of the SQLite file |
| `CV_CROSS_SITE_COOKIES` | off | `1` only when served inside an HTTPS iframe (hosted preview) |

Windows example: `$env:CAMPUS_TIME_ZONE="Asia/Kolkata"; python manage.py runserver`.
macOS/Linux example: `CAMPUS_TIME_ZONE=Asia/Kolkata python manage.py runserver`.

---

## 10. Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognised (Windows) | Reinstall Python from python.org and tick **"Add python.exe to PATH"**, or use `py` instead of `python` |
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again |
| `No module named django` | The virtual env isn't active. Activate it (step 2) and re-run `pip install -r requirements.txt` |
| `That port is already in use` | `python manage.py runserver 8080`, then open http://127.0.0.1:8080 |
| `no such table …` | You skipped `python manage.py migrate` |
| Pillow fails to install | Upgrade pip (`python -m pip install --upgrade pip`) and use Python 3.10–3.13 |
| Demo dates look old (no classes "today") | `python manage.py seed_campus --reset`, since the seed is relative to the day you run it |
| Start completely fresh | Stop the server, delete `db.sqlite3` and `media/lostfound/`, then `migrate` + `seed_campus` |
| CSRF verification failed | Open the site with the same host you started it on (`127.0.0.1` vs `localhost`) and refresh the page |

---

## 11. Pushing your own changes to GitHub from your PC

If you cloned with Option A:
```bash
git add .
git commit -m "Describe your change"
git push
```
If you started from a ZIP (Option B) and want your own repository:
```bash
cd path/to/campusverse
git init
git add .
git commit -m "CampusVerse 3D initial commit"
git branch -M main
git remote add origin https://github.com/<your-username>/campusverse-3d.git   # create the empty repo on github.com first
git push -u origin main
```
`.gitignore` already excludes `venv/`, `db.sqlite3`, uploaded media and caches. Anyone cloning just runs steps 2–6.

---

## 12. Tests

```bash
python manage.py test
```
- `scheduler/tests.py`: overlap maths, classroom and student conflicts, back-to-back allowed, cancelled slots freed, suggestions avoid busy time, form rejects overlaps and offers alternatives, timetable shows free periods.
- `events/tests.py`: register/cancel, duplicate registration blocked (DB constraint and view), capacity and deadline, role restrictions, reminder idempotency, cancel notifications.
- `lostfound/tests.py`: match ranking, contact hidden until approval, no auto-approval, only the reporter can review, duplicate/self claims blocked, reject and mark returned.
