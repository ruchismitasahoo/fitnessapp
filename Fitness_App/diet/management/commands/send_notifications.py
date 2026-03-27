from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from diet.models import DietPlan
from diet.notifications import send_diet_email
from diet.ai_engine import get_todays_plan

DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


class Command(BaseCommand):
    help = 'Send today diet plan via email to all users right now'

    def handle(self, *args, **kwargs):
        today = timezone.localdate()
        day_number = today.isoweekday()
        day_name = DAY_NAMES[day_number - 1]

        self.stdout.write('Today is ' + day_name + ' Day ' + str(day_number))

        users = User.objects.filter(
            is_active=True,
            profile__isnull=False
        ).select_related('profile')

        if not users.exists():
            self.stdout.write(self.style.WARNING('No users found.'))
            return

        sent = 0
        for user in users:
            profile = user.profile
            self.stdout.write('User: ' + user.username + ' Email: ' + str(user.email))

            if not user.email:
                self.stdout.write('No email skipping')
                continue

            if not profile.notify_email:
                self.stdout.write('Notifications OFF skipping')
                continue

            plan = DietPlan.objects.filter(user=user).order_by('-generated_at').first()
            if not plan:
                self.stdout.write(self.style.WARNING('No diet plan found'))
                continue

            day_text = get_todays_plan(plan.plan_content, day_number)
            ok = send_diet_email(user, day_text, day_number)

            if ok:
                self.stdout.write(self.style.SUCCESS('Email sent to ' + user.email))
                sent += 1
            else:
                self.stdout.write(self.style.ERROR('Email FAILED for ' + user.email))

        self.stdout.write(self.style.SUCCESS('Done. Sent ' + str(sent) + ' emails.'))
