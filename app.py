
from flask import Flask, jsonify, request, render_template
import sqlite3
from datetime import datetime

app = Flask(__name__)

DATABASE = "social_coding.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def record_activity(conn, developer, action):
    conn.execute(
        "INSERT INTO activity (developer, action, time) VALUES (?, ?, ?)",
        (
            developer,
            action,
            datetime.now().strftime("%b %d, %Y %I:%M %p")
        )
    )


def initialize_database():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS team (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS features (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            developer TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            developer TEXT NOT NULL,
            action TEXT NOT NULL,
            time TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            setting TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)

    if conn.execute("SELECT COUNT(*) FROM team").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO team (name, role) VALUES (?, ?)",
            [
                ("Developer 1", "Python Developer"),
                ("Developer 2", "API Developer"),
                ("Developer 3", "Frontend Developer"),
                ("Developer 4", "Tester")
            ]
        )

    if conn.execute("SELECT COUNT(*) FROM features").fetchone()[0] == 0:
        conn.executemany(
            """INSERT INTO features
               (name, description, developer, status)
               VALUES (?, ?, ?, ?)""",
            [
                (
                    "Health Check",
                    "Checks application availability",
                    "Developer 1",
                    "Completed"
                ),
                (
                    "Team Information",
                    "Displays team members and their roles",
                    "Developer 2",
                    "Completed"
                )
            ]
        )

    conn.execute(
        "INSERT OR IGNORE INTO settings (setting, value) VALUES (?, ?)",
        ("system_status", "online")
    )

    conn.commit()
    conn.close()


initialize_database()


@app.route("/")
def home():
    return render_template("index.html")


# SYSTEM STATUS

@app.route("/api/health", methods=["GET"])
def health():
    conn = get_db()
    status = conn.execute(
        "SELECT value FROM settings WHERE setting = 'system_status'"
    ).fetchone()["value"]
    conn.close()

    return jsonify({
        "status": "healthy" if status == "online" else status,
        "system_status": status
    })


@app.route("/api/status", methods=["GET", "PUT"])
def system_status():
    conn = get_db()

    if request.method == "GET":
        status = conn.execute(
            "SELECT value FROM settings WHERE setting = 'system_status'"
        ).fetchone()["value"]

        conn.close()
        return jsonify({"status": status})

    data = request.get_json(silent=True) or {}
    status = data.get("status", "").lower()

    if status not in ["online", "maintenance", "offline"]:
        conn.close()
        return jsonify({"error": "Invalid system status"}), 400

    conn.execute(
        "UPDATE settings SET value = ? WHERE setting = 'system_status'",
        (status,)
    )

    record_activity(conn, "Administrator", f"changed system status to {status}")
    conn.commit()
    conn.close()

    return jsonify({
        "message": "System status updated",
        "status": status
    })


# TEAM MANAGEMENT

@app.route("/api/team", methods=["GET", "POST"])
def get_team():
    conn = get_db()

    if request.method == "GET":
        members = conn.execute(
            "SELECT * FROM team ORDER BY id"
        ).fetchall()

        conn.close()

        return jsonify({
            "team": [dict(member) for member in members],
            "total": len(members)
        })

    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    role = data.get("role", "").strip()

    if not name or not role:
        conn.close()
        return jsonify({"error": "Name and role are required"}), 400

    cursor = conn.execute(
        "INSERT INTO team (name, role) VALUES (?, ?)",
        (name, role)
    )

    record_activity(conn, name, "joined the development team")
    member_id = cursor.lastrowid

    conn.commit()

    member = conn.execute(
        "SELECT * FROM team WHERE id = ?", (member_id,)
    ).fetchone()

    conn.close()

    return jsonify({
        "message": "Developer added",
        "member": dict(member)
    }), 201


