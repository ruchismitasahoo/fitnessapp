from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/setup/', views.setup_profile, name='setup_profile'),
    path('plan/generate/', views.generate_plan_view, name='generate_plan'),
    path('plan/regenerate/', views.regenerate_plan, name='regenerate_plan'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('api/diet/', views.api_diet, name='api_diet'),
]
