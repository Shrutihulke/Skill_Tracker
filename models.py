import mysql.connector
from flask_login import UserMixin
from datetime import datetime

class User(UserMixin):

    def __init__(
        self,
        id,
        username,
        password_hash,
        security_question,
        security_answer
    ):
        self.id = id
        self.username = username
        self.password_hash = password_hash
        self.security_question = security_question
        self.security_answer = security_answer
# =========================
# DATABASE CONNECTION
# =========================

def get_db_connection():

    return mysql.connector.connect(
        host="desktop-ov1nvdo",
        user="towards_user",
        password="1234",
        database="task_manager"
    )


# =========================
# CREATE TABLES
# =========================

def create_tables():

    db = get_db_connection()
    cursor = db.cursor()

    # -------------------------
    # USER TABLE
    # -------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user (
            id INT PRIMARY KEY AUTO_INCREMENT,
            username VARCHAR(150) UNIQUE NOT NULL,
            password_hash VARCHAR(150) NOT NULL,
            security_question VARCHAR(250) NOT NULL,
            security_answer VARCHAR(150) NOT NULL
        )
    """)

    # -------------------------
    # TASK TABLE
    # -------------------------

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

    # -------------------------
    # DAILY LOG TABLE
    # -------------------------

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

    print("Tables created successfully!")


# =========================
# USER FUNCTIONS
# =========================

def create_user(
    username,
    password_hash,
    security_question,
    security_answer
):

    db = get_db_connection()
    cursor = db.cursor()

    query = """
        INSERT INTO user
        (username, password_hash, security_question, security_answer)
        VALUES (%s, %s, %s, %s)
    """

    values = (
        username,
        password_hash,
        security_question,
        security_answer
    )

    cursor.execute(query, values)

    db.commit()

    user_id = cursor.lastrowid

    cursor.close()
    db.close()

    return user_id


def get_user_by_username(username):

    db = get_db_connection()

    cursor = db.cursor(dictionary=True)

    query = """
        SELECT *
        FROM user
        WHERE username = %s
    """

    cursor.execute(query, (username,))

    user = cursor.fetchone()

    cursor.close()
    db.close()

    return user


def get_user_by_id(user_id):

    db = get_db_connection()

    cursor = db.cursor(dictionary=True)

    query = """
        SELECT *
        FROM user
        WHERE id = %s
    """

    cursor.execute(query, (user_id,))

    user = cursor.fetchone()

    cursor.close()
    db.close()

    return user


# =========================
# TASK FUNCTIONS
# =========================

def create_task(
    user_id,
    title,
    is_priority=False,
    start_date=None,
    end_date=None
):

    db = get_db_connection()
    cursor = db.cursor()

    if start_date is None:

        start_date = datetime.now().date()

    query = """
        INSERT INTO task
        (
            user_id,
            title,
            is_priority,
            start_date,
            end_date
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    values = (
        user_id,
        title,
        is_priority,
        start_date,
        end_date
    )

    cursor.execute(query, values)

    db.commit()

    task_id = cursor.lastrowid

    cursor.close()
    db.close()

    return task_id


def get_tasks_by_user(user_id):

    db = get_db_connection()

    cursor = db.cursor(dictionary=True)

    query = """
        SELECT *
        FROM task
        WHERE user_id = %s
        ORDER BY id DESC
    """

    cursor.execute(query, (user_id,))

    tasks = cursor.fetchall()

    cursor.close()
    db.close()

    return tasks


def get_task_by_id(task_id):

    db = get_db_connection()

    cursor = db.cursor(dictionary=True)

    query = """
        SELECT *
        FROM task
        WHERE id = %s
    """

    cursor.execute(query, (task_id,))

    task = cursor.fetchone()

    cursor.close()
    db.close()

    return task


def update_task(
    task_id,
    title=None,
    is_priority=None,
    start_date=None,
    end_date=None,
    is_active=None
):

    db = get_db_connection()
    cursor = db.cursor()

    query = """
        UPDATE task
        SET
            title = %s,
            is_priority = %s,
            start_date = %s,
            end_date = %s,
            is_active = %s
        WHERE id = %s
    """

    values = (
        title,
        is_priority,
        start_date,
        end_date,
        is_active,
        task_id
    )

    cursor.execute(query, values)

    db.commit()

    cursor.close()
    db.close()


def delete_task(task_id):

    db = get_db_connection()
    cursor = db.cursor()

    query = """
        DELETE FROM task
        WHERE id = %s
    """

    cursor.execute(query, (task_id,))

    db.commit()

    cursor.close()
    db.close()


# =========================
# DAILY LOG FUNCTIONS
# =========================

def create_daily_log(
    task_id,
    date=None,
    is_completed=False
):

    db = get_db_connection()
    cursor = db.cursor()

    if date is None:

        date = datetime.now().date()

    query = """
        INSERT INTO daily_log
        (
            task_id,
            date,
            is_completed
        )
        VALUES (%s, %s, %s)
    """

    values = (
        task_id,
        date,
        is_completed
    )

    cursor.execute(query, values)

    db.commit()

    log_id = cursor.lastrowid

    cursor.close()
    db.close()

    return log_id


def get_daily_logs(task_id):

    db = get_db_connection()

    cursor = db.cursor(dictionary=True)

    query = """
        SELECT *
        FROM daily_log
        WHERE task_id = %s
        ORDER BY date DESC
    """

    cursor.execute(query, (task_id,))

    logs = cursor.fetchall()

    cursor.close()
    db.close()

    return logs


def update_daily_log(
    log_id,
    is_completed
):

    db = get_db_connection()
    cursor = db.cursor()

    query = """
        UPDATE daily_log
        SET is_completed = %s
        WHERE id = %s
    """

    cursor.execute(
        query,
        (is_completed, log_id)
    )

    db.commit()

    cursor.close()
    db.close()


def delete_daily_log(log_id):

    db = get_db_connection()
    cursor = db.cursor()

    query = """
        DELETE FROM daily_log
        WHERE id = %s
    """

    cursor.execute(
        query,
        (log_id,)
    )

    db.commit()

    cursor.close()
    db.close()
