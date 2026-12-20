from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_bcrypt import Bcrypt
from datetime import date, timedelta
import mysql.connector

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user

from werkzeug.security import check_password_hash

from models import (
    User,
    create_tables,
    create_user,
    get_user_by_username,
    get_user_by_id,
    create_task,
    get_tasks_by_user,
    get_task_by_id,
    update_task,
    delete_task,
    create_daily_log,
    get_daily_logs,
    update_daily_log,
    delete_daily_log
)
# =========================================================
# FLASK CONFIGURATION
# =========================================================

app = Flask(__name__)

app.secret_key = "your-secret-key"

login_manager = LoginManager()
login_manager.init_app(app)

login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):

    user = get_user_by_id(user_id)

    if user:
        return User(
            id=user["id"],
            username=user["username"],
            password_hash=user["password_hash"],
            security_question=user["security_question"],
            security_answer=user["security_answer"]
        )

    return None


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db_connection():

    return mysql.connector.connect(
        host="desktop-ov1nvdo",
        user="towards_user",
        password="1234",
        database="task_manager"
    )


# =========================================================
# CREATE TABLES
# =========================================================

def create_tables():

    db = get_db_connection()
    cursor = db.cursor()

    # USER TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user (
            id INT PRIMARY KEY AUTO_INCREMENT,
            username VARCHAR(150) UNIQUE NOT NULL,
            password_hash VARCHAR(150) NOT NULL,
            security_question VARCHAR(250) NOT NULL,
            security_answer VARCHAR(150) NOT NULL
        )
    """)

    # TASK TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task (
            id INT PRIMARY KEY AUTO_INCREMENT,
            user_id INT NOT NULL,
            title VARCHAR(200) NOT NULL,
            is_priority BOOLEAN DEFAULT FALSE,
            start_date DATE NOT NULL,
            end_date DATE NULL,
            is_active BOOLEAN DEFAULT TRUE,

            FOREIGN KEY (user_id)
            REFERENCES user(id)
            ON DELETE CASCADE
        )
    """)

    # DAILY LOG TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_log (
            id INT PRIMARY KEY AUTO_INCREMENT,
            task_id INT NOT NULL,
            date DATE NOT NULL,
            is_completed BOOLEAN DEFAULT FALSE,

            FOREIGN KEY (task_id)
            REFERENCES task(id)
            ON DELETE CASCADE
        )
    """)

    db.commit()

    cursor.close()
    db.close()


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def get_current_user():

    if "user_id" not in session:
        return None

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM user WHERE id = %s",
        (session["user_id"],)
    )

    user = cursor.fetchone()

    cursor.close()
    db.close()

    return user


def get_user_tasks(user_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM task
        WHERE user_id = %s
        AND is_active = TRUE
        ORDER BY is_priority DESC, id DESC
    """, (user_id,))

    tasks = cursor.fetchall()

    cursor.close()
    db.close()

    return tasks


def is_task_completed_today(task_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM daily_log
        WHERE task_id = %s
        AND date = %s
        LIMIT 1
    """, (task_id, date.today()))

    log = cursor.fetchone()

    cursor.close()
    db.close()

    if log:
        return bool(log["is_completed"])

    return False


def calculate_streak(task_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT date
        FROM daily_log
        WHERE task_id = %s
        AND is_completed = TRUE
        ORDER BY date DESC
    """, (task_id,))

    logs = cursor.fetchall()

    cursor.close()
    db.close()

    if not logs:
        return 0

    streak = 0
    current_day = date.today()

    log_dates = set()

    for log in logs:
        log_dates.add(log["date"])

    while current_day in log_dates:

        streak += 1
        current_day -= timedelta(days=1)

    return streak


