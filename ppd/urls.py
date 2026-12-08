from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.index, name='index'),
    path('departments/add/', views.add_department, name='add_department'),
    path('students/add/', views.add_student, name='add_student'),
    path('students/update/<int:student_id>/', views.update, name='update'),
    path('students/delete/<int:student_id>/', views.delete, name='delete'),
    path('staff/add/', views.add_staff, name='add_staff'),
    path('staff/delete/<int:staff_id>/', views.delete_staff, name='delete_staff'),
]