"""Locust load test for Campus Events.

Each simulated user is a student who logs in once and then browses like a real
person: mostly the home page and event pages, some searches, sometimes a register
+ cancel, and a look at My registrations.

Before running, create the accounts (on the same database the app uses):
    flask --app app:create_app seed-load-test --students 200 --events 5 --capacity 1000

Run (see loadtest/README.md):
    locust -f loadtest/locustfile.py --host http://127.0.0.1:5000

Why this pushes CPU up: logging in checks the password with scrypt, which is
deliberately slow and CPU-heavy (that is what makes stolen password hashes hard
to crack). Every new simulated user logs in once, so ramping up users makes the
web instances' CPU rise quickly – that is what takes the Auto Scaling group past
its 50 % CPU target and makes it add instances.
"""
import itertools
import random
import re

from locust import HttpUser, between, events, task

CSRF_RE = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"|value="([^"]+)"[^>]*name="csrf_token"')
EVENT_LINK_RE = re.compile(r'href="/events/(\d+)"')
SEARCH_WORDS = ["load", "test", "hall", "event", "cloud", "night", "workshop", "talk"]

_user_numbers = itertools.count(1)


@events.init_command_line_parser.add_listener
def _add_options(parser):
    parser.add_argument("--lt-students", type=int, default=200, env_var="LT_STUDENTS",
                        help="How many loadtest-<n>@example.com students exist (same as seed-load-test --students)")
    parser.add_argument("--lt-password", default="loadtest123", env_var="LT_PASSWORD",
                        help="The shared password given to seed-load-test --password")


def csrf_token(html):
    match = CSRF_RE.search(html or "")
    return (match.group(1) or match.group(2)) if match else None


class StudentUser(HttpUser):
    wait_time = between(1, 3)  # seconds a "person" pauses between clicks

    def on_start(self):
        options = self.environment.parsed_options
        students = max(1, getattr(options, "lt_students", 200))
        password = getattr(options, "lt_password", "loadtest123")
        n = (next(_user_numbers) - 1) % students + 1
        self.email = f"loadtest-{n}@example.com"
        self.event_ids = []
        self.load_test_event_ids = []
        self.logged_in = False

        # 1. Open the login form to get its CSRF token.
        with self.client.get("/login", name="/login [form]", catch_response=True) as page:
            token = csrf_token(page.text)
            if page.status_code != 200 or not token:
                page.failure("Login form has no CSRF token")
                return
        # 2. Log in (the CPU-heavy step: scrypt password check on the server).
        with self.client.post("/login", name="/login [submit]", allow_redirects=False, catch_response=True,
                              data={"csrf_token": token, "email": self.email, "password": password}) as response:
            location = response.headers.get("Location", "")
            if response.status_code != 302 or "/login" in location:
                response.failure(f"Login failed for {self.email} (status {response.status_code}). "
                                 "Did you run seed-load-test with the same --password?")
                return
            response.success()
        self.logged_in = True

        # Learn which events exist, and which ones are safe to register for.
        self.event_ids = self._event_ids("/", "/ [home]")
        self.load_test_event_ids = self._event_ids("/?q=Load+test+event", "/?q=[search]")

    def _event_ids(self, url, name):
        response = self.client.get(url, name=name)
        return sorted({int(i) for i in EVENT_LINK_RE.findall(response.text or "")})

    @task(5)
    def browse_home(self):
        ids = self._event_ids("/", "/ [home]")
        if ids:
            self.event_ids = ids

    @task(3)
    def open_event(self):
        if self.event_ids:
            self.client.get(f"/events/{random.choice(self.event_ids)}", name="/events/[id]")

    @task(2)
    def search(self):
        self.client.get(f"/?q={random.choice(SEARCH_WORDS)}&available=1", name="/?q=[search]")

    @task(1)
    def register_then_cancel(self):
        # Only use load-test events, so real events are never touched.
        if not self.logged_in or not self.load_test_event_ids:
            return
        event_id = random.choice(self.load_test_event_ids)
        page = self.client.get(f"/events/{event_id}", name="/events/[id]")
        token = csrf_token(page.text)
        if not token:
            return
        if "Cancel my registration" not in page.text:
            with self.client.post(f"/events/{event_id}/register", name="/events/[id]/register",
                                  data={"csrf_token": token}, allow_redirects=False,
                                  catch_response=True) as response:
                if response.status_code != 302:
                    response.failure(f"Register returned {response.status_code}")
                    return
        with self.client.post(f"/events/{event_id}/cancel", name="/events/[id]/cancel",
                              data={"csrf_token": token}, allow_redirects=False,
                              catch_response=True) as response:
            if response.status_code != 302:
                response.failure(f"Cancel returned {response.status_code}")

    @task(1)
    def my_registrations(self):
        if self.logged_in:
            self.client.get("/my/registrations", name="/my/registrations")


@events.quitting.add_listener
def _report_failures(environment, **_kwargs):
    """Print a short failure summary at the end, and exit with code 1 if anything failed."""
    stats = environment.stats.total
    if stats.num_requests:
        print(f"\nRequests: {stats.num_requests}, failures: {stats.num_failures} "
              f"({100 * stats.num_failures / stats.num_requests:.2f} %)")
    for error in environment.stats.errors.values():
        print(f"  FAILED {error.method} {error.name}: {error.error} x{error.occurrences}")
    if stats.num_failures:
        environment.process_exit_code = 1
