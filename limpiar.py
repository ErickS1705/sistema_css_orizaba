import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.db import connection

print("Conectando a css_orizaba_db para renombrar las tablas restantes...")
with connection.cursor() as cursor:
    # Lista de tablas a renombrar: (Nombre Viejo, Nombre Nuevo)
    tablas = [
        ("authentication_asistencia", "autenticacion_asistencia"),
        ("authentication_clase", "autenticacion_clase"),
        ("authentication_curso", "autenticacion_curso"),
        ("authentication_profesor", "autenticacion_profesor"),
        # Por si acaso faltaba la de alumnos:
        ("authentication_alumno", "autenticacion_alumno"), 
    ]
    
    for vieja, nueva in tablas:
        try:
            cursor.execute(f"ALTER TABLE {vieja} RENAME TO {nueva};")
            print(f"¡Tabla '{vieja}' renombrada exitosamente a '{nueva}'!")
        except Exception as e:
            # Si ya se llamaba en español, Postgres arrojará un error que saltaremos limpiamente
            print(f"Nota sobre '{vieja}': Probablemente ya estaba renombrada o no existe.")