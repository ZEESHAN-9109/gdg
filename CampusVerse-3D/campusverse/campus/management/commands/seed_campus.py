"""python manage.py seed_campus [--reset] — realistic demo data for CampusVerse 3D."""
import io
from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Profile
from accounts.roles import ensure_role_groups
from campus.models import Building, Classroom
from events.models import Event, EventRegistration
from lostfound.models import Claim, ItemReport
from lostfound.services import notify_matches
from notifications.models import Notification
from notifications.reminders import run_due_reminders
from notifications.services import notify
from scheduler.models import ClassSession
from scheduler.services import find_conflicts, week_days

User = get_user_model()

USERS = [
    # username, password, first, last, role, department, year, interests
    ("admin", "Admin@123", "Ananya", "Rao", "admin", "Campus Operations", None, ""),
    ("faculty", "Faculty@123", "Vikram", "Sharma", "faculty", "Computer Science", None, "hackathon,seminar"),
    ("dr.iyer", "Faculty@123", "Meera", "Iyer", "faculty", "Computer Science", None, "workshop,club"),
    ("student", "Student@123", "Aarav", "Mehta", "student", "Computer Science", 3, "hackathon,workshop"),
    ("diya", "Student@123", "Diya", "Kapoor", "student", "Computer Science", 3, "cultural,club"),
    ("kabir", "Student@123", "Kabir", "Singh", "student", "Computer Science", 3, "sports,hackathon"),
    ("sara", "Student@123", "Sara", "Thomas", "student", "Computer Science", 3, "seminar,workshop"),
    ("rohan", "Student@123", "Rohan", "Verma", "student", "Electronics", 1, "sports"),
    ("priya", "Student@123", "Priya", "Nair", "student", "Electronics", 1, "cultural"),
]

BUILDINGS = [
    # name, slug, code, kind, x, y, w, d, h, color, floors, desk, hours, description
    ("Aryabhata Academic Block", "aryabhata-block", "ACA", "academic", 40, 40, 150, 90, 90, "#22D3EE", 4, False,
     "07:30–19:00", "Main lecture halls for first to final year undergraduate courses."),
    ("Tesla Engineering Block", "tesla-block", "TEB", "academic", 40, 170, 90, 150, 120, "#38BDF8", 5, False,
     "08:00–20:00", "Engineering labs, computing clusters and the AI research floor."),
    ("Central Library", "central-library", "LIB", "library", 230, 40, 120, 120, 110, "#A855F7", 4, False,
     "08:00–23:00", "120,000 volumes, silent reading halls, seminar room and 24×7 digital lounge."),
    ("Grand Auditorium", "grand-auditorium", "AUD", "auditorium", 390, 40, 130, 110, 70, "#8B5CF6", 2, False,
     "Event hours", "800-seat auditorium for convocations, hackathons and cultural nights."),
    ("Orbit Cafeteria", "orbit-cafeteria", "CAF", "cafeteria", 180, 200, 110, 80, 45, "#F59E0B", 1, False,
     "07:00–22:00", "Multi-cuisine food court with open-air terrace seating."),
    ("Nexus Student Activity Center", "nexus-activity-center", "NEX", "activity", 330, 200, 110, 100, 80, "#34D399", 3,
     False, "09:00–22:00", "Club rooms, maker studio, music room and the student council office."),
    ("Administration Block", "admin-block", "ADM", "admin", 40, 370, 120, 80, 100, "#60A5FA", 3, True,
     "09:00–17:30", "Registrar, accounts, and the official Lost & Found collection desk (ground floor)."),
    ("Sports Complex", "sports-complex", "SPC", "sports", 220, 340, 290, 170, 30, "#2DD4BF", 1, False,
     "06:00–21:00", "Football turf, indoor arena, courts and fitness centre."),
]

ROOMS = {
    "ACA": [("A-101", 1, 80, "lecture"), ("A-102", 1, 80, "lecture"), ("A-201", 2, 60, "lecture"), ("A-202", 2, 60, "lecture")],
    "TEB": [("T-Lab1", 1, 40, "lab"), ("T-Lab2", 1, 40, "lab"), ("T-301", 3, 90, "lecture")],
    "LIB": [("L-Seminar", 2, 50, "seminar"), ("L-Discussion", 3, 16, "seminar")],
    "AUD": [("Main Hall", 0, 800, "lecture"), ("Mini Theatre", 1, 150, "lecture")],
    "NEX": [("N-Club Room", 1, 40, "seminar"), ("N-Studio", 2, 30, "studio")],
    "ADM": [("Board Room", 2, 25, "seminar")],
    "SPC": [("Indoor Arena", 0, 300, "studio")],
}