def get_task_consistency(task_id, days):

    start_date = date.today() - timedelta(days=days - 1)

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT COUNT(*) AS completed
        FROM daily_log
        WHERE task_id = %s
        AND date BETWEEN %s AND %s
        AND is_completed = TRUE
    """, (
        task_id,
        start_date,
        date.today()
    ))

    result = cursor.fetchone()

    cursor.close()
    db.close()

    completed = result["completed"]

    if days <= 0:
        return 0

    return round((completed / days) * 100)


def get_all_time_consistency(task_id):

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            COUNT(*) AS total_days,
            SUM(is_completed) AS completed_days
        FROM daily_log
        WHERE task_id = %s
    """, (task_id,))

    result = cursor.fetchone()

    cursor.close()
    db.close()

    total_days = result["total_days"] or 0
    completed_days = result["completed_days"] or 0

    if total_days == 0:
        return 0

    return round((completed_days / total_days) * 100)


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# =========================================================
# REGISTER
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        security_question = request.form.get("security_question", "")
        security_answer = request.form.get("security_answer", "")

        if not username or not password:
            flash("Username and password are required.", "danger")
            return redirect(url_for("register"))

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT id FROM user WHERE username = %s",
            (username,)
        )

        existing_user = cursor.fetchone()

        cursor.close()
        db.close()

        if existing_user:

            flash("Username already exists.", "danger")
            return redirect(url_for("register"))

        password_hash = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO user
            (
                username,
                password_hash,
                security_question,
                security_answer
            )
            VALUES (%s, %s, %s, %s)
        """, (
            username,
            password_hash,
            security_question,
            security_answer
        ))

        db.commit()

        cursor.close()
        db.close()

        flash("Registration successful. Please login.", "success")

        return redirect(url_for("login"))

    return render_template("register.html")


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        user_data = get_user_by_username(username)

        if user_data:

            if bcrypt.check_password_hash(
                user_data["password_hash"],
                password
            ):

                user = User(
                    id=user_data["id"],
                    username=user_data["username"],
                    password_hash=user_data["password_hash"],
                    security_question=user_data["security_question"],
                    security_answer=user_data["security_answer"]
                )

                login_user(user)

                return redirect(url_for("dashboard"))

        flash("Invalid username or password", "danger")

    return render_template("login.html")

# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(url_for("login"))


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    tasks = get_user_tasks(user_id)

    completed = 0
    remaining = 0

    total_consistency = 0

    for task in tasks:

        task["completed_today"] = is_task_completed_today(
            task["id"]
        )

        task["streak"] = calculate_streak(
            task["id"]
        )

        task["consistency"] = get_all_time_consistency(
            task["id"]
        )

        if task["completed_today"]:
            completed += 1
        else:
            remaining += 1

        total_consistency += task["consistency"]

    if len(tasks) > 0:
        avg_consistency = round(
            total_consistency / len(tasks)
        )
    else:
        avg_consistency = 0

    quotes = [
        "Small steps every day lead to big results.",
        "Consistency is the key to success.",
        "Do something today that your future self will thank you for.",
        "Progress, not perfection.",
        "Your habits create your future."
    ]

    import random

    quote = random.choice(quotes)

    return render_template(
        "dashboard.html",
        tasks=tasks,
        completed=completed,
        remaining=remaining,
        avg_consistency=avg_consistency,
        quote=quote
    )


# =========================================================
# ADD TASK
# =========================================================

@app.route("/add_task", methods=["POST"])
def add_task():

    if "user_id" not in session:
        return redirect(url_for("login"))

    title = request.form.get("title", "").strip()

    end_date_string = request.form.get("end_date")

    is_priority = request.form.get("is_priority") == "on"

    if not title:

        flash("Task title is required.", "danger")

        return redirect(url_for("dashboard"))

    end_date = None

    if end_date_string:

        try:

            end_date = date.fromisoformat(
                end_date_string
            )

        except ValueError:

            flash("Invalid end date.", "danger")

            return redirect(url_for("dashboard"))

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO task
        (
            user_id,
            title,
            is_priority,
            start_date,
            end_date,
            is_active
        )
        VALUES (%s, %s, %s, %s, %s, TRUE)
    """, (
        session["user_id"],
        title,
        is_priority,
        date.today(),
        end_date
    ))

    db.commit()

    cursor.close()
    db.close()

    flash("Task added successfully.", "success")

    return redirect(url_for("dashboard"))


