from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    FOOD_PREF = [
        ('vegetarian', 'Vegetarian'),
        ('non_vegetarian', 'Non-Vegetarian'),
        ('eggetarian', 'Eggetarian'),
    ]

    user             = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    age              = models.PositiveIntegerField()
    gender           = models.CharField(max_length=10, choices=[('male','Male'),('female','Female'),('other','Other')])
    height_cm        = models.FloatField()
    current_weight_kg= models.FloatField()
    target_weight_kg = models.FloatField()
    duration_weeks   = models.PositiveIntegerField(help_text='Weeks to achieve goal')
    food_preference  = models.CharField(max_length=20, choices=FOOD_PREF)
    foods_to_avoid   = models.TextField(blank=True)
    foods_to_include = models.TextField(blank=True)
    notify_email     = models.BooleanField(default=True)
    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    def bmi(self):
        h = self.height_cm / 100
        return round(self.current_weight_kg / (h * h), 1)

    def daily_calorie_target(self):
        if self.gender == 'male':
            bmr = 10 * self.current_weight_kg + 6.25 * self.height_cm - 5 * self.age + 5
        else:
            bmr = 10 * self.current_weight_kg + 6.25 * self.height_cm - 5 * self.age - 161
        tdee = bmr * 1.375
        weight_diff = self.current_weight_kg - self.target_weight_kg
        weekly_loss = min(weight_diff / self.duration_weeks if self.duration_weeks > 0 else 0.5, 1.0)
        deficit = weekly_loss * 7700 / 7
        return round(max(tdee - deficit, 1200))

    def daily_protein_target(self):
        return round(self.target_weight_kg * 1.6)

    def __str__(self):
        return f"{self.user.username}'s Profile"


class DietPlan(models.Model):
    user         = models.ForeignKey(User, on_delete=models.CASCADE, related_name='diet_plans')
    plan_content = models.TextField()
    generated_at = models.DateTimeField(auto_now_add=True)
    week_start   = models.DateField()

    class Meta:
        ordering = ['-generated_at']

    def __str__(self):
        return f"{self.user.username} - Plan {self.week_start}"
