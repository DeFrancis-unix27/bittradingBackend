from django.urls import path
from .views import (
    signup_view,
    CookieTokenObtainView,
    RefreshFromCookieView,
    profile_view,
    ProtectedView,
)
from rest_framework_simplejwt.views import TokenVerifyView
from . import views

urlpatterns = [
    path("api/signup/", views.signup_view, name="signup"),
    path("api/login/", views.CookieTokenObtainView.as_view(), name="login"),
    path("api/refresh/", views.RefreshFromCookieView.as_view(), name="token_refresh"),
    path("api/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("api/profile/", views.profile_view, name="profile"),
    path("api/protected/", views.ProtectedView.as_view(), name="protected"),
    path("api/dashboard-stats/", views.DashboardView.as_view(), name="dashboard-stats"),
    path('api/plans/', views.InvestmentPlanListView.as_view(), name='plan-list'),
    path('api/investments/', views.InvestmentCreateView.as_view(), name='investment-create'),
    path("", views.home, name="home"),
    path("api/referral",views.ReferralEarningsView.as_view(), name="Referral"),
    path("api/transactions/", views.user_transactions, name="user-transactions"),
    path("api/create_deposit/",views.create_deposit,name="make_deposit"),
    path("api/create_withdrawal/", views.create_withdrawal, name="make_withdrawal"),
    
]
