from google import genai
from google.genai import types
from django.conf import settings
import logging

logger    = logging.getLogger(__name__)
DAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MODELS    = ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-2.0-flash-lite']


def build_diet_prompt(profile):
    calories    = profile.daily_calorie_target()
    protein     = profile.daily_protein_target()
    weight_diff = profile.current_weight_kg - profile.target_weight_kg
    avoid       = profile.foods_to_avoid or 'None'
    include     = profile.foods_to_include or 'None'
    pref        = profile.food_preference

    if pref == 'vegetarian':
        protein_sources = 'Paneer, Dal, Rajma, Chana, Tofu, Curd, Sprouts'
        diet_note = 'STRICTLY vegetarian. NO meat, fish, or eggs.'
    elif pref == 'eggetarian':
        protein_sources = 'Eggs, Paneer, Dal, Rajma, Chana, Curd, Sprouts'
        diet_note = 'Vegetarian + Eggs allowed. NO meat or fish.'
    else:
        protein_sources = 'Chicken, Fish, Eggs, Mutton, Prawns, Paneer, Dal'
        diet_note = 'Non-vegetarian. All proteins allowed.'

    return f"""You are a certified nutritionist. Generate a COMPLETE 7-day Indian diet plan Monday to Sunday.

USER:
- Age: {profile.age} | Gender: {profile.gender.title()} | BMI: {profile.bmi()}
- Current: {profile.current_weight_kg}kg | Target: {profile.target_weight_kg}kg | Goal: Lose {weight_diff:.1f}kg in {profile.duration_weeks} weeks
- Diet: {pref.replace('_',' ').title()} — {diet_note}
- Avoid: {avoid} | Include: {include}
- Daily Target: {calories} kcal | {protein}g protein

RULES:
1. Output ALL 7 days. Use EXACTLY these headers:
   ## Day 1 - Monday
   ## Day 2 - Tuesday
   ## Day 3 - Wednesday
   ## Day 4 - Thursday
   ## Day 5 - Friday
   ## Day 6 - Saturday
   ## Day 7 - Sunday

2. Each day has EXACTLY these 6 sections:
   ### Breakfast
   ### Mid-Morning Fruit
   ### Lunch
   ### Evening Snack
   ### Dinner
   ### Daily Total

3. Mid-Morning Fruit MUST be one fruit every day:
   Mon=Apple, Tue=Banana, Wed=Papaya, Thu=Watermelon, Fri=Guava, Sat=Orange, Sun=Mango

4. NO meal name repeats across 7 days.

5. Cuisine rotation:
   Mon: South Indian | Tue: North Indian | Wed: South Indian
   Thu: North Indian | Fri: Chinese-Indian | Sat: Mixed | Sun: Special

6. EACH meal item format (NO ingredients, NO description, just this):
   **Meal Name** | Calories: XXX kcal | Protein: XXg

7. Daily Total: **Total: XXX kcal | XXg protein**

8. Stay within +-100 kcal of {calories} daily. Protein >= {protein}g daily.

9. {diet_note}

10. No intro, no commentary. Start directly with ## Day 1 - Monday."""


def generate_diet_plan(profile):
    """Try every API key with every model until one works."""
    prompt   = build_diet_prompt(profile)
    api_keys = getattr(settings, 'GEMINI_API_KEYS', [])

    # fallback: support old single key too
    old_key = getattr(settings, 'GEMINI_API_KEY', None)
    if old_key and old_key not in api_keys:
        api_keys.append(old_key)

    if not api_keys:
        raise ValueError('No Gemini API keys configured in .env')

    last_err = None
    for key_index, api_key in enumerate(api_keys):
        for model in MODELS:
            try:
                client   = genai.Client(api_key=api_key)
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        max_output_tokens=4096,
                        temperature=0.7
                    )
                )
                text = response.text.strip() if response.text else ''
                if not text:
                    raise ValueError('Empty response from API')
                missing = [i for i in range(1, 8) if f'Day {i}' not in text]
                if missing:
                    raise ValueError(f'Missing days: {missing}')
                logger.info('[FitAI] Plan generated using key %d model %s', key_index + 1, model)
                return text
            except Exception as e:
                err = str(e)
                if '429' in err or 'RESOURCE_EXHAUSTED' in err:
                    logger.warning('[FitAI] Key %d model %s quota exceeded, trying next', key_index + 1, model)
                elif '404' in err or 'NOT_FOUND' in err:
                    logger.warning('[FitAI] Model %s not found, trying next', model)
                    break  # no point trying same model with next key
                else:
                    logger.warning('[FitAI] Key %d model %s error: %s', key_index + 1, model, err[:80])
                last_err = e
                continue

    raise Exception(
        'All Gemini API keys are exhausted. '
        'Add a new key from a different Google account at aistudio.google.com/apikey '
        'and add it as GEMINI_API_KEY_5 in your .env file.'
    )


def get_todays_plan(plan_content, day_number):
    """Extract a specific day raw text from the full plan."""
    import re
    parts = re.split(r'(?=##\s*Day\s*\d)', plan_content, flags=re.IGNORECASE)
    for part in parts:
        m = re.match(r'##\s*Day\s*(\d)', part.strip(), re.IGNORECASE)
        if m and int(m.group(1)) == day_number:
            return part.strip()
    return plan_content
