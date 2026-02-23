"""
BotFB — Celery Application.

Redis broker, beat schedule for scheduler task, task config.
"""

from datetime import timedelta

from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "botfb",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.publish_task",
        "app.tasks.scheduler_task",
        "app.tasks.fetch_insights_task",
        "app.tasks.autopilot_task",
    ],
)

# ---- Celery Configuration ----
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    # Timezone
    timezone="Asia/Jakarta",
    enable_utc=True,

    # Task defaults
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,

    # Result backend
    result_expires=86400,  # 24 hours

    # Queues
    task_default_queue="default",
    task_routes={
        "app.tasks.publish_task.publish_to_facebook": {"queue": "publish"},
    },

    # Beat Schedule — scheduler task runs every 60 seconds
    beat_schedule={
        "check-pending-schedules": {
            "task": "app.tasks.scheduler_task.check_and_enqueue_schedules",
            "schedule": timedelta(seconds=60),
            "options": {"queue": "default"},
        },
        "fetch-post-insights": {
            "task": "fetch_insights",
            "schedule": timedelta(hours=6),
            "options": {"queue": "default"},
        },
        "run-autopilot": {
            "task": "run_autopilot",
            "schedule": timedelta(hours=6),
            "options": {"queue": "default"},
        },
    },
)