# weekday -> list of (subject, code, faculty username, room, start, end, section)
TIMETABLE = {
    0: [("Data Structures", "CS301", "faculty", "A-101", "09:00", "10:00", "A"),
        ("Operating Systems", "CS302", "dr.iyer", "A-102", "10:15", "11:15", "A"),
        ("Engineering Physics", "PH101", "dr.iyer", "A-201", "11:30", "12:30", "B"),
        ("DBMS Lab", "CS305L", "faculty", "T-Lab1", "13:00", "15:00", "A")],
    1: [("Computer Networks", "CS303", "dr.iyer", "A-201", "09:00", "10:30", "A"),
        ("Discrete Mathematics", "MA201", "faculty", "A-101", "11:00", "12:00", "A"),
        ("Technical Writing Seminar", "HS210", "dr.iyer", "L-Seminar", "14:00", "15:00", "A")],
    2: [("Data Structures", "CS301", "faculty", "A-101", "09:00", "10:00", "A"),
        ("Operating Systems", "CS302", "dr.iyer", "A-102", "11:00", "12:00", "A"),
        ("Applied Chemistry", "CH101", "faculty", "A-102", "13:00", "14:00", "B"),
        ("AI & Machine Learning", "CS401", "faculty", "T-301", "15:00", "16:30", "A")],
    3: [("Computer Networks", "CS303", "dr.iyer", "A-201", "10:00", "11:30", "A"),
        ("OS Lab", "CS302L", "dr.iyer", "T-Lab2", "13:00", "15:00", "A")],
    4: [("Discrete Mathematics", "MA201", "faculty", "A-101", "09:00", "10:00", "A"),
        ("AI & Machine Learning", "CS401", "faculty", "T-301", "10:15", "11:15", "A"),
        ("Data Structures Tutorial", "CS301T", "faculty", "A-202", "12:00", "13:00", "A"),
        ("Electronics Lab", "EC102L", "dr.iyer", "T-Lab2", "14:00", "15:30", "B")],
    5: [("Project Studio", "CS499", "faculty", "N-Studio", "10:00", "12:00", "A")],
}
SECTIONS = {"A": ["student", "diya", "kabir", "sara"], "B": ["rohan", "priya"]}


