from django.contrib import admin
from .models import UserProfile, DietPlan

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'current_weight_kg', 'target_weight_kg', 'food_preference', 'notify_email']

@admin.register(DietPlan)
class DietPlanAdmin(admin.ModelAdmin):
    list_display = ['user', 'week_start', 'generated_at']
    readonly_fields = ['plan_content', 'generated_at']
