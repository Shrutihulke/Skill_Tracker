```python
from app import app, bcrypt

from models import (
    create_user,
    get_user_by_username,
    create_task,
    get_tasks_by_user,
    delete_task,
    create_daily_log
)

from datetime import date, timedelta
import random


# =========================
# CONFIGURATION
# =========================

DAYS_OF_HISTORY = 90
# Change to 180 or 365 for more data


# =========================
# SEED DATABASE
# =========================

with app.app_context():

    # =========================
    # 1. CREATE DEMO USER
    # =========================

    username = "demo"
    password = "demo"

    user = get_user_by_username(username)

    if not user:

        hashed_pw = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

        user_id = create_user(
            username=username,
            password_hash=hashed_pw,
            security_question="test",
            security_answer="test"
        )

        user = get_user_by_username(username)

        print("Demo user created.")

    else:

        user_id = user["id"]

        print("Demo user already exists.")


    # =========================
    # 2. DELETE OLD TASKS
    # =========================

    old_tasks = get_tasks_by_user(user_id)

    for task in old_tasks:

        delete_task(task["id"])

    print("Old demo tasks deleted.")


    # =========================
    # 3. TASK DATA
    # =========================

    today = date.today()

    start_date = today - timedelta(
        days=DAYS_OF_HISTORY
    )


    tasks_data = [

        {
            "title": "Read 20 pages",
            "priority": True,
            "weight": 0.85
        },

        {
            "title": "Drink 2L Water",
            "priority": False,
            "weight": 0.90
        },

        {
            "title": "Meditate",
            "priority": False,
            "weight": 0.65
        },

        {
            "title": "No Social Media",
            "priority": False,
            "weight": 0.35
        }

    ]


    # =========================
    # 4. CREATE TASKS
    # =========================

    tasks = []

    for t in tasks_data:

        task_id = create_task(
            user_id=user_id,
            title=t["title"],
            is_priority=t["priority"],
            start_date=start_date,
            end_date=None
        )

        tasks.append(
            (
                task_id,
                t["weight"]
            )
        )


    print("Demo tasks created.")


    # =========================
    # 5. CREATE DAILY HISTORY
    # =========================

    for i in range(DAYS_OF_HISTORY + 1):

        current_date = (
            start_date +
            timedelta(days=i)
        )

        for task_id, weight in tasks:

            # Randomly complete task
            # according to its consistency rate

            if random.random() < weight:

                create_daily_log(
                    task_id=task_id,
                    date=current_date,
                    is_completed=True
                )


    # =========================
    # FINISHED
    # =========================

    print(
        f"Demo account successfully seeded "
        f"with {DAYS_OF_HISTORY} days of history!"
    )

    print(
        "Login with Username: 'demo', "
        "Password: 'demo'"
    )
