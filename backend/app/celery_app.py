from celery import Celery
from app.config import settings

celery_app = Celery(
    "drx_logistic",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.agents.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,
    beat_schedule={
        "reminder-agent-daily": {
            "task": "app.agents.tasks.run_reminder_agent",
            "schedule": 3600.0,  # Every hour
        },
        "tracking-agent-hourly": {
            "task": "app.agents.tasks.run_tracking_agent",
            "schedule": 7200.0,  # Every 2 hours
        },
    }
)
