from django.http import HttpResponse
from django.views import generic
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required, user_passes_test

from .models import Scan, DoctorDiagnosis, Diagnosis, Patient
from .forms import ScanForm

def doctor_required(user):
    return user.is_authenticated and user.is_doctor

def patient_required(user):
    return user.is_authenticated and user.is_patient

@login_required
def index_redirect(request):
    user = request.user
    if user.is_doctor:
        return redirect('doctor_scan_list')
    if user.is_patient:
        return redirect('patient_my_scan_list')
    return HttpResponseForbidden("Unknown user role.")

@method_decorator(login_required, name='dispatch')
class PatientMyScanListView(generic.ListView):
    model = Scan
    template_name = 'patient/scan_list.html'
    context_object_name = 'scans'

    def get_queryset(self):
        return (
            Scan.objects
            .filter(patient__user=self.request.user)
            .select_related('ai_diagnosis', 'doctor_diagnosis')
            .order_by('-submitted_at')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = ScanForm()
        return context

    def post(self, request, *args, **kwargs):
        form = ScanForm(request.POST, request.FILES)
        if form.is_valid():
            scan = form.save(commit=False)
            scan.patient = request.user.patient
            scan.save()
            return redirect('patient_my_scan_list')
        self.object_list = self.get_queryset()
        return self.render_to_response(self.get_context_data(form=form))

@method_decorator(login_required, name='dispatch')
class DoctorPatientScanListView(generic.ListView):
    model = Scan
    template_name = 'doctor/patient_scan_list.html'
    context_object_name = 'scans'

    def get_queryset(self):
        patient_id = self.kwargs['patient_id']
        qs = (
            Scan.objects
            .filter(patient__user=patient_id)
            .select_related('ai_diagnosis', 'doctor_diagnosis')
        )
        order = self.request.GET.get('order')
        return qs.order_by(order) if order else qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['patient'] = get_object_or_404(
            Patient,
            id=self.kwargs['patient_id'],
            doctor__user=self.request.user
        )
        return context

    def post(self, request, *args, **kwargs):
        form = ScanForm(request.POST, request.FILES)
        if form.is_valid():
            scan = form.save(commit=False)
            scan.patient = request.user.patient
            scan.save()
            return redirect('doctor_patient_scan_list')
        self.object_list = self.get_queryset()
        return self.render_to_response(self.get_context_data(form=form))

@method_decorator(login_required, name='dispatch')
@method_decorator(user_passes_test(doctor_required, login_url='/login/'), name='dispatch')
class DoctorScanListView(generic.ListView):
    model = Scan
    template_name = 'doctor/scan_list.html'
    context_object_name = 'scans'

    def get_queryset(self):
        qs = (
            Scan.objects
            .filter(patient__doctor__user=self.request.user)
            .select_related('ai_diagnosis', 'doctor_diagnosis')
        )
        order = self.request.GET.get('order')
        return qs.order_by(order) if order else qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['diagnosis_choices'] = Diagnosis.choices
        return context

@login_required
@require_POST
@user_passes_test(doctor_required, login_url='/login/')
def doctor_diagnose_scan(request, scan_id):
    scan = get_object_or_404(Scan, id=scan_id, patient__doctor__user=request.user)
    diagnosis_value = request.POST.get('diagnosis')
    notes = request.POST.get('notes', '')

    diagnosis, _ = DoctorDiagnosis.objects.update_or_create(
        scan=scan,
        defaults={'diagnosis': diagnosis_value, 'notes': notes}
    )
    return redirect(request.META.get('HTTP_REFERER', 'doctor_scan_list'))