# =========================================================
# DELETE TASK
# =========================================================


@app.route("/delete_task/<int:task_id>", methods=["POST"])
def delete_task(task_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM task
        WHERE id = %s
        AND user_id = %s
    """, (
        task_id,
        session["user_id"]
    ))

    db.commit()

    cursor.close()
    db.close()

    flash("Task deleted.", "success")

    return redirect(url_for("dashboard"))


# =========================================================
# TOGGLE TASK
# =========================================================

@app.route("/toggle_task/<int:task_id>", methods=["POST"])
def toggle_task(task_id):

    if "user_id" not in session:

        return jsonify({
            "status": "error",
            "message": "Please login."
        }), 401

    today = date.today()

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    # Make sure task belongs to current user
    cursor.execute("""
        SELECT *
        FROM task
        WHERE id = %s
        AND user_id = %s
    """, (
        task_id,
        session["user_id"]
    ))

    task = cursor.fetchone()

    if not task:

        cursor.close()
        db.close()

        return jsonify({
            "status": "error",
            "message": "Task not found."
        }), 404

    # Check today's log
    cursor.execute("""
        SELECT *
        FROM daily_log
        WHERE task_id = %s
        AND date = %s
        LIMIT 1
    """, (
        task_id,
        today
    ))

    log = cursor.fetchone()

    if log:

        new_status = not bool(log["is_completed"])

        cursor.execute("""
            UPDATE daily_log
            SET is_completed = %s
            WHERE id = %s
        """, (
            new_status,
            log["id"]
        ))

    else:

        cursor.execute("""
            INSERT INTO daily_log
            (
                task_id,
                date,
                is_completed
            )
            VALUES (%s, %s, TRUE)
        """, (
            task_id,
            today
        ))

        new_status = True

    db.commit()

    cursor.close()
    db.close()

    return jsonify({
        "status": "success",
        "completed": new_status
    })


# =========================================================
# RESET ACCOUNT
# =========================================================

@app.route("/reset_account", methods=["POST"])
def reset_account():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM task
        WHERE user_id = %s
    """, (user_id,))

    db.commit()

    cursor.close()
    db.close()

    flash("Your task history has been reset.", "success")

    return redirect(url_for("dashboard"))


# =========================================================
# REPORT / ANALYTICS
# =========================================================

