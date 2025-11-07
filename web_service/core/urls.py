from django.urls import path

from . import views


urlpatterns = [
    path('', views.index_redirect, name='index_redirect'),
    path('my-scans/', views.PatientMyScanListView.as_view(), name='patient_my_scan_list'),
    path('doctor/scans/', views.DoctorScanListView.as_view(), name='doctor_scan_list'),
    path('doctor/patient/<int:patient_id>/', views.DoctorPatientScanListView.as_view(), name='doctor_patient_scan_list'),
    path('doctor/scans/<int:scan_id>/diagnose/', views.doctor_diagnose_scan, name='doctor_diagnose_scan'),
]
