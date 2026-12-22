from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "taskmate_secret_key_2026"

DATABASE = "taskmate.db"


# Database Connection
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn



# Create Database Table

def init_db():
    conn = get_db()

    # Create Tasks Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            due_date TEXT,
            priority TEXT DEFAULT 'Medium',
            completed INTEGER DEFAULT 0
        )
    """)

    # Create Users Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )
    """)

    # Smart Schedule and User ID Columns
    columns = [
        ("start_time", "TEXT"),
        ("duration", "INTEGER DEFAULT 60"),
        ("location", "TEXT"),
        ("user_id", "INTEGER")
    ]

    existing_columns = [
        row["name"] for row in
        conn.execute("PRAGMA table_info(tasks)").fetchall()
    ]

    for column, data_type in columns:
        if column not in existing_columns:
            conn.execute(
                f"ALTER TABLE tasks ADD COLUMN {column} {data_type}"
            )

    conn.commit()
    conn.close()

# Home Page
@app.route("/")
def home():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("index.html")


# User Registration API
@app.route("/api/register", methods=["POST"])
def register_user():

    data = request.get_json(silent=True) or {}

    username = data.get("username", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not username or not email or not password:
        return jsonify({
            "error": "All fields are required"
        }), 400

    if len(password) < 6:
        return jsonify({
            "error": "Password must contain at least 6 characters"
        }), 400

    hashed_password = generate_password_hash(password)

    conn = get_db()

    try:
        conn.execute("""
            INSERT INTO users (username, email, password)
            VALUES (?, ?, ?)
        """, (username, email, hashed_password))

        conn.commit()

        return jsonify({
            "message": "Registration successful"
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "error": "Username or email already exists"
        }), 409

    finally:
        conn.close()

# User Login API
@app.route("/api/login", methods=["POST"])
def login_user():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "error": "Email and password are required"
        }), 400

    conn = get_db()

    user = conn.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    ).fetchone()

    conn.close()

    if user and check_password_hash(user["password"], password):

        session["user_id"] = user["id"]
        session["username"] = user["username"]

        return jsonify({
            "message": "Login successful",
            "username": user["username"]
        })

    return jsonify({
        "error": "Invalid email or password"
    }), 401

# User Logout API
@app.route("/api/logout", methods=["POST"])
def logout_user():

    session.clear()

    return jsonify({
        "message": "Logout successful"
    })

# Login Page
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        return redirect(url_for("login"))

    return render_template("login.html")


# Register Page
@app.route("/register", methods=["GET"])
def register():
    return render_template("register.html")



# Get Logged-in User Tasks
@app.route("/api/tasks", methods=["GET"])
def get_tasks():

    if "user_id" not in session:
        return jsonify({"error": "Please login first"}), 401

    user_id = session["user_id"]

    conn = get_db()

    tasks = conn.execute(
        """
        SELECT * FROM tasks
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (user_id,)
    ).fetchall()

    conn.close()

    return jsonify([dict(task) for task in tasks])



# Add New Task
@app.route("/api/tasks", methods=["POST"])
def add_task():
    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()

    if not title:
        return jsonify({"error": "Task title is required"}), 400

    description = data.get("description", "")
    due_date = data.get("due_date", "")
    priority = data.get("priority", "Medium")
    start_time = data.get("start_time", "")
    duration = data.get("duration", 60)
    location = data.get("location", "")

    if priority not in ["High", "Medium", "Low"]:
        return jsonify({"error": "Invalid priority"}), 400

    try:
        duration = int(duration)
        if duration < 1:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid duration"}), 400

    conn = get_db()

    cursor = conn.execute("""
        INSERT INTO tasks
        (title, description, due_date, priority,
         start_time, duration, location)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        title, description, due_date, priority,
        start_time, duration, location
    ))

    task_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Task added successfully",
        "id": task_id
    }), 201


# Update Task Status or Start Time
@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
def update_task(task_id):
    data = request.get_json(silent=True) or {}

    conn = get_db()

    if "completed" in data:

        completed = data["completed"]

        if completed not in [True, False, 0, 1]:
            conn.close()
            return jsonify({"error": "Invalid status"}), 400

        cursor = conn.execute(
            "UPDATE tasks SET completed = ? WHERE id = ?",
            (int(completed), task_id)
        )

    elif "start_time" in data:

        start_time = data["start_time"]

        try:
            datetime.strptime(start_time, "%H:%M")
        except (ValueError, TypeError):
            conn.close()
            return jsonify({"error": "Invalid time format"}), 400

        cursor = conn.execute(
            "UPDATE tasks SET start_time = ? WHERE id = ?",
            (start_time, task_id)
        )

    else:
        conn.close()
        return jsonify({"error": "No valid update data provided"}), 400

    conn.commit()

    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "Task not found"}), 404

    conn.close()

    return jsonify({
        "message": "Task updated successfully"
    })


