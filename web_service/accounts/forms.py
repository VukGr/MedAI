from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from core.models import Doctor, Patient

class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget

            existing_classes = widget.attrs.get('class', '')
            widget.attrs['class'] = f'{existing_classes} form-control'.strip()

            field.label_suffix = ': '
            field.widget.attrs.setdefault('placeholder', field.label)

class StyledAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    pass

class PatientRegistrationForm(BootstrapFormMixin, UserCreationForm):
    first_name = forms.CharField(label='First Name', max_length=30, required=True)
    last_name = forms.CharField(label='Last Name', max_length=30, required=True)
    email = forms.EmailField(required=True)
    doctor = forms.ModelChoiceField(
        queryset=Doctor.objects.all(),
        required=True,
        empty_label="Select your doctor"
    )

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "doctor", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]

        if commit:
            user.save()
            Patient.objects.create(
                user=user,
                doctor=self.cleaned_data.get('doctor')
            )
        return user
