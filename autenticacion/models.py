import datetime
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.utils import timezone

class UsuarioCSS(AbstractUser):
    ROLES_CHOICES = [
        ('ADMINISTRADOR', 'Administrador'),
        ('TRABAJO_SOCIAL', 'Trabajo Social'),
        ('DOCENTE', 'Docente'),
        ('JEFATURA', 'Jefe de Departamento'),
    ]
    matricula = models.CharField(max_length=20, unique=True, verbose_name="Matrícula")
    rol = models.CharField(max_length=20, choices=ROLES_CHOICES, default='DOCENTE')
    
    USERNAME_FIELD = 'matricula'
    REQUIRED_FIELDS = ['username', 'email']

    def __str__(self):
        full_name = self.get_full_name()
        return f"{full_name if full_name else self.username} ({self.matricula}) - {self.get_rol_display()}"


class Alumno(models.Model):
    RIESGO_CHOICES = [
        ('SIN_RIESGO', 'Sin Riesgo (Verde)'),
        ('MODERADO', 'Riesgo Moderado (Dorado)'),
        ('CRITICO', 'Riesgo Crítico (Rojo)'),
    ]
    SEXO_CHOICES = [('M', 'Masculino'), ('F', 'Femenino'), ('X', 'No Binario')]
    ESTATUS_INSCRIPCION_CHOICES = [
        ('PREINSCRITO', 'Preinscrito (Pendiente de Pago)'),
        ('INSCRITO', 'Inscrito (Pago Verificado)'),
        ('BAJA', 'Baja por Vencimiento / Cancelación'),
    ]

    # Datos Identificadores y Personales
    folio = models.CharField(max_length=20, unique=True, verbose_name="Folio de Alumno")
    curp = models.CharField(max_length=18, unique=True, verbose_name="CURP")
    nombre = models.CharField(max_length=100, verbose_name="Nombre(s)")
    apellido_paterno = models.CharField(max_length=100, verbose_name="Apellido Paterno")
    apellido_materno = models.CharField(max_length=100, verbose_name="Apellido Materno", blank=True, null=True)
    fecha_nacimiento = models.DateField(verbose_name="Fecha de Nacimiento")
    sexo = models.CharField(max_length=1, choices=SEXO_CHOICES, verbose_name="Sexo")
    telefono = models.CharField(max_length=15, verbose_name="Teléfono de Contacto")
    correo = models.EmailField(verbose_name="Correo Electrónico", blank=True, null=True)
    direccion = models.TextField(verbose_name="Dirección Completa")

    # Datos Institucionales
    es_derechohabiente = models.BooleanField(default=False, verbose_name="¿Es Derechohabiente del IMSS?")
    nss = models.CharField(max_length=11, blank=True, null=True, verbose_name="Número de Seguridad Social (NSS)")
    agregado_medico = models.CharField(max_length=10, blank=True, null=True, verbose_name="Agregado Médico")

    # Control de Trabajo Social
    nivel_riesgo = models.CharField(max_length=15, choices=RIESGO_CHOICES, default='SIN_RIESGO', verbose_name="Nivel de Riesgo")
    diagnostico_medico = models.TextField(blank=True, null=True, verbose_name="Diagnóstico Clínico o Preventivo")
    observaciones_sociales = models.TextField(blank=True, null=True, verbose_name="Observaciones de Trabajo Social")

    # NUEVOS CAMPOS: SOPORTE DE COMPROBACIÓN DE PAGO
    comprobante_pago = models.FileField(upload_to='comprobantes_pagos/', blank=True, null=True, verbose_name="Comprobante de Pago Adjunto")
    referencia_transferencia = models.CharField(max_length=50, blank=True, null=True, verbose_name="Referencia de Transferencia")

    estatus_inscripcion = models.CharField(max_length=20, choices=ESTATUS_INSCRIPCION_CHOICES, default='PREINSCRITO', verbose_name="Estatus de Inscripción")
    fecha_registro = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Alta")
    registrado_por = models.ForeignKey(UsuarioCSS, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Trabajadora Social")

    # FUNCIÓN DINÁMICA: CÓMPUTO DE TIEMPOS RESTANTES (LÍMITE 3 DÍAS DESDE EL REGISTRO)
    @property
    def dias_restantes_pago(self):
        if self.estatus_inscripcion != 'PREINSCRITO':
            return "N/A"
        
        fecha_limite = self.fecha_registro + datetime.timedelta(days=3)
        ahora = timezone.now()
        
        if ahora > fecha_limite:
            # Si el tiempo expiró y sigue preinscrito, lo marcamos vencido
            return "VENCIDO"
            
        diferencia = fecha_limite - ahora
        return max(0, diferencia.days)

    def __str__(self):
        return f"{self.folio} - {self.nombre} {self.apellido_paterno} [{self.get_estatus_inscripcion_display()}]"

    class Meta:
        verbose_name = "Alumno"
        verbose_name_plural = "Alumnos"
        ordering = ['-fecha_registro']


class Clase(models.Model):
    nombre = models.CharField(max_length=100, verbose_name="Nombre de la Clase/Taller")
    docente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, limit_choices_to={'rol': 'DOCENTE'}, verbose_name="Docente Asignado")
    horario = models.CharField(max_length=100, blank=True, null=True, verbose_name="Horario")
    fecha_inicio = models.DateField(blank=True, null=True)
    fecha_fin = models.DateField(blank=True, null=True)
    
