from django.urls import path
from . import views

urlpatterns = [
    path("event/<int:event_id>/", views.event_report, name="event_report"),
    path("event/<int:event_id>/export/csv/", views.export_event_report_csv, name="export_event_report_csv"),
    path("event/<int:event_id>/export/pdf/", views.export_event_report_pdf, name="export_event_report_pdf"),

    path("member/<str:username>/", views.member_report, name="member_report"),
    path("member/<str:username>/export/csv/", views.export_member_report_csv, name="export_member_report_csv"),
    path("member/<str:username>/export/pdf/", views.export_member_report_pdf, name="export_member_report_pdf"),

    path("organization/", views.organization_report, name="organization_report"),
    path("organization/export/csv/", views.export_organization_report_csv, name="export_organization_report_csv"),
    path('members/', views.member_list, name='member_list'),

]