@app.route("/api/team/<int:member_id>", methods=["PUT", "DELETE"])
def manage_team_member(member_id):
    conn = get_db()

    member = conn.execute(
        "SELECT * FROM team WHERE id = ?", (member_id,)
    ).fetchone()

    if member is None:
        conn.close()
        return jsonify({"error": "Developer not found"}), 404

    if request.method == "DELETE":
        name = member["name"]

        conn.execute("DELETE FROM team WHERE id = ?", (member_id,))
        record_activity(conn, "Administrator", f"removed {name} from the team")

        conn.commit()
        conn.close()

        return jsonify({"message": "Developer removed"})

    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    role = data.get("role", "").strip()

    if not name or not role:
        conn.close()
        return jsonify({"error": "Name and role are required"}), 400

    conn.execute(
        "UPDATE team SET name = ?, role = ? WHERE id = ?",
        (name, role, member_id)
    )

    record_activity(conn, name, "updated their team information")

    conn.commit()
    conn.close()

    return jsonify({"message": "Developer updated"})


# FEATURE MANAGEMENT

@app.route("/api/features", methods=["GET", "POST"])
def features():
    conn = get_db()

    if request.method == "GET":
        features_list = conn.execute(
            "SELECT * FROM features ORDER BY id"
        ).fetchall()

        conn.close()

        return jsonify({
            "features": [dict(feature) for feature in features_list],
            "total": len(features_list)
        })

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    description = data.get("description", "").strip()
    developer = data.get("developer", "Team Member").strip()
    status = data.get("status", "In Progress").strip()

    if not name or not description:
        conn.close()
        return jsonify({
            "error": "Feature name and description are required"
        }), 400

    if status not in ["Not Started", "In Progress", "Completed"]:
        conn.close()
        return jsonify({"error": "Invalid feature status"}), 400

    cursor = conn.execute(
        """INSERT INTO features
           (name, description, developer, status)
           VALUES (?, ?, ?, ?)""",
        (name, description, developer or "Team Member", status)
    )

    record_activity(conn, developer or "Team Member", f"added the feature '{name}'")

    feature_id = cursor.lastrowid
    conn.commit()

    feature = conn.execute(
        "SELECT * FROM features WHERE id = ?", (feature_id,)
    ).fetchone()

    conn.close()

    return jsonify({
        "message": "Feature added successfully",
        "feature": dict(feature)
    }), 201


@app.route("/api/features/<int:feature_id>", methods=["PUT", "DELETE"])
def manage_feature(feature_id):
    conn = get_db()

    feature = conn.execute(
        "SELECT * FROM features WHERE id = ?", (feature_id,)
    ).fetchone()

    if feature is None:
        conn.close()
        return jsonify({"error": "Feature not found"}), 404

    if request.method == "DELETE":
        name = feature["name"]

        conn.execute("DELETE FROM features WHERE id = ?", (feature_id,))
        record_activity(conn, "Administrator", f"deleted the feature '{name}'")

        conn.commit()
        conn.close()

        return jsonify({"message": "Feature deleted"})

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    description = data.get("description", "").strip()
    developer = data.get("developer", "").strip()
    status = data.get("status", "").strip()

    if not name or not description or not developer:
        conn.close()
        return jsonify({"error": "All feature fields are required"}), 400

    if status not in ["Not Started", "In Progress", "Completed"]:
        conn.close()
        return jsonify({"error": "Invalid feature status"}), 400

    conn.execute(
        """UPDATE features
           SET name = ?, description = ?, developer = ?, status = ?
           WHERE id = ?""",
        (name, description, developer, status, feature_id)
    )

    record_activity(conn, developer, f"updated the feature '{name}'")

    conn.commit()
    conn.close()

    return jsonify({"message": "Feature updated successfully"})


# ACTIVITY

@app.route("/api/activity", methods=["GET"])
def get_activity():
    conn = get_db()

    activities = conn.execute(
        "SELECT * FROM activity ORDER BY id DESC LIMIT 30"
    ).fetchall()

    conn.close()

    return jsonify({
        "activity": [dict(item) for item in activities],
        "total": len(activities)
    })


@app.route("/api/hello", methods=["GET"])
def hello():
    name = request.args.get("name", "Developer")

    return jsonify({
        "message": f"Hello, {name}!",
        "status": "success"
    })


if __name__ == "__main__":
    app.run(debug=True)