@property
def dias_permitidos_num(self):
        """
        Retorna una lista de números (0=Lunes, 6=Domingo) permitidos para la clase.
        Soporta formatos individuales y rangos como 'Lunes a Viernes'.
        """
        dias = []
        horario_lower = self.horario.lower() if self.horario else ""
        
        # CASO ESPECIAL: Rangos de "Lunes a Viernes" o "Lunes a Sábado"
        if 'lunes a viernes' in horario_lower or 'lun a vie' in horario_lower or 'lunes-viernes' in horario_lower:
            return [0, 1, 2, 3, 4]  # Lunes, Martes, Miércoles, Jueves, Viernes
        if 'lunes a sábado' in horario_lower or 'lunes a sabado' in horario_lower or 'lun a sab' in horario_lower or 'lunes-sábado' in horario_lower:
            return [0, 1, 2, 3, 4, 5]
        
        # CASO TRADICIONAL: Días separados (ej: "Lunes, Miércoles y Viernes")
        if 'lun' in horario_lower: dias.append(0)
        if 'mar' in horario_lower: dias.append(1)
        if 'mie' in horario_lower or 'mié' in horario_lower: dias.append(2)
        if 'jue' in horario_lower: dias.append(3)
        if 'vie' in horario_lower: dias.append(4)
        if 'sab' in horario_lower or 'sáb' in horario_lower: dias.append(5)
        if 'dom' in horario_lower: dias.append(6)
        
        # Si por alguna razón está vacío el campo o no coincide, permitir toda la semana para no bloquear
        if not dias:
            return [0, 1, 2, 3, 4, 5, 6]
            
        return dias

class Meta:
        verbose_name = "Clase"
        verbose_name_plural = "Clases"

def __str__(self):
        docente_name = self.docente.get_full_name() if self.docente else None
        prof_info = docente_name if docente_name else (self.docente.username if self.docente else "Sin Docente")
        horario_info = f" [{self.horario}]" if self.horario else " [Sin Horario]"
        return f"{self.nombre}{horario_info} - Prof. {prof_info}"


class Inscripcion(models.Model):
    alumno = models.ForeignKey(Alumno, on_delete=models.CASCADE, related_name="inscripciones")
    clase = models.ForeignKey(Clase, on_delete=models.CASCADE, related_name="alumnos_inscritos")
    fecha_inscripcion = models.DateTimeField(auto_now_add=True)

    METODO_PAGO_CHOICES = [
        ('EFECTIVO', 'Efectivo'),
        ('TRANSFERENCIA', 'Transferencia o Depósito'),
    ]
    
    metodo_pago = models.CharField(max_length=20, choices=METODO_PAGO_CHOICES, blank=True, null=True)
    voucher_pago = models.FileField(upload_to='vouchers/', blank=True, null=True)
    numero_referencia = models.CharField(max_length=50, blank=True, null=True)
    
    class Meta:
        unique_together = ('alumno', 'clase')
        verbose_name = "Inscripción"
        verbose_name_plural = "Inscripciones"


class Asistencia(models.Model):
    ESTATUS_CHOICES = [('ASISTENCIA', 'Asistencia'), ('FALTA', 'Falta'), ('JUSTIFICADO', 'Justificado')]
    clase = models.ForeignKey(Clase, on_delete=models.CASCADE, related_name="asistencias")
    alumno = models.ForeignKey(Alumno, on_delete=models.CASCADE, related_name="registro_asistencias")
    fecha = models.DateField(verbose_name="Fecha de la Clase")
    estatus = models.CharField(max_length=15, choices=ESTATUS_CHOICES, default='ASISTENCIA')
    observaciones = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        unique_together = ('clase', 'alumno', 'fecha')