from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from django_apscheduler.jobstores import DjangoJobStore
from django.utils import timezone
import logging
import pytz

logger    = logging.getLogger(__name__)
_scheduler = None
IST        = pytz.timezone('Asia/Kolkata')


def send_daily_diet_notifications():
    """Runs at exactly 8:00 AM IST every day — sends today's diet plan via email."""
    from django.contrib.auth.models import User
    from .models import DietPlan
    from .notifications import send_diet_email
    from .ai_engine import get_todays_plan

    now        = timezone.now().astimezone(IST)
    today      = now.date()
    day_number = today.isoweekday()   # 1=Monday … 7=Sunday
    day_names  = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']

    logger.info("[FitAI] 8 AM job fired at %s IST — sending %s plan", now.strftime('%H:%M:%S'), day_names[day_number-1])

    users = User.objects.filter(
        is_active=True,
        profile__isnull=False,
        profile__notify_email=True
    ).select_related('profile')

    for user in users:
        try:
            if not user.email:
                continue
            plan = DietPlan.objects.filter(user=user).order_by('-generated_at').first()
            if not plan:
                logger.warning("[FitAI] No plan for %s, skipping", user.username)
                continue
            day_text = get_todays_plan(plan.plan_content, day_number)
            send_diet_email(user, day_text, day_number)
        except Exception as e:
            logger.error("[FitAI] Failed for %s: %s", user.username, e)


def start_scheduler():
    global _scheduler

    if _scheduler and _scheduler.running:
        return _scheduler

    _scheduler = BackgroundScheduler(timezone=IST)

    try:
        _scheduler.add_jobstore(DjangoJobStore(), 'default')
    except Exception:
        pass

    _scheduler.add_job(
        send_daily_diet_notifications,
        trigger=CronTrigger(
            hour=8, minute=0, second=0,   # exactly 8:00:00 AM
            timezone=IST
        ),
        id='daily_diet_notification',
        name='FitAI Daily Diet Email at 8:00 AM IST',
        replace_existing=True,
        jobstore='default',
        coalesce=True,          # if missed, run once only
        max_instances=1,
        misfire_grace_time=60,  # only 60 seconds grace — fires at 8:00, not 8:59
    )

    _scheduler.start()
    logger.info("[FitAI] Scheduler started — email at exactly 8:00 AM IST daily")
    return _scheduler
