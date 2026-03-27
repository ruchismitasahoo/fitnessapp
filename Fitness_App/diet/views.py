from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from .models import UserProfile, DietPlan
from .forms import RegisterForm, UserProfileForm
from .ai_engine import generate_diet_plan
import markdown
import re

DAY_NAMES  = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
DAY_EMOJIS = ['🌅', '🌤️', '⛅', '🌞', '🎉', '🌴', '😴']


def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'diet/home.html')


def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']   
            user.save()
            login(request, user)
            messages.success(request, 'Account created! Complete your profile to get your diet plan.')
            return redirect('setup_profile')
    else:
        form = RegisterForm()
    return render(request, 'diet/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
    else:
        form = AuthenticationForm()
    return render(request, 'diet/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def setup_profile(request):
    profile  = getattr(request.user, 'profile', None)
    is_edit  = profile is not None  # True = editing, False = first time setup
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            p = form.save(commit=False)
            p.user = request.user
            p.save()
            if is_edit:
                messages.success(request, 'Profile updated successfully!')
                return redirect('dashboard')
            else:
                messages.success(request, 'Profile saved! Generating your personalized diet plan...')
                return redirect('generate_plan')
    else:
        form = UserProfileForm(instance=profile)
    return render(request, 'diet/setup_profile.html', {'form': form, 'is_edit': is_edit})


@login_required
def generate_plan_view(request):
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return redirect('setup_profile')

    if request.method == 'GET':
        return render(request, 'diet/generating.html')

    try:
        plan_text = generate_diet_plan(profile)
        DietPlan.objects.create(
            user=request.user,
            plan_content=plan_text,
            week_start=timezone.localdate()
        )
        messages.success(request, 'Your 7-day diet plan is ready! 🎉')
    except Exception as e:
        err = str(e)
        if '429' in err or 'RESOURCE_EXHAUSTED' in err:
            messages.error(request, '⚠️ Gemini API quota exceeded.aistudio.google.com/apikey')
        elif 'API_KEY_INVALID' in err or '400' in err:
            messages.error(request, '❌ Invalid Gemini API key.')
        else:
            messages.error(request, f'Failed to generate plan: {err}')

    return redirect('dashboard')


@login_required
def dashboard(request):
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        return redirect('setup_profile')

    plan = DietPlan.objects.filter(user=request.user).order_by('-generated_at').first()

    # Real weekday: Monday=1 … Sunday=7
    today     = timezone.localdate()
    today_day = today.isoweekday()

    day_plans = split_plan_into_days(plan.plan_content) if plan else [''] * 7

    days_data = [
        {
            'num':      i + 1,
            'name':     DAY_NAMES[i],
            'emoji':    DAY_EMOJIS[i],
            'html':     day_plans[i],
            'is_today': (i + 1) == today_day,
        }
        for i in range(7)
    ]

    return render(request, 'diet/dashboard.html', {
        'profile':    profile,
        'plan':       plan,
        'days_data':  days_data,
        'today_day':  today_day,
        'today_name': DAY_NAMES[today_day - 1],
        'calories':   profile.daily_calorie_target(),
        'protein':    profile.daily_protein_target(),
        'bmi':        profile.bmi(),
    })


@login_required
def api_diet(request):
    """GET /api/diet/?day=Wednesday  or  /api/diet/?day=3"""
    day_param = request.GET.get('day', '').strip().title()
    day_index = None

    if day_param in DAY_NAMES:
        day_index = DAY_NAMES.index(day_param) + 1
    else:
        try:
            day_index = int(day_param)
            if not 1 <= day_index <= 7:
                day_index = None
        except ValueError:
            pass

    if day_index is None:
        return JsonResponse({'error': 'Invalid day. Use Monday-Sunday or 1-7.'}, status=400)

    plan = DietPlan.objects.filter(user=request.user).order_by('-generated_at').first()
    if not plan:
        return JsonResponse({'error': 'No diet plan found. Please generate one first.'}, status=404)

    day_plans = split_plan_into_days(plan.plan_content)
    today     = timezone.localdate()

    return JsonResponse({
        'day':          day_index,
        'day_name':     DAY_NAMES[day_index - 1],
        'today':        DAY_NAMES[today.isoweekday() - 1],
        'is_today':     today.isoweekday() == day_index,
        'plan_html':    day_plans[day_index - 1],
        'generated_at': plan.generated_at.isoformat(),
    })


def split_plan_into_days(raw):
    """
    Split AI plan text into exactly 7 HTML strings (index 0=Monday … 6=Sunday).
    Handles ## Day N, **Day N**, Day N: formats.
    """
    day_dict = {}

    # Pass 1 — primary format: ## Day N
    for part in re.split(r'(?=##\s*Day\s*[1-7]\b)', raw, flags=re.IGNORECASE):
        part = part.strip()
        m = re.match(r'##\s*Day\s*([1-7])', part, re.IGNORECASE)
        if m:
            day_dict[int(m.group(1))] = part

    # Pass 2 — fallback: **Day N** or Day N:
    if len(day_dict) < 2:
        day_dict = {}
        pattern = r'(?=(?:\*\*)?\s*Day\s*[1-7]\s*(?:\*\*)?\s*[-–:]|^Day\s*[1-7]\b)'
        for part in re.split(pattern, raw, flags=re.IGNORECASE | re.MULTILINE):
            part = part.strip()
            m = re.match(r'(?:\*\*)?\s*Day\s*([1-7])', part, re.IGNORECASE)
            if m:
                day_dict[int(m.group(1))] = part

    result = []
    for i in range(1, 8):
        if i in day_dict:
            result.append(markdown.markdown(day_dict[i], extensions=['extra']))
        else:
            result.append(markdown.markdown(
                f'## Day {i} - {DAY_NAMES[i-1]}\n\n'
                f'> Plan for this day is missing. Please click **Regenerate Plan**.',
                extensions=['extra']
            ))
    return result


@login_required
def regenerate_plan(request):
    if request.method == 'POST':
        DietPlan.objects.filter(user=request.user).delete()
    return redirect('generate_plan')
