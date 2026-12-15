
import os
import sqlite3
import hashlib
import hmac
import requests

from datetime import datetime, timezone
from functools import wraps
from flask import (
    Flask, g, jsonify, request, render_template,
    redirect, url_for, flash, session
)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.environ.get(
    "DATABASE_PATH",
    os.path.join(BASE_DIR, "aegis.db")
)

STATIC_USERS = {
    "developer1": {
        "name": "Developer 1",
        "role": "Admin",
        "salt": "a1b2c3d4e5f60708",
        "password_hash": "0c236680908e16a1fa4504cbeb6a58725c4e7a14e9588d0c1efeaa62cea8fd52"
    },
    "developer2": {
        "name": "Developer 2",
        "role": "Developer",
        "salt": "b1c2d3e4f5060718",
        "password_hash": "ff169a1b5d8e7eb50cfea89c457a47adf611473ba347117fc2aafb0cd58cb323"
    },
    "developer3": {
        "name": "Developer 3",
        "role": "Developer",
        "salt": "c1d2e3f405160728",
        "password_hash": "50007b67a71f5ac52174d5a05ab7f397223978eb286cbcc5c90267dbe7900034"
    },
    "developer4": {
        "name": "Developer 4",
        "role": "Developer",
        "salt": "d1e2f30415263748",
        "password_hash": "b79f8ad15914a33a829be0dfcabcfbde5bac4b32fd3420fc5846e693013f8053"
    },
}


# GitHub configuration
GITHUB_OWNER = os.environ.get("GITHUB_REPO_OWNER", "bmr3256")
GITHUB_REPO = os.environ.get(
    "GITHUB_REPO_NAME", "Aegis_Finals-Project"
)

