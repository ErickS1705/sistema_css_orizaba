from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import UsuarioCSS, Alumno, Clase, Inscripcion, Asistencia

# =========================================================================
# 1. GESTIÓN DEL MODELO DE USUARIO PERSONALIZADO (UsuarioCSS)
# =========================================================================
class UsuarioCSSAdmin(UserAdmin):
    # Configuramos qué campos se verán en la lista del panel
    list_display = ('matricula', 'username', 'email', 'rol', 'is_staff')
    
    # Añadimos nuestros campos personalizados en los formularios de edición y creación
    fieldsets = UserAdmin.fieldsets + (
        ('Información del CSS', {'fields': ('matricula', 'rol')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Información del CSS', {'fields': ('matricula', 'rol')}),
    )

# Registrar el usuario con su configuración extendida
admin.site.register(UsuarioCSS, UsuarioCSSAdmin)


# =========================================================================
# 2. GESTIÓN ELEGANTE DEL CONTROL DE ALUMNOS (Cédula de Inscripción)
# =========================================================================
@admin.register(Alumno)
class AlumnoAdmin(admin.ModelAdmin):
    # Columnas visibles en la lista general de alumnos
    list_display = ('folio', 'nombre', 'apellido_paterno', 'nivel_riesgo', 'fecha_registro')
    
    # Barra de búsqueda inteligente en tiempo real
    search_fields = ('folio', 'curp', 'nombre', 'apellido_paterno', 'nss')
    
    # Filtros laterales para segmentar la información rápidamente
    list_filter = ('nivel_riesgo', 'sexo', 'es_derechohabiente', 'fecha_registro')
    
    # Ordenación predeterminada (del registro más nuevo al más antiguo)
    ordering = ('-fecha_registro',)


# =========================================================================
# 3. REGISTRO DE MODELOS DE CONTROL ESCOLAR (Asistencia y Clases)
# =========================================================================
@admin.register(Clase)
class ClaseAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'docente', 'horario', 'fecha_inicio', 'fecha_fin')
    search_fields = ('nombre', 'docente__username', 'docente__first_name', 'docente__last_name')
    list_filter = ('fecha_inicio',)

@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):
    list_display = ('alumno', 'clase', 'fecha_inscripcion')
    search_fields = ('alumno__nombre', 'alumno__apellido_paterno', 'clase__nombre')
    list_filter = ('fecha_inscripcion',)

@admin.register(Asistencia)
class AsistenciaAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'clase', 'alumno', 'estatus')
    list_filter = ('estatus', 'fecha', 'clase')
    search_fields = ('alumno__nombre', 'alumno__apellido_paterno', 'clase__nombre')