# Delete Task - Added
@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):

    conn = get_db()

    cursor = conn.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    conn.commit()
    conn.close()

    if cursor.rowcount == 0:
        return jsonify({"error": "Task not found"}), 404

    return jsonify({
        "message": "Task deleted successfully"
    })


# Analyze Schedule Conflicts
@app.route("/api/schedule/analyze", methods=["GET"])
def analyze_schedule():

    conn = get_db()

    tasks = conn.execute("""
        SELECT id, title, due_date, start_time, duration
        FROM tasks
        WHERE start_time IS NOT NULL
          AND start_time != ''
        ORDER BY due_date, start_time
    """).fetchall()

    conn.close()

    conflicts = []

    for i in range(len(tasks)):

        task1 = tasks[i]

        if not task1["due_date"]:
            continue

        start1 = datetime.strptime(
            task1["start_time"], "%H:%M"
        )

        end1 = start1 + timedelta(
            minutes=task1["duration"] or 60
        )

        for j in range(i + 1, len(tasks)):

            task2 = tasks[j]

            if task1["due_date"] != task2["due_date"]:
                continue

            start2 = datetime.strptime(
                task2["start_time"], "%H:%M"
            )

            end2 = start2 + timedelta(
                minutes=task2["duration"] or 60
            )

            if start1 < end2 and start2 < end1:

                conflicts.append({
                    "task1": task1["title"],
                    "task2": task2["title"],
                    "date": task1["due_date"],
                    "message": "These tasks have overlapping schedules!"
                })

    return jsonify({
        "total_conflicts": len(conflicts),
        "conflicts": conflicts
    })


# Smart Schedule Suggestions
@app.route("/api/schedule/suggestions", methods=["GET"])
def schedule_suggestions():

    conn = get_db()

    tasks = conn.execute("""
        SELECT id, title, due_date, start_time, duration
        FROM tasks
        WHERE start_time IS NOT NULL
          AND start_time != ''
          AND due_date IS NOT NULL
        ORDER BY due_date, start_time
    """).fetchall()

    conn.close()

    suggestions = []
    tasks_by_date = {}

    # Group tasks by date
    for task in tasks:
        tasks_by_date.setdefault(
            task["due_date"], []
        ).append(task)

    for date, day_tasks in tasks_by_date.items():

        conflicted_ids = set()

        # Find conflicting tasks
        for i, task in enumerate(day_tasks):

            start = datetime.strptime(
                task["start_time"], "%H:%M"
            )

            end = start + timedelta(
                minutes=task["duration"] or 60
            )

            for other in day_tasks[i + 1:]:

                other_start = datetime.strptime(
                    other["start_time"], "%H:%M"
                )

                other_end = other_start + timedelta(
                    minutes=other["duration"] or 60
                )

                if start < other_end and end > other_start:

                    conflicted_ids.add(task["id"])
                    conflicted_ids.add(other["id"])

        # Reserve non-conflicting tasks
        reserved_slots = []

        for task in day_tasks:

            if task["id"] not in conflicted_ids:

                start = datetime.strptime(
                    task["start_time"], "%H:%M"
                )

                end = start + timedelta(
                    minutes=task["duration"] or 60
                )

                reserved_slots.append((start, end))

        # Find free time slots
        for task in day_tasks:

            if task["id"] not in conflicted_ids:
                continue

            duration = task["duration"] or 60

            current_start = datetime.strptime(
                task["start_time"], "%H:%M"
            )

            candidate = current_start + timedelta(minutes=15)

            day_end = datetime.strptime("23:59", "%H:%M")

            is_free = False

            while candidate + timedelta(minutes=duration) <= day_end:

                candidate_end = candidate + timedelta(
                    minutes=duration
                )

                is_free = True

                for reserved_start, reserved_end in reserved_slots:

                    if candidate < reserved_end and candidate_end > reserved_start:
                        is_free = False
                        break

                if is_free:
                    break

                candidate += timedelta(minutes=15)

            if is_free:

                suggestions.append({
                    "task_id": task["id"],
                    "task_title": task["title"],
                    "current_time": task["start_time"],
                    "suggested_time": candidate.strftime("%H:%M"),
                    "message": "Free time found without overlapping other tasks"
                })

                reserved_slots.append((candidate, candidate_end))

            else:

                suggestions.append({
                    "task_id": task["id"],
                    "task_title": task["title"],
                    "current_time": task["start_time"],
                    "suggested_time": "No free slot",
                    "message": "No available time found for this day"
                })

    return jsonify({
        "suggestions": suggestions
    })


if __name__ == "__main__":
    init_db()
    app.run(debug=True)