from django.core.mail import EmailMultiAlternatives
from django.conf import settings
import logging
import re

logger   = logging.getLogger(__name__)
DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

MEAL_ICONS = {
    'breakfast':        '🌅',
    'mid-morning fruit':'🍎',
    'lunch':            '🍱',
    'evening snack':    '☕',
    'dinner':           '🌙',
    'daily total':      '📊',
}


def _parse_day_to_html(raw_text):
    """Convert raw plan text into clean HTML rows — name | cal | protein only."""
    html  = ''
    lines = raw_text.split('\n')
    current_section = ''

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Section header e.g. ### Breakfast
        if line.startswith('###'):
            section = line.replace('#', '').strip().lower()
            icon    = MEAL_ICONS.get(section, '🍽️')
            if current_section:
                html += '</table></div>'
            current_section = section
            html += (
                f'<div style="margin-bottom:14px;">'
                f'<div style="background:#1a2e1f;padding:8px 14px;border-radius:8px 8px 0 0;'
                f'font-size:13px;font-weight:700;color:#86efac;">{icon} {section.title()}</div>'
                f'<table style="width:100%;border-collapse:collapse;background:#0f1f14;'
                f'border-radius:0 0 8px 8px;overflow:hidden;">'
            )
            continue

        # Daily total line
        if 'total:' in line.lower() or 'daily total' in line.lower():
            cal_m = re.search(r'(\d+)\s*kcal', line, re.IGNORECASE)
            pro_m = re.search(r'(\d+)\s*g\s*protein', line, re.IGNORECASE)
            cal   = cal_m.group(1) if cal_m else '-'
            pro   = pro_m.group(1) if pro_m else '-'
            if current_section:
                html += '</table></div>'
                current_section = ''
            html += (
                f'<div style="background:rgba(34,197,94,0.12);border:1px solid rgba(34,197,94,0.25);'
                f'border-radius:8px;padding:10px 14px;margin-top:4px;display:flex;justify-content:space-between;">'
                f'<span style="color:#86efac;font-weight:700;font-size:13px;">📊 Daily Total</span>'
                f'<span style="color:#fcd34d;font-size:13px;font-weight:700;">'
                f'🔥 {cal} kcal &nbsp;|&nbsp; 💪 {pro}g protein</span>'
                f'</div>'
            )
            continue

        # Meal item line: **Meal Name** | Calories: XXX kcal | Protein: XXg
        if '**' in line or ('kcal' in line.lower() and 'protein' in line.lower()):
            name_m = re.search(r'\*\*(.+?)\*\*', line)
            cal_m  = re.search(r'(\d+)\s*kcal', line, re.IGNORECASE)
            pro_m  = re.search(r'(\d+)\s*g', line, re.IGNORECASE)
            name   = name_m.group(1).strip() if name_m else line.split('|')[0].strip('* ').strip()
            cal    = cal_m.group(1) if cal_m else '-'
            pro    = pro_m.group(1) if pro_m else '-'
            if name and current_section:
                html += (
                    f'<tr style="border-bottom:1px solid rgba(255,255,255,0.04);">'
                    f'<td style="padding:8px 14px;color:rgba(255,255,255,0.85);font-size:13px;">{name}</td>'
                    f'<td style="padding:8px 10px;color:#fdba74;font-size:12px;white-space:nowrap;text-align:right;">'
                    f'🔥 {cal} kcal</td>'
                    f'<td style="padding:8px 10px;color:#d8b4fe;font-size:12px;white-space:nowrap;text-align:right;">'
                    f'💪 {pro}g</td>'
                    f'</tr>'
                )

    if current_section:
        html += '</table></div>'

    return html


def send_diet_email(user, day_plan_text, day_number):
    day_name = DAY_NAMES[day_number - 1]
    name     = user.first_name or user.username
    subject  = f"FitAI | Your {day_name} Diet Plan"

    plain = (
        f"Hello {name},\n\n"
        f"Your {day_name} diet plan:\n\n"
        f"{day_plan_text}\n\n"
        f"Stay consistent! — FitAI"
    )

    meals_html = _parse_day_to_html(day_plan_text)

    html = f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#f0f0f0;font-family:'Segoe UI',Arial,sans-serif;">
<div style="max-width:540px;margin:24px auto;background:#0a1a12;border-radius:16px;overflow:hidden;">

  <div style="background:linear-gradient(135deg,#16a34a,#15803d);padding:24px;text-align:center;">
    <div style="font-size:36px;">🥗</div>
    <h1 style="color:white;margin:6px 0 0;font-size:20px;font-weight:800;">FitAI — {day_name} Plan</h1>
    <p style="color:rgba(255,255,255,0.8);margin:4px 0 0;font-size:13px;">Hello {name} 👋 Here is your meal plan for today</p>
  </div>

  <div style="padding:20px;">
    {meals_html}
  </div>

  <div style="padding:12px;background:#060e0a;text-align:center;">
    <p style="color:rgba(255,255,255,0.3);font-size:11px;margin:0;">
      💪 Stay consistent &nbsp;·&nbsp; 💧 Stay hydrated &nbsp;·&nbsp; © FitAI
    </p>
  </div>

</div>
</body>
</html>"""

    try:
        msg = EmailMultiAlternatives(
            subject    = subject,
            body       = plain,
            from_email = settings.EMAIL_HOST_USER,
            to         = [user.email],
        )
        msg.attach_alternative(html, 'text/html')
        msg.send(fail_silently=False)
        logger.info("[FitAI] Email sent to %s (%s)", user.email, day_name)
        return True
    except Exception as e:
        logger.error("[FitAI] Email FAILED for %s: %s", user.email, e)
        return False