@app.route("/report")
def report():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    tasks = get_user_tasks(user_id)

    task_stats = []

    strong_points = []
    weak_points = []

    total_week = 0
    total_month = 0
    total_all = 0

    for task in tasks:

        week = get_task_consistency(
            task["id"],
            7
        )

        month = get_task_consistency(
            task["id"],
            30
        )

        all_time = get_all_time_consistency(
            task["id"]
        )

        task_stats.append({
            "title": task["title"],
            "cons_week": week,
            "cons_month": month,
            "cons_all": all_time,
            "consistency": all_time
        })

        if all_time > 80:

            strong_points.append(task["title"])

        if all_time < 50:

            weak_points.append(task["title"])

        total_week += week
        total_month += month
        total_all += all_time

    number_of_tasks = len(tasks)

    if number_of_tasks > 0:

        overall_week = round(
            total_week / number_of_tasks
        )

        overall_month = round(
            total_month / number_of_tasks
        )

        overall_all = round(
            total_all / number_of_tasks
        )

    else:

        overall_week = 0
        overall_month = 0
        overall_all = 0

    # -----------------------------------------------------
    # 7 DAY TREND
    # -----------------------------------------------------

    labels_7 = []
    data_7 = []

    for i in range(6, -1, -1):

        current_date = date.today() - timedelta(days=i)

        labels_7.append(
            current_date.strftime("%d %b")
        )

        completed_count = get_completed_count_for_date(
            user_id,
            current_date
        )

        data_7.append(completed_count)

    # -----------------------------------------------------
    # 30 DAY TREND
    # -----------------------------------------------------

    labels_30 = []
    data_30 = []

    for i in range(29, -1, -1):

        current_date = date.today() - timedelta(days=i)

        labels_30.append(
            current_date.strftime("%d %b")
        )

        completed_count = get_completed_count_for_date(
            user_id,
            current_date
        )

        data_30.append(completed_count)

    # -----------------------------------------------------
    # ALL TIME TREND
    # -----------------------------------------------------

    labels_all = []
    data_all = []

    start_date = date.today() - timedelta(days=89)

    for i in range(90):

        current_date = start_date + timedelta(days=i)

        labels_all.append(
            current_date.strftime("%d %b")
        )

        completed_count = get_completed_count_for_date(
            user_id,
            current_date
        )

        data_all.append(completed_count)

    return render_template(
        "report.html",

        overall_week=overall_week,
        overall_month=overall_month,
        overall_all=overall_all,

        strong_points=strong_points,
        weak_points=weak_points,

        labels_7=labels_7,
        data_7=data_7,

        labels_30=labels_30,
        data_30=data_30,

        labels_all=labels_all,
        data_all=data_all,

        task_stats=task_stats,

        total_tasks=number_of_tasks
    )


# =========================================================
# COMPLETED TASK COUNT FOR A DATE
# =========================================================

def get_completed_count_for_date(user_id, selected_date):

    db = get_db_connection()
    cursor = db.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM daily_log dl
        INNER JOIN task t
            ON dl.task_id = t.id
        WHERE t.user_id = %s
        AND dl.date = %s
        AND dl.is_completed = TRUE
    """, (
        user_id,
        selected_date
    ))

    result = cursor.fetchone()

    cursor.close()
    db.close()

    return result[0]


# =========================================================
# FORGOT PASSWORD
# =========================================================

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM user
            WHERE username = %s
        """, (username,))

        user = cursor.fetchone()

        cursor.close()
        db.close()

        if not user:

            flash("Username not found.", "danger")

            return redirect(
                url_for("forgot_password")
            )

        session["reset_user_id"] = user["id"]

        return render_template(
            "reset_password.html",
            security_question=user["security_question"]
        )

    return render_template("forgot_password.html")


# =========================================================
# RESET PASSWORD
# =========================================================

@app.route("/reset_password", methods=["POST"])
def reset_password():

    user_id = session.get("reset_user_id")

    if not user_id:

        flash("Password reset session expired.", "danger")

        return redirect(
            url_for("forgot_password")
        )

    security_answer = request.form.get(
        "security_answer",
        ""
    ).strip()

    new_password = request.form.get(
        "password",
        ""
    )

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM user
        WHERE id = %s
    """, (user_id,))

    user = cursor.fetchone()

    if not user:

        cursor.close()
        db.close()

        flash("User not found.", "danger")

        return redirect(
            url_for("forgot_password")
        )

    if security_answer.lower() != user["security_answer"].lower():

        cursor.close()
        db.close()

        flash("Incorrect security answer.", "danger")

        return redirect(
            url_for("forgot_password")
        )

    password_hash = bcrypt.generate_password_hash(
        new_password
    ).decode("utf-8")

    cursor.execute("""
        UPDATE user
        SET password_hash = %s
        WHERE id = %s
    """, (
        password_hash,
        user_id
    ))

    db.commit()

    cursor.close()
    db.close()

    session.pop("reset_user_id", None)

    flash(
        "Password changed successfully.",
        "success"
    )

    return redirect(url_for("login"))


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    create_tables()

    app.run(
        debug=True
    )