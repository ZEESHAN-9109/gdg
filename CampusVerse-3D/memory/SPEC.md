# CampusVerse 3D — SPEC

Django 5.2 + SQLite + Django Templates + Bootstrap 5 (vendored) + CSS 3D. Project: /app/campusverse.
Hosted preview: backend/server.py runs migrate, seeds if user `student` is missing, and mounts Django ASGI (with static handler) at `/` under uvicorn :8001.
frontend/vite.config.ts proxies all paths to :8001 (Host preserved). /api/health is the FastAPI probe.
Python changes in /app/campusverse need `sudo supervisorctl restart backend` (uvicorn reload only watches /app/backend). Templates and static files are live.

## Apps & models
- accounts: Profile(user 1:1, role student|faculty|admin, department, year_of_study, student_id, phone, interests csv, bio). Roles map to Groups Students/Faculty/Administrators with perms (accounts/roles.py).
- campus: Building(name, slug, code, kind, map_x/y, width, depth, height, color, is_lost_found_desk…), Classroom(building, name unique per building, capacity, room_type).
- scheduler: ClassSession(subject, course_code, faculty, faculty_name, classroom, date, start/end, students M2M via Enrollment(unique), created_by, status scheduled|rescheduled|cancelled, change_note). Partial unique (classroom, date, start_time) when not cancelled.
- events: Event(title, category hackathon|workshop|seminar|cultural|sports|club, venue Building, organizer, start/end, registration_deadline, capacity, status published|cancelled); EventRegistration unique (event, student).
- lostfound: ItemReport(kind lost|found, item_name, category, description, date, building, location_detail, collection_point, contact_info private, photo, reporter, status open|claimed|returned, is_hidden); Claim unique (item, claimant), status pending|approved|rejected.
- notifications: Notification(recipient, title, message, kind class|event|lostfound|system, link, is_read, dedupe_key unique).

## Key flows
- Class create/edit runs conflict detection (room, faculty, students). On conflict, form errors plus suggested slots and free rooms. Students' classes auto-enroll the creator. Faculty/admin can tick "publish change" to notify students.
- Events: student-only register (deadline, capacity, unique); notify all students on create, registrants on update/cancel; reminders 24h ahead (middleware once/min + `send_reminders`).
- Lost & found: match score (category 40, keywords 35, date 15, location 10); notify both reporters at >=60. Claims only on open found items, never auto-approved; only the reporter approves/rejects; contact shown to reporter, admin, approved claimant. Admin moderation hides/unhides/deletes.
- Dashboards: /dashboard/ routes by role to /dashboard/student|faculty|admin/. 3D map at /campus/map/ (?highlight=slug); building page /campus/b/<slug>/.

## Seed facts (python manage.py seed_campus --reset; relative to today)
8 buildings (ACA, TEB, LIB, AUD, CAF, NEX, ADM = L&F desk, SPC), 15 classrooms, Mon–Sat timetable for this and next week (section A: student, diya, kabir, sara; section B: rohan, priya), 11 events (1 past, 1 cancelled, 1–2 today), 10 item reports, pending claims: student → diya's "Blue steel water bottle", kabir → student's "Calculus textbook".
Credentials: memory/test_credentials.md.