def make_photo(label, color):
    """Generate a stylised placeholder photo with Pillow (keeps the demo fully offline)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    w, h = 640, 480
    img = Image.new("RGB", (w, h), "#0B1120")
    draw = ImageDraw.Draw(img)
    r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
    for y in range(h):
        t = y / h
        draw.line([(0, y), (w, y)], fill=(int(11 + (r - 11) * t * 0.55), int(17 + (g - 17) * t * 0.55), int(32 + (b - 32) * t * 0.55)))
    for i in range(0, w, 40):
        draw.line([(i, 0), (i, h)], fill=(30, 50, 80))
    draw.ellipse([w / 2 - 110, h / 2 - 130, w / 2 + 110, h / 2 + 90], outline=color, width=6)
    try:
        font = ImageFont.load_default(size=34)
    except TypeError:
        font = ImageFont.load_default()
    text = label[:28]
    tw = draw.textlength(text, font=font)
    draw.text(((w - tw) / 2, h - 90), text, fill="#F8FAFC", font=font)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82)
    return ContentFile(buf.getvalue())


class Command(BaseCommand):
    help = "Seed CampusVerse 3D with buildings, classrooms, timetable, events, lost & found and demo accounts."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing demo data first.")

    @transaction.atomic
    def handle(self, *args, **opts):
        ensure_role_groups()
        if opts["reset"]:
            for model in (Notification, Claim, ItemReport, EventRegistration, Event, ClassSession, Classroom, Building):
                model.objects.all().delete()
            User.objects.filter(username__in=[u[0] for u in USERS]).delete()
        elif Building.objects.exists():
            self.stdout.write(self.style.WARNING("Campus already seeded — run with --reset to rebuild."))
            return

        users = self._users()
        rooms = self._campus()
        self._timetable(users, rooms)
        self._events(users)
        self._lostfound(users)
        for u in users.values():
            notify([u], "Welcome to CampusVerse 3D", "Your smart campus is online. Tap any building on the 3D map to explore it.",
                   "system", "/campus/map/")
        run_due_reminders()
        self.stdout.write(self.style.SUCCESS(
            "Seeded CampusVerse 3D. Logins: student / Student@123 · faculty / Faculty@123 · admin / Admin@123"
        ))

    def _users(self):
        out = {}
        for username, pwd, first, last, role, dept, year, interests in USERS:
            u = User.objects.create_user(username, f"{username.replace('.', '')}@novatech.edu", pwd,
                                         first_name=first, last_name=last)
            if role == "admin":
                u.is_superuser = True
                u.save()
            p = u.profile
            p.role, p.department, p.year_of_study, p.interests = role, dept, year, interests
            p.student_id = f"NIT{2022 + (year or 0)}{u.pk:04d}" if role == "student" else f"STAFF{u.pk:03d}"
            p.save()
            out[username] = u
        return out

    def _campus(self):
        rooms = {}
        for name, slug, code, kind, x, y, w, d, h, color, floors, desk, hours, desc in BUILDINGS:
            b = Building.objects.create(
                name=name, slug=slug, code=code, kind=kind, map_x=x, map_y=y, width=w, depth=d, height=h,
                color=color, floors=floors, is_lost_found_desk=desk, open_hours=hours, description=desc,
            )
            for rname, floor, cap, rtype in ROOMS.get(code, []):
                rooms[rname] = Classroom.objects.create(building=b, name=rname, floor=floor, capacity=cap, room_type=rtype)
        return rooms

    def _timetable(self, users, rooms):
        today = timezone.localdate()
        days = week_days(today) + week_days(today + timedelta(days=7))
        for day in days:
            for subject, code, fac, room, start, end, section in TIMETABLE.get(day.weekday(), []):
                s = ClassSession.objects.create(
                    subject=subject, course_code=code, faculty=users[fac], classroom=rooms[room], date=day,
                    start_time=time.fromisoformat(start), end_time=time.fromisoformat(end), created_by=users[fac],
                )
                s.students.set([users[n] for n in SECTIONS[section]])
        # A guest lecture shortly after "now" so the dashboard always has a live next class.
        now = timezone.localtime()
        hour = now.hour + 1
        if today.weekday() != 6 and 8 <= hour <= 19:
            start, end = time(hour, 0), time(hour + 1, 0)
            section = [users[n] for n in SECTIONS["A"]]
            for room in ("A-202", "T-301", "L-Seminar"):
                if not find_conflicts(today, start, end, rooms[room], section, users["faculty"]):
                    s = ClassSession.objects.create(
                        subject="Cloud Computing Guest Lecture", course_code="CS499G", faculty=users["faculty"],
                        classroom=rooms[room], date=today, start_time=start, end_time=end, created_by=users["faculty"],
                    )
                    s.students.set(section)
                    break

    def _events(self, users):
        now = timezone.localtime()
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)

        def at(days, hour, minute=0):
            return midnight + timedelta(days=days, hours=hour, minutes=minute)

        soon = (now + timedelta(hours=3)).replace(minute=0, second=0, microsecond=0)
        later = (now + timedelta(hours=5)).replace(minute=0, second=0, microsecond=0)
        b = {x.code: x for x in Building.objects.all()}
        F, I = users["faculty"], users["dr.iyer"]
        specs = [
            ("HackVerse 24h Hackathon", "hackathon", "AUD", "Main Hall", F, "Coding Club", at(2, 9), timedelta(hours=24), 200,
             "Build anything that makes campus life smarter. Mentors from industry, free food, ₹1,00,000 prize pool. Teams of 2–4."),
            ("Generative AI Hands-on Workshop", "workshop", "TEB", "T-301", I, "AI Research Group", soon, timedelta(hours=2), 60,
             "Prompting, embeddings and building a tiny RAG app — bring your laptop."),
            ("Quantum Computing: Beyond the Hype", "seminar", "LIB", "L-Seminar", F, "Physics Society", at(4, 15), timedelta(hours=2), 120,
             "Guest talk by Dr. R. Banerjee on qubits, error correction and near-term applications."),
            ("Rhythm — Spring Cultural Night", "cultural", "AUD", "Main Hall", I, "Cultural Committee", at(6, 18), timedelta(hours=3), 500,
             "Dance, music, stand-up and the battle of bands. Dress code: neon."),
            ("Inter-Department Football League", "sports", "SPC", "Football turf", F, "Sports Council", at(3, 16), timedelta(hours=3), 80,
             "Knock-out league — register your department squad of 11 + 3 substitutes."),
            ("Robotics Club Build Night", "club", "NEX", "N-Studio", I, "Robotics Club", at(1, 17), timedelta(hours=3), 40,
             "Line-follower bot sprint. Components provided; first-timers welcome."),
            ("Startup Pitch Clinic", "seminar", "ADM", "Board Room", F, "E-Cell", at(8, 11), timedelta(hours=2), 30,
             "Get feedback on your pitch deck from alumni founders."),
            ("Open Mic at Orbit", "cultural", "CAF", "Terrace", I, "Literary Club", later, timedelta(hours=2), 100,
             "Poetry, acoustic sets and storytelling over chai."),
            ("Campus Photography Walk", "club", "LIB", "Front lawns", I, "Lens Club", at(10, 7), timedelta(hours=2), 35,
             "Golden-hour walk across campus. Phones and DSLRs equally welcome."),
            ("Freshers' Welcome", "cultural", "AUD", "Main Hall", I, "Student Council", at(-10, 17), timedelta(hours=3), 600,
             "The welcome evening for the new batch."),
        ]
        events = []
        for title, cat, code, spot, org, org_name, start, dur, cap, desc in specs:
            deadline = max(now + timedelta(minutes=30), start - timedelta(hours=12)) if start > now else start - timedelta(days=1)
            deadline = min(deadline, start)
            events.append(Event.objects.create(
                title=title, category=cat, venue=b[code], venue_detail=spot, organizer=org, organizer_name=org_name,
                start=start, end=start + dur, registration_deadline=deadline, capacity=cap, description=desc,
            ))
        Event.objects.create(
            title="Chess Club Rapid Tournament", category="club", venue=b["NEX"], venue_detail="N-Club Room", organizer=I,
            organizer_name="Chess Club", start=at(5, 14), end=at(5, 17), registration_deadline=at(4, 20), capacity=32,
            status="cancelled", description="Cancelled due to venue maintenance — will be rescheduled.",
        )
        regs = {
            0: ["student", "kabir", "diya", "sara"], 1: ["student", "sara"], 2: ["sara"], 3: ["diya", "priya", "rohan"],
            4: ["kabir", "rohan"], 5: ["student", "kabir"], 7: ["diya"], 9: ["student", "diya", "kabir", "sara", "rohan", "priya"],
        }
        for idx, names in regs.items():
            for n in names:
                EventRegistration.objects.create(event=events[idx], student=users[n])

    def _lostfound(self, users):
        today = timezone.localdate()
        b = {x.code: x for x in Building.objects.all()}
        desk = b["ADM"]
        specs = [
            # reporter, kind, name, category, building, spot, days_ago, collection, description, colour
            ("student", "lost", "Blue Milton water bottle", "accessories", "LIB", "2nd floor reading hall", 1, None,
             "Steel blue Milton bottle with a NASA sticker and a small dent near the cap.", None),
            ("diya", "found", "Blue steel water bottle", "accessories", "LIB", "Reading hall, 2nd floor", 0, desk,
             "Found a blue steel bottle with a NASA sticker under a reading table.", "#38BDF8"),
            ("sara", "lost", "Black HP laptop charger", "electronics", "TEB", "T-Lab1", 3, None,
             "65W HP charger with a black cable, tape label 'ST' on the brick.", None),
            ("faculty", "found", "Laptop charger 65W black", "electronics", "TEB", "T-Lab1 workstation 12", 2, desk,
             "Black 65W HP laptop charger left plugged in at the lab.", "#A855F7"),
            ("rohan", "lost", "Grey Wildcraft backpack", "bags", "SPC", "Indoor arena benches", 4, None,
             "Grey backpack with football boots and a blue towel inside.", None),
            ("priya", "found", "Green canvas backpack", "bags", "SPC", "Near the football turf", 1, desk,
             "Dark green canvas backpack with notebooks inside.", "#34D399"),
            ("student", "found", "Calculus textbook (Thomas)", "books", "ACA", "A-101 last bench", 5, b["LIB"],
             "Thomas' Calculus 14th edition, name scribbled on first page is faded.", "#F59E0B"),
            ("kabir", "found", "College ID card (CSE)", "id_card", "CAF", "Billing counter", 2, desk,
             "Blue-lanyard CSE department ID card found at the cafeteria counter.", "#22D3EE"),
            ("priya", "lost", "Silver Casio watch", "accessories", "NEX", "Music room", 6, None,
             "Silver Casio analog watch with a metal strap.", None),
        ]
        reports = []
        for reporter, kind, name, cat, code, spot, ago, collection, desc, colour in specs:
            r = ItemReport(
                kind=kind, item_name=name, category=cat, building=b[code], location_detail=spot,
                date=today - timedelta(days=ago), collection_point=collection, description=desc,
                contact_info=f"{users[reporter].email} · +91 98{users[reporter].pk:02d} 55 0{ago}{ago}",
                reporter=users[reporter],
            )
            photo = make_photo(name, colour) if colour else None
            if photo:
                r.photo.save(f"seed-{kind}-{len(reports)}.jpg", photo, save=False)
            r.save()
            reports.append(r)
        ItemReport.objects.create(
            kind="found", item_name="Car keys with red keychain", category="keys", building=desk, location_detail="Reception",
            date=today - timedelta(days=9), collection_point=desk, description="Hyundai key with a red keychain.",
            contact_info="lostfound@novatech.edu", reporter=users["admin"], status="returned",
        )
        Claim.objects.create(item=reports[1], claimant=users["student"],
                             message="It's mine — the NASA sticker is from the space-week fest and the dent is on the cap side.")
        Claim.objects.create(item=reports[6], claimant=users["kabir"],
                             message="My Thomas' Calculus — has pencil notes on chapter 5 and a bus pass used as bookmark.")
        for r in reports:
            if r.kind == "lost":
                notify_matches(r)
