from django import forms
from .models import Alumno

# 1. ESTE SE QUEDA IGUAL (Para Trabajo Social)
class AlumnoForm(forms.ModelForm):
    class Meta:
        model = Alumno
        exclude = ['fecha_registro', 'registrado_por']
        widgets = {
            'folio': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: ALU-98326'}),
            'curp': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '18 caracteres'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido_paterno': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido_materno': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_nacimiento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'sexo': forms.Select(attrs={'class': 'form-select'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10 dígitos'}),
            'correo': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'ejemplo@correo.com'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'es_derechohabiente': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'nss': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '11 dígitos'}),
            'agregado_medico': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 1M2015'}),
            'nivel_riesgo': forms.Select(attrs={'class': 'form-select'}),
            'estatus_inscripcion': forms.Select(attrs={'class': 'form-select'}), # Lo agregamos por consistencia interna
            'diagnostico_medico': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'observaciones_sociales': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

# 2. ESTE ES EL NUEVO FORMULARIO (Exclusivo para la Preinscripción Pública)
class PreinscripcionPublicaForm(forms.ModelForm):
    class Meta:
        model = Alumno
        # Explicitamente EXCLUIMOS todo lo que el ciudadano NO debe tocar ni enviar
        exclude = [
            'folio', 'nivel_riesgo', 'estatus_inscripcion', 
            'diagnostico_medico', 'observaciones_sociales', 
            'fecha_registro', 'registrado_por'
        ]
        # Solo estilizados los campos que sí va a llenar el ciudadano
        widgets = {
            'curp': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '18 caracteres'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido_paterno': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido_materno': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_nacimiento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'sexo': forms.Select(attrs={'class': 'form-select'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10 dígitos'}),
            'correo': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'ejemplo@correo.com'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'es_derechohabiente': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'nss': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '11 dígitos'}),
            'agregado_medico': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 1M2015'}),
        }