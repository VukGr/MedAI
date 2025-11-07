from django.db import models
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from django.conf import settings
import threading
import requests

class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)

    def __str__(self):
        return f'Dr. {self.user.get_full_name()}'

class Patient(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    doctor = models.ForeignKey(Doctor, on_delete=models.SET_NULL, null=True, related_name='patients')

    def __str__(self):
        return f'Patient {self.user.get_full_name()}'

@property
def is_doctor(self):
    return hasattr(self, 'doctor')

@property
def is_patient(self):
    return hasattr(self, 'patient')

User.add_to_class('is_doctor', is_doctor)
User.add_to_class('is_patient', is_patient)


class Scan(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='scans')
    submitted_at = models.DateTimeField('Date submitted', auto_now_add=True)
    image = models.FileField(upload_to="scans/%Y/%m/%d/")

    def status(self):
        if hasattr(self, 'doctor_diagnosis'):
            return 'Confirmed'
        elif hasattr(self, 'ai_diagnosis'):
            return 'AI scanned'
        return 'Waiting'

    def save(self, *args, **kwargs):
        # Only trigger AI scan for new uploads
        new_instance = self.pk is None
        super().save(*args, **kwargs)

        if new_instance:
            threading.Thread(target=self._run_ai_scan, daemon=True).start()

    def _run_ai_scan(self):
        try:
            ai_url = getattr(settings, 'AI_API_URL', 'http://localhost:5001/scan')

            with self.image.open('rb') as img_file:
                response = requests.post(ai_url, files={'file': img_file})
                response.raise_for_status()
                data = response.json()
                self._save_ai_results(data)
        except Exception as e:
            print(f"[AI SCAN ERROR] Failed for Scan {self.pk}: {e}")

    def _save_ai_results(self, data):
        best_label = 'N'
        did_stage2 = data['did_stage2']
        # Tumor detected
        if did_stage2:
            predictions = {
                'G': data['glioma'],
                'M': data['meningioma'],
                'P': data['pituitary'],
                'N': data['no_tumor'],
            }
            best_label = max(predictions, key=predictions.get)

        AIDiagnosis.objects.update_or_create(
            scan=self,
            defaults={
                'diagnosis': best_label,
                'did_stage2': did_stage2,
                'confidence_glioma': data['glioma'],
                'confidence_meningioma': data['meningioma'],
                'confidence_pituitary': data['pituitary'],
                'confidence_notumor': data['no_tumor'],
                'confidence_notumor_stage1': data['no_tumor_stage1'],
            }
        )

    def get_diagnosis(self):
        status = self.status()
        if status == 'Confirmed':
            return self.doctor_diagnosis.get_diagnosis_display()
        elif status == 'AI scanned':
            return self.ai_diagnosis.get_diagnosis_display()
        else:
            return ''

    def __str__(self):
        status = self.status()
        if status != 'Waiting':
            status += f': {self.get_diagnosis()}'
        return 'Scan %s (%s)' % (self.patient.user.get_full_name(), status)

class Diagnosis(models.TextChoices):
    NO_TUMOR = 'N', _('No tumor')
    GLIOMA = 'G', _('Glioma')
    MENINGIOMA = 'M', _('Meningioma')
    PITUITARY = 'P', _('Pituitary')
    OTHER = 'O', _('Other')

class DoctorDiagnosis(models.Model):
    class Meta:
        verbose_name = 'Doctor Diagnosis'
        verbose_name_plural = 'Doctor Diagnoses'

    scan = models.OneToOneField(Scan, on_delete=models.CASCADE, related_name='doctor_diagnosis')
    submitted_at = models.DateTimeField('Date submitted', auto_now_add=True)
    diagnosis = models.CharField(max_length=1, choices=Diagnosis.choices)
    notes = models.TextField()

    def __str__(self):
        return f'{self.scan}'

class AIDiagnosis(models.Model):
    class Meta:
        verbose_name = 'AI Diagnosis'
        verbose_name_plural = 'AI Diagnoses'

    scan = models.OneToOneField(Scan, on_delete=models.CASCADE, related_name='ai_diagnosis')
    submitted_at = models.DateTimeField('Date submitted', auto_now_add=True)
    diagnosis = models.CharField(max_length=1, choices=Diagnosis.choices)
    did_stage2 = models.BooleanField()
    confidence_notumor = models.FloatField()
    confidence_glioma = models.FloatField()
    confidence_meningioma = models.FloatField()
    confidence_pituitary = models.FloatField()
    confidence_notumor_stage1 = models.FloatField()

    def __str__(self):
        return f'{self.scan}'