GITHUB_USERS = {
    "developer1": os.environ.get(
        "GITHUB_USER_DEVELOPER1", "bmr3256"
    ),
    "developer2": os.environ.get(
        "GITHUB_USER_DEVELOPER2", "developer2"
    ),
    "developer3": os.environ.get(
        "GITHUB_USER_DEVELOPER3", "developer3"
    ),
    "developer4": os.environ.get(
        "GITHUB_USER_DEVELOPER4", "developer4"
    ),
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def verify_password(username, password):
    user = STATIC_USERS.get(username.lower().strip())

    if not user:
        return False

    candidate = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(user["salt"]),
        260000
    ).hex()

    return hmac.compare_digest(
        candidate, user["password_hash"]
    )


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY", "dev-only-change-this-key"
        ),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        DATABASE=DATABASE,
    )

    if test_config:
        app.config.update(test_config)

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")

        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        db = g.pop("db", None)

        if db is not None:
            db.close()

    def init_db():
        db = get_db()

        db.executescript("""
        CREATE TABLE IF NOT EXISTS developers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS features (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Backlog',
            priority TEXT NOT NULL DEFAULT 'Medium',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS system_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            status TEXT NOT NULL,
            message TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS github_commits (
            sha TEXT PRIMARY KEY,
            author_login TEXT,
            author_name TEXT,
            developer_key TEXT,
            message TEXT NOT NULL,
            commit_url TEXT,
            committed_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS jenkins_builds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_name TEXT NOT NULL,
            build_number INTEGER NOT NULL,
            result TEXT NOT NULL,
            branch TEXT,
            commit_sha TEXT,
            author TEXT,
            build_url TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(job_name, build_number)
        );

        CREATE TABLE IF NOT EXISTS webex_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id TEXT UNIQUE,
            build_number INTEGER,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)

        db.execute(
            """
            INSERT OR IGNORE INTO system_state
            (id, status, message, updated_at)
            VALUES (1, ?, ?, ?)
            """,
            (
                "Operational",
                "All systems are running normally.",
                now()
            )
        )

        db.commit()

    def log(action, details):
        username = session.get("username")

        if username in STATIC_USERS and action not in (
            "User login", "User logout"
        ):
            details = (
                f"{STATIC_USERS[username]['name']}: {details}"
            )

        db = get_db()

        db.execute(
            """
            INSERT INTO activity_logs
            (action, details, created_at)
            VALUES (?, ?, ?)
            """,
            (action, details, now())
        )

        db.commit()

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "username" not in session:
                if request.is_json or request.path.startswith("/api/"):
                    return jsonify({
                        "error": "Authentication required."
                    }), 401

                return redirect(
                    url_for("login", next=request.path)
                )

            return view(*args, **kwargs)

        return wrapped

    @app.context_processor
    def inject_session_user():
        username = session.get("username")

        return {
            "session_user": (
                STATIC_USERS.get(username)
                if username in STATIC_USERS
                else {"name": "", "role": ""}
            )
        }

    @app.before_request
    def ensure_db():
        init_db()

    # --------------------------------------------------
    # LOGIN
    # --------------------------------------------------

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get(
                "username", ""
            ).strip().lower()

            password = request.form.get("password", "")

            if verify_password(username, password):
                session.clear()
                session["username"] = username

                log(
                    "User login",
                    STATIC_USERS[username]["name"]
                )

                destination = request.args.get("next", "")

                if (
                    not destination.startswith("/")
                    or destination.startswith("//")
                ):
                    destination = url_for("index")

                return redirect(destination)

            flash("Invalid username or password.", "error")

        return render_template("login.html")

    @app.post("/logout")
    def logout():
        username = session.get("username")
        session.clear()

        if username in STATIC_USERS:
            log(
                "User logout",
                STATIC_USERS[username]["name"]
            )

        return redirect(url_for("login"))

    # --------------------------------------------------
    # GITHUB INTEGRATION
    # --------------------------------------------------

    def refresh_github_commits():
        db = get_db()

        url = (
            f"https://api.github.com/repos/"
            f"{GITHUB_OWNER}/{GITHUB_REPO}/commits"
        )

        headers = {
            "Accept": "application/vnd.github+json"
        }

        github_token = os.environ.get("GITHUB_TOKEN")

        if github_token:
            headers["Authorization"] = (
                f"Bearer {github_token}"
            )

        response = requests.get(
            url,
            headers=headers,
            params={"per_page": 30},
            timeout=15
        )

        response.raise_for_status()

        commits = response.json()

        username_map = {
            username.lower(): developer
            for developer, username in GITHUB_USERS.items()
        }

        added = 0

        for item in commits:
            commit_data = item.get("commit", {})
            author_data = item.get("author") or {}

            author_login = author_data.get("login", "")
            author_name = (
                commit_data.get("author") or {}
            ).get("name", "Unknown Developer")

            developer_key = username_map.get(
                author_login.lower()
            )

            committed_at = (
                commit_data.get("committer") or {}
            ).get("date") or now()

            result = db.execute(
                """
                INSERT OR IGNORE INTO github_commits
                (
                    sha, author_login, author_name,
                    developer_key, message,
                    commit_url, committed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.get("sha"),
                    author_login,
                    author_name,
                    developer_key,
                    commit_data.get("message", ""),
                    item.get("html_url", ""),
                    committed_at
                )
            )

            if result.rowcount:
                added += 1

        db.commit()

        return added

    @app.post("/integrations/github/refresh")
    @login_required
    def github_refresh():
        try:
            added = refresh_github_commits()

            flash(
                f"GitHub updated. {added} new commits retrieved.",
                "success"
            )

        except requests.RequestException as error:
            app.logger.exception("GitHub refresh failed")

            flash(
                "Unable to retrieve GitHub commits. "
                "Check your repository settings or connection.",
                "error"
            )

        return redirect(url_for("index"))

    # --------------------------------------------------
    # JENKINS WEBHOOK
    # --------------------------------------------------

    @app.post("/api/jenkins/webhook")
    def jenkins_webhook():
        secret = os.environ.get("JENKINS_WEBHOOK_SECRET")

        if not secret:
            return jsonify({
                "error": "Jenkins webhook secret is not configured."
            }), 503

        supplied_secret = request.headers.get(
            "X-Aegis-Webhook-Secret", ""
        )

        if not hmac.compare_digest(
            secret, supplied_secret
        ):
            return jsonify({
                "error": "Invalid webhook secret."
            }), 401

        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "A JSON object is required."
            }), 400

        try:
            build_number = int(data.get("build_number"))
        except (TypeError, ValueError):
            return jsonify({
                "error": "A valid build number is required."
            }), 400

        job_name = str(
            data.get("job_name", "Social Coding Pipeline")
        )

        result = str(data.get("result", "UNKNOWN")).upper()

        allowed_results = (
            "SUCCESS", "FAILURE", "UNSTABLE", "ABORTED"
        )

        if result not in allowed_results:
            return jsonify({
                "error": "Invalid build result."
            }), 400

        branch = str(data.get("branch", "main"))
        commit_sha = str(data.get("commit_sha", "Unknown"))
        author = str(data.get("author", "Unknown Developer"))
        build_url = str(data.get("build_url", ""))
        created_at = str(data.get("created_at") or now())

        db = get_db()

        db.execute(
            """
            INSERT INTO jenkins_builds
            (
                job_name, build_number, result,
                branch, commit_sha, author,
                build_url, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(job_name, build_number)
            DO UPDATE SET
                result=excluded.result,
                branch=excluded.branch,
                commit_sha=excluded.commit_sha,
                author=excluded.author,
                build_url=excluded.build_url,
                created_at=excluded.created_at
            """,
            (
                job_name,
                build_number,
                result,
                branch,
                commit_sha,
                author,
                build_url,
                created_at
            )
        )

        webex_message = str(
            data.get("webex_message", "")
        ).strip()

        webex_message_id = data.get("webex_message_id")

        if webex_message:
            db.execute(
                """
                INSERT OR IGNORE INTO webex_notifications
                (message_id, build_number, message, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    webex_message_id,
                    build_number,
                    webex_message,
                    created_at
                )
            )

        db.commit()

        return jsonify({
            "message": "Jenkins build recorded.",
            "build_number": build_number,
            "result": result
        }), 200

    # --------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------

    def get_integration_feed(db):
        feed = []

        commits = db.execute(
            """
            SELECT * FROM github_commits
            ORDER BY committed_at DESC LIMIT 10
            """
        ).fetchall()

        for item in commits:
            feed.append({
                "source": "GitHub",
                "title": "Commit",
                "details": (
                    f"{item['author_name']}: "
                    f"{item['message'].splitlines()[0]}"
                ),
                "created_at": item["committed_at"],
                "url": item["commit_url"]
            })

        builds = db.execute(
            """
            SELECT * FROM jenkins_builds
            ORDER BY id DESC LIMIT 10
            """
        ).fetchall()

        for item in builds:
            feed.append({
                "source": "Jenkins",
                "title": (
                    f"Build #{item['build_number']} "
                    f"— {item['result']}"
                ),
                "details": (
                    f"{item['author']} · {item['branch']}"
                ),
                "created_at": item["created_at"],
                "url": item["build_url"]
            })

        messages = db.execute(
            """
            SELECT * FROM webex_notifications
            ORDER BY id DESC LIMIT 10
            """
        ).fetchall()

        for item in messages:
            feed.append({
                "source": "Webex",
                "title": "Deployment notification",
                "details": item["message"],
                "created_at": item["created_at"],
                "url": ""
            })

        return sorted(
            feed,
            key=lambda item: item["created_at"],
            reverse=True
        )[:20]

    @app.get("/")
    @login_required
    def index():
        db = get_db()

        developers = db.execute(
            "SELECT * FROM developers ORDER BY id DESC"
        ).fetchall()

        features = db.execute(
            "SELECT * FROM features ORDER BY id DESC"
        ).fetchall()

        state = db.execute(
            "SELECT * FROM system_state WHERE id=1"
        ).fetchone()

        logs = db.execute(
            """
            SELECT * FROM activity_logs
            ORDER BY id DESC LIMIT 8
            """
        ).fetchall()

        github_commits = db.execute(
            """
            SELECT * FROM github_commits
            ORDER BY committed_at DESC LIMIT 10
            """
        ).fetchall()

        jenkins_builds = db.execute(
            """
            SELECT * FROM jenkins_builds
            ORDER BY id DESC LIMIT 10
            """
        ).fetchall()

        webex_notifications = db.execute(
            """
            SELECT * FROM webex_notifications
            ORDER BY id DESC LIMIT 10
            """
        ).fetchall()

        github_stats = []

        for developer, username in GITHUB_USERS.items():
            count = db.execute(
                """
                SELECT COUNT(*) FROM github_commits
                WHERE developer_key=?
                """,
                (developer,)
            ).fetchone()[0]

            github_stats.append({
                "account": developer,
                "username": username,
                "count": count
            })

        integration_feed = get_integration_feed(db)

        return render_template(
            "index.html",
            developers=developers,
            features=features,
            state=state,
            logs=logs,
            github_commits=github_commits,
            github_stats=github_stats,
            jenkins_builds=jenkins_builds,
            webex_notifications=webex_notifications,
            integration_feed=integration_feed
        )

    # --------------------------------------------------
    # DEVELOPER MANAGEMENT
    # --------------------------------------------------

    @app.post("/developers")
    @login_required
    def add_developer():
        data = request.form if request.form else (
            request.get_json(silent=True) or {}
        )

        name, role, email = (
            str(data.get(key, "")).strip()
            for key in ("name", "role", "email")
        )

        if not name or not role or not email or "@" not in email:
            return api_or_flash(
                "Developer name, role, and valid email are required.",
                400
            )

        try:
            db = get_db()

            db.execute(
                """
                INSERT INTO developers
                (name, role, email, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (name, role, email, now())
            )

            db.commit()
            log("Developer added", f"{name} ({role})")

        except sqlite3.IntegrityError:
            return api_or_flash(
                "That email address is already registered.",
                409
            )

        return after_mutation("Developer added successfully.")

    @app.post("/developers/<int:developer_id>/delete")
    @login_required
    def delete_developer(developer_id):
        db = get_db()

        row = db.execute(
            "SELECT name FROM developers WHERE id=?",
            (developer_id,)
        ).fetchone()

        if not row:
            return api_or_flash("Developer not found.", 404)

        db.execute(
            "DELETE FROM developers WHERE id=?",
            (developer_id,)
        )

        db.commit()
        log("Developer removed", row["name"])

        return after_mutation("Developer removed.")

    # --------------------------------------------------
    # FEATURE MANAGEMENT
    # --------------------------------------------------

    @app.post("/features")
    @login_required
    def add_feature():
        data = request.form if request.form else (
            request.get_json(silent=True) or {}
        )

        title = str(data.get("title", "")).strip()
        description = str(data.get("description", "")).strip()
        priority = str(
            data.get("priority", "Medium")
        ).strip()

        if not title:
            return api_or_flash("Feature title is required.", 400)

        if priority not in ("Low", "Medium", "High"):
            return api_or_flash("Invalid priority.", 400)

        db = get_db()

        db.execute(
            """
            INSERT INTO features
            (title, description, status, priority, created_at)
            VALUES (?, ?, 'Backlog', ?, ?)
            """,
            (title, description, priority, now())
        )

        db.commit()
        log("Feature created", title)

        return after_mutation("Feature added to the backlog.")

    @app.post("/features/<int:feature_id>/update")
    @login_required
    def update_feature(feature_id):
        data = request.form if request.form else (
            request.get_json(silent=True) or {}
        )

        status = str(data.get("status", "")).strip()

        if status not in (
            "Backlog", "In Progress", "Completed"
        ):
            return api_or_flash("Invalid feature status.", 400)

        db = get_db()

        row = db.execute(
            "SELECT title FROM features WHERE id=?",
            (feature_id,)
        ).fetchone()

        if not row:
            return api_or_flash("Feature not found.", 404)

        db.execute(
            "UPDATE features SET status=? WHERE id=?",
            (status, feature_id)
        )

        db.commit()
        log(
            "Feature status changed",
            f"{row['title']}: {status}"
        )

        return after_mutation("Feature status updated.")

    @app.post("/features/<int:feature_id>/delete")
    @login_required
    def delete_feature(feature_id):
        db = get_db()

        row = db.execute(
            "SELECT title FROM features WHERE id=?",
            (feature_id,)
        ).fetchone()

        if not row:
            return api_or_flash("Feature not found.", 404)

        db.execute(
            "DELETE FROM features WHERE id=?",
            (feature_id,)
        )

        db.commit()
        log("Feature deleted", row["title"])

        return after_mutation("Feature deleted.")

    # --------------------------------------------------
    # SYSTEM STATUS
    # --------------------------------------------------

    @app.post("/system-status")
    @login_required
    def update_system_status():
        data = request.form if request.form else (
            request.get_json(silent=True) or {}
        )

        status = str(data.get("status", "")).strip()
        message = str(data.get("message", "")).strip()

        if status not in (
            "Operational", "Maintenance",
            "Degraded", "Outage"
        ) or not message:
            return api_or_flash(
                "Choose a valid status and provide a message.",
                400
            )

        db = get_db()

        db.execute(
            """
            UPDATE system_state
            SET status=?, message=?, updated_at=?
            WHERE id=1
            """,
            (status, message, now())
        )

        db.commit()
        log("System status changed", f"{status}: {message}")

        return after_mutation("System status updated.")

    # --------------------------------------------------
    # RESPONSE HELPERS
    # --------------------------------------------------

    def api_or_flash(message, code=400):
        if request.is_json:
            return jsonify({"error": message}), code

        flash(message, "error")
        return redirect(url_for("index"))

    def after_mutation(message):
        if request.is_json:
            return jsonify({"message": message}), 200

        flash(message, "success")
        return redirect(url_for("index"))

    # --------------------------------------------------
    # JSON API
    # --------------------------------------------------

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "application": (
                "Aegis Social Coding Collaboration App"
            )
        })

    @app.get("/api/developers")
    @login_required
    def api_developers():
        rows = get_db().execute(
            "SELECT * FROM developers ORDER BY id"
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    @app.get("/api/features")
    @login_required
    def api_features():
        rows = get_db().execute(
            "SELECT * FROM features ORDER BY id"
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    @app.get("/api/system-status")
    @login_required
    def api_status():
        row = get_db().execute(
            "SELECT * FROM system_state WHERE id=1"
        ).fetchone()

        return jsonify(dict(row))

    @app.get("/api/activity")
    @login_required
    def api_activity():
        rows = get_db().execute(
            """
            SELECT * FROM activity_logs
            ORDER BY id DESC LIMIT 50
            """
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    @app.get("/api/github/commits")
    @login_required
    def api_github_commits():
        rows = get_db().execute(
            """
            SELECT * FROM github_commits
            ORDER BY committed_at DESC LIMIT 50
            """
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    @app.get("/api/jenkins/builds")
    @login_required
    def api_jenkins_builds():
        rows = get_db().execute(
            """
            SELECT * FROM jenkins_builds
            ORDER BY id DESC LIMIT 50
            """
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    @app.get("/api/webex/notifications")
    @login_required
    def api_webex_notifications():
        rows = get_db().execute(
            """
            SELECT * FROM webex_notifications
            ORDER BY id DESC LIMIT 50
            """
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    return app


app = create_app()


if __name__ == "__main__":
    use_https = os.environ.get("USE_HTTPS", "0") == "1"

    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
        ssl_context="adhoc" if use_https else None
    )
