from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('report-lost/', views.report_lost, name='report_lost'),
    path('report-found/', views.report_found, name='report_found'),
    path('items/', views.item_list, name='item_list'),
    path('item/<int:pk>/', views.item_detail, name='item_detail'),
    path('item/<int:pk>/claim/', views.claim_item, name='claim_item'),
    path('profile/', views.profile, name='profile'),
    path('matches/', views.matches_view, name='matches'),
    path('claim/<int:claim_id>/approve/', views.approve_claim_frontend, name='approve_claim'),
    path('claim/<int:claim_id>/reject/', views.reject_claim_frontend, name='reject_claim'),
    path('item/<int:pk>/delete/', views.delete_item_frontend, name='delete_item'),
]
