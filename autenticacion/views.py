import json
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.contrib import messages
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from .forms import AlumnoForm, PreinscripcionPublicaForm

from .forms import AlumnoForm  # Recuerda crear AlumnoPublicoForm en tu forms.py si deseas filtrarlo más adelante
from .models import Alumno, Clase, Asistencia, UsuarioCSS, Inscripcion

# =========================================================================
# CONTROL DE ACCESO Y AUTENTICACIÓN
# =========================================================================
def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_router')
    if request.method == 'POST':
        matricula_input = request.POST.get('matricula')
        password_input = request.POST.get('password')
        user = authenticate(request, username=matricula_input, password=password_input)
        if user is not None:
            login(request, user)
            return redirect('dashboard_router')
        else:
            messages.error(request, "Matrícula o contraseña incorrectas.")
    return render(request, 'authentication/login.html')

@login_required
def dashboard_router(request):
    rol = request.user.rol
    if rol == 'JEFATURA':
        return redirect('panel_jefatura')
    elif rol == 'TRABAJO_SOCIAL':
        return redirect('panel_trabajo_social')
    elif rol == 'DOCENTE':
        return redirect('panel_docente')
    elif rol == 'ADMINISTRADOR' or request.user.is_superuser:
        return redirect('panel_admin')
    return redirect('login')

@login_required
def panel_admin(request):
    return render(request, 'authentication/panel_admin.html')


# =========================================================================
# MÓDULO: TRABAJO SOCIAL (Gestión de Expedientes y Procesamiento de Pagos)
# =========================================================================
@login_required
def panel_trabajo_social(request):
    """
    Vista principal del Panel de Trabajo Social.
    Muestra el listado de alumnos y estadísticas.
    """
    # 1. CORRECCIÓN CRÍTICA: Traer tanto alumnos PREINSCRITOS como INSCRITOS 
    # para que al validar el pago NO desaparezcan de la tabla principal.
    alumnos = Alumno.objects.filter(estatus_inscripcion__in=['PREINSCRITO', 'INSCRITO', 'PREINCRITO'])
    
    # Cálculos para los cuadros de estadísticas superiores
    total_expedientes = alumnos.count()
    casos_criticos = alumnos.filter(nivel_riesgo='CRITICO').count()
    
    # Otras variables que usa tu plantilla (ejemplos adaptables)
    clases_disponibles = Clase.objects.all() if 'Clases' in globals() else []
    docentes_activos = [] # Completa con tu lógica de profesores si es necesario
    
    context = {
        'alumnos': alumnos,
        'total_expedientes': total_expedientes,
        'casos_criticos': casos_criticos,
        'clases_disponibles': clases_disponibles,
        'docentes_activos': docentes_activos,
    }
    return render(request, 'authentication/panel_trabajo_social.html', context)

@login_required
def registrar_alumno(request):
    if request.user.rol != 'TRABAJO_SOCIAL' and request.user.rol != 'ADMINISTRADOR' and not request.user.is_superuser:
        messages.error(request, "No tienes permisos.")
        return redirect('dashboard_router')

    if request.method == 'POST':
        form = AlumnoForm(request.POST)
        if form.is_valid():
            alumno = form.save(commit=False)
            alumno.registrado_por = request.user
            alumno.save()
            messages.success(request, f"Alumno {alumno.nombre} guardado exitosamente.")
            return redirect('panel_trabajo_social')
        else:
            for campo, errores in form.errors.items():
                for error in errores:
                    messages.error(request, f"Error en el campo '{campo}': {error}")
    else:
        form = AlumnoForm()
        
    return render(request, 'authentication/registrar_alumno.html', {'form': form})

@login_required
def ver_expediente(request, alumno_id):
    if request.user.rol != 'TRABAJO_SOCIAL' and not request.user.is_superuser:
        messages.error(request, "Acceso denegado.")
        return redirect('dashboard_router')
    alumno = get_object_or_404(Alumno, id=alumno_id)
    return render(request, 'authentication/ver_expediente.html', {'alumno': alumno})

@login_required
def confirmar_pago_alumno(request, alumno_id):
    """
    Procesa el formulario del Modal para validar y registrar el pago.
    """
    if request.method == 'POST':
        alumno = get_object_or_404(Alumno, id=alumno_id)
        
        # 2. CAPTURA DE DATOS DESDE EL MODAL HTML
        metodo = request.POST.get('metodo_pago')
        alumno.metodo_pago = metodo
        
        if metodo == 'TRANSFERENCIA':
            # Guarda la clave numérica/alfanumérica enviada por el usuario
            alumno.referencia_transferencia = request.POST.get('referencia_transferencia')
            alumno.comprobante_pago = None # Limpia por si había boucher previo
        else:
            # Captura el archivo PDF, PNG o JPG cargado
            if 'comprobante_pago' in request.FILES:
                alumno.comprobante_pago = request.FILES['comprobante_pago']
            alumno.referencia_transferencia = "" # Limpia por si había transferencia previa
        
        # Actualiza el estatus oficial para que el HTML pinte el bloque verde
        alumno.estatus_inscripcion = 'INSCRITO'
        alumno.save() # Guarda todos los cambios en la base de datos
        
        messages.success(request, f"¡Excelente! El pago de {alumno.nombre} ha sido validado. Ahora es Inscrito Oficial.")
        return redirect('panel_trabajo_social')
        
    return redirect('panel_trabajo_social')

@login_required
def pagos_validados(request):
    inscripciones_validadas = Inscripcion.objects.filter(metodo_pago__isnull=True).select_related('alumno', 'clase')
    context = {
        'inscripciones': inscripciones_validadas,
    }
    return render(request, 'autenticacion/pagos_validados.html', context)

@login_required
def validar_pago_trabajo_social(request, inscripcion_id):
    inscripcion = get_object_or_404(Inscripcion, id=inscripcion_id)
    
    if request.method == 'POST':
        metodo = request.POST.get('metodo_pago')
        inscripcion.metodo_pago = metodo
        
        if metodo == 'EFECTIVO':
            if 'voucher_pago' in request.FILES:
                inscripcion.voucher_pago = request.FILES['voucher_pago']
                inscripcion.numero_referencia = None
        
        elif metodo == 'TRANSFERENCIA':
            inscripcion.numero_referencia = request.POST.get('numero_referencia')
            inscripcion.voucher_pago = None

        inscripcion.validado = True
        inscripcion.save()
        
        messages.success(request, f"Pago del alumno {inscripcion.alumno} validado correctamente.")
        return redirect('panel_trabajo_social')
    
@login_required
def dar_alta_clase(request):
    if request.user.rol != 'TRABAJO_SOCIAL' and not request.user.is_superuser:
        return redirect('dashboard_router')
    if request.method == 'POST':
        nombre_curso = request.POST.get('nombre_curso')
        docente_id = request.POST.get('docente')
        horario = request.POST.get('horario')
        if nombre_curso and docente_id:
            docente_asignado = get_object_or_404(UsuarioCSS, id=docente_id, rol='DOCENTE')
            Clase.objects.create(nombre=nombre_curso, docente=docente_asignado, horario=horario)
            messages.success(request, f"Curso '{nombre_curso}' dado de alta.")
    return redirect('panel_trabajo_social')

@login_required
def eliminar_clase(request):
    if request.user.rol != 'TRABAJO_SOCIAL' and not request.user.is_superuser:
        return redirect('dashboard_router')
    if request.method == 'POST':
        clase_id = request.POST.get('clase_id')
        if clase_id:
            clase = get_object_or_404(Clase, id=clase_id)
            clase.delete()
            messages.success(request, "Curso eliminado de forma permanente.")
    return redirect('panel_trabajo_social')

@login_required
def inscribir_alumno_curso(request):
    if request.user.rol != 'TRABAJO_SOCIAL' and not request.user.is_superuser:
        return redirect('dashboard_router')
    if request.method == 'POST':
        alumno_id = request.POST.get('alumno')
        clase_id = request.POST.get('clase')
        if alumno_id and clase_id:
            alumno = get_object_or_404(Alumno, id=alumno_id)
            clase = get_object_or_404(Clase, id=clase_id)
            if alumno.estatus_inscripcion == 'PREINSCRITO':
                messages.warning(request, "No se puede incorporar a cursos a alumnos sin pago liquidado.")
            else:
                Inscripcion.objects.get_or_create(alumno=alumno, clase=clase)
                messages.success(request, "Inscripción completada.")
    return redirect('panel_trabajo_social')


# =========================================================================
# MÓDULO NUEVO: PREINSCRIPCIÓN ABIERTA AL PÚBLICO GENERAL
# =========================================================================
def preinscripcion_publica(request):
    if request.method == 'POST':
        # Usamos el formulario especializado del público
        form = PreinscripcionPublicaForm(request.POST)
        
        if form.is_valid():
            # commit=False frena el guardado inmediato en la BD para dejarnos meter mano
            alumno = form.save(commit=False)
            
            # Asignamos los campos internos obligatorios por defecto
            alumno.estatus_inscripcion = 'PREINCRITO' # Revisa si en tu modelo usas 'PREINCRITO' o una letra como 'P'
            alumno.nivel_riesgo = 'BAJO'             # Revisa si en tu modelo usas 'BAJO' o una letra como 'B'
            alumno.folio = 'PENDIENTE'
            
            # Ahora sí, guardamos el registro en la BD
            alumno.save()
            
            # Guardar el taller de interés si aplica
            id_clase = request.POST.get('clase_interes')
            if id_clase:
                # Aquí ejecutas tu lógica de inscripción temporal a la clase...
                pass
                
            messages.success(request, '¡Preinscripción enviada con éxito! Trabajo Social la validará.')
            return redirect('login')
        else:
            messages.error(request, 'Por favor, corrige los errores en el formulario.')
    else:
        form = PreinscripcionPublicaForm()

    clases_disponibles = Clase.objects.all()
    return render(request, 'publico/preinscribir_alumno.html', {
        'form': form,
        'clases_disponibles': clases_disponibles
    })
@login_required
def aprobar_preinscripcion(request, alumno_id):
    """
    Acción interna de Trabajo Social para admitir la solicitud pública.
    """
    if request.user.rol != 'TRABAJO_SOCIAL' and not request.user.is_superuser:
        return HttpResponse("No autorizado", status=403)
        
    alumno = get_object_or_404(Alumno, id=alumno_id)
    alumno.estatus_inscripcion = 'ACTIVO'  # O el estatus base que utilices previo al pago definitivo
    alumno.registrado_por = request.user
    alumno.save()
    
    messages.success(request, f"La preinscripción de {alumno.nombre} ha sido aprobada.")
    return redirect('panel_trabajo_social')

@login_required
def rechazar_preinscripcion(request, alumno_id):
    """
    Acción interna de Trabajo Social para denegar y limpiar solicitudes falsas.
    """
    if request.user.rol != 'TRABAJO_SOCIAL' and not request.user.is_superuser:
        return HttpResponse("No autorizado", status=403)
        
    alumno = get_object_or_404(Alumno, id=alumno_id)
    nombre_alumno = alumno.nombre
    alumno.delete()  # Elimina el registro para evitar basura en la BD
    
    messages.warning(request, f"La solicitud de {nombre_alumno} fue rechazada y eliminada.")
    return redirect('panel_trabajo_social')


# =========================================================================
# EXPORTACIÓN AUTOMATIZADA A EXCEL (TRABAJO SOCIAL / JEFATURA)
# =========================================================================
@login_required
def exportar_alumnos_excel(request):
    if request.user.rol not in ['TRABAJO_SOCIAL', 'JEFATURA'] and not request.user.is_superuser:
        return HttpResponse("Acceso no autorizado a descargas del padrón.", status=403)
        
    wb = Workbook()
    ws = wb.active
    clase_id = request.GET.get('clase_id', 'TODAS')
    alumnos = Alumno.objects.all().prefetch_related('inscripciones__clase')
    nombre_clase_reporte = "Todas las Clases"
    
    if clase_id and clase_id != 'TODAS':
        clase_seleccionada = get_object_or_404(Clase, id=clase_id)
        nombre_clase_reporte = clase_seleccionada.nombre
        alumnos = alumnos.filter(inscripciones__clase=clase_seleccionada)
    
    ws.title = "Reporte CSS"
    headers = ["Folio", "Nombre", "Apellidos", "Estatus Alumno", "Centro de Seguridad", "Curso Solicitado", "Días Restantes para Pago"]
    ws.append(headers)
    
    header_fill = PatternFill(start_color="006341", end_color="006341", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
        
    for al in alumnos:
        if clase_id and clase_id != 'TODAS':
            cursos = nombre_clase_reporte
        else:
            cursos = ", ".join([ins.clase.nombre for ins in al.inscripciones.all()]) if al.inscripciones.exists() else "Ninguno asignado"
            
        dias = al.dias_restantes_pago
        
        row_data = [
            al.folio,
            al.nombre,
            f"{al.apellido_paterno} {al.apellido_materno or ''}".strip(),
            al.get_estatus_inscripcion_display(),
            "CSS Orizaba",
            cursos,
            str(dias)
        ]
        ws.append(row_data)
        
        curr_row = ws.max_row
        status_cell = ws.cell(row=curr_row, column=4)
        days_cell = ws.cell(row=curr_row, column=7)
        
        if al.estatus_inscripcion == 'PREINSCRITO':
            if dias == "VENCIDO" or dias == 0:
                days_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                days_cell.font = Font(color="9C0006", bold=True)
                days_cell.value = "Fin del Tiempo / Baja"
                status_cell.value = "BAJA"
            elif dias == 1:
                days_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                days_cell.font = Font(color="9C6500", bold=True)
                days_cell.value = "1 Día Restante"
            elif dias in [2, 3]:
                days_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                days_cell.font = Font(color="006100", bold=True)
                days_cell.value = f"{dias} Días Restantes"
        else:
            days_cell.value = "Liquidado"
            days_cell.font = Font(color="7F7F7F", italic=True)

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    nombre_archivo_limpio = "".join(c for c in nombre_clase_reporte if c.isalnum() or c in (' ', '_', '-')).rstrip()
    
    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f"attachment; filename=Reporte_{nombre_archivo_limpio.replace(' ', '_')}_{timezone.now().strftime('%Y%m%d')}.xlsx"
    wb.save(response)
    return response


# =========================================================================
# INTERFAZ API Y MÓDULOS DE DOCENTES / JEFATURA
# =========================================================================
@csrf_exempt
def api_preinscribir_alumno(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método inválido'}, status=405)
    TOKEN_SECRETO = "CSS_ORIZABA_SECRET_2026"
    auth_header = request.headers.get('Authorization')
    if not auth_header or auth_header != f"Bearer {TOKEN_SECRETO}":
        return JsonResponse({'error': 'No autorizado'}, status=401)
    try:
        data = json.loads(request.body)
        alumno = Alumno.objects.create(
            folio=data.get('folio'), curp=data.get('curp'), nombre=data.get('nombre'),
            apellido_paterno=data.get('apellido_paterno'), apellido_materno=data.get('apellido_materno', ''),
            fecha_nacimiento=data.get('fecha_nacimiento'), sexo=data.get('sexo'), telefono=data.get('telefono'),
            correo=data.get('correo', ''), direccion=data.get('direccion'), es_derechohabiente=data.get('es_derechohabiente', False),
            nss=data.get('nss', ''), agregado_medico=data.get('agregado_medico', ''), estatus_inscripcion='PREINSCRITO'
        )
        return JsonResponse({'mensaje': 'Preinscripción exitosa', 'folio': alumno.folio}, status=201)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
def panel_docente(request):
    if request.user.rol != 'DOCENTE' and not request.user.is_superuser:
        return redirect('dashboard_router')
    mis_clases = Clase.objects.filter(docente=request.user).annotate(total_alumnos=Count('alumnos_inscritos'))
    return render(request, 'authentication/panel_docente.html', {'mis_clases': mis_clases})

@login_required
def pasar_lista(request, clase_id):
    clase = get_object_or_404(Clase, id=clase_id)
    if request.user.rol != 'DOCENTE' and not request.user.is_superuser:
        return HttpResponse("Acceso no autorizado al módulo pedagógico.", status=403)

    if request.method == 'POST':
        fecha_str = request.POST.get('fecha_clase')
        if not fecha_str:
            fecha_objeto = timezone.now().date()
            fecha_str = fecha_objeto.strftime('%Y-%m-%d')
        else:
            try:
                fecha_objeto = datetime.strptime(fecha_str, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                messages.error(request, "El formato de fecha proporcionado es inválido.")
                return redirect('pasar_lista', clase_id=clase.id)

        inscripciones = Inscripcion.objects.filter(clase=clase)
        guardados = 0
        
        for inscripcion in inscripciones:
            alumno_id = inscripcion.alumno.id
            estatus = request.POST.get(f'estatus_{alumno_id}')
            observacion = request.POST.get(f'observacion_{alumno_id}', '')

            if estatus:
                Asistencia.objects.update_or_create(
                    alumno=inscripcion.alumno,
                    clase=clase,
                    fecha=fecha_objeto,
                    defaults={
                        'estatus': estatus,
                        'observaciones': observacion,
                    }
                )
                guardados += 1

        if guardados > 0:
            messages.success(request, f"¡Éxito! Se registraron {guardados} asistencias para el día {fecha_str}.")
        else:
            messages.warning(request, "No se seleccionó el estatus de asistencia para ningún alumno.")
            
        return redirect('panel_docente')

    inscripciones = Inscripcion.objects.filter(clase=clase).select_related('alumno')
    fecha_hoy = timezone.now().strftime('%Y-%m-%d')

    context = {
        'clase': clase,
        'inscripciones': inscripciones,
        'fecha_hoy': fecha_hoy,
    }
    return render(request, 'authentication/pasar_lista.html', context)

@login_required
def panel_jefatura(request):
    hoy = timezone.now()
    mes_actual = hoy.month
    año_actual = hoy.year

    meses_es = {
        1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril', 5: 'mayo', 6: 'junio',
        7: 'julio', 8: 'agosto', 9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre'
    }
    mes_nombre = meses_es.get(mes_actual, '')

    User = get_user_model()
    docentes = User.objects.filter(rol='DOCENTE')

    reporte_docentes = []
    total_clases_impartidas = 0

    for docente in docentes:
        clases_en_mes = Asistencia.objects.filter(
            clase__docente=docente,
            fecha__month=mes_actual,
            fecha__year=año_actual
        ).values('fecha', 'clase').distinct().count()
        
        total_clases_impartidas += clases_en_mes

        alumnos_impactados = Asistencia.objects.filter(
            clase__docente=docente,
            fecha__month=mes_actual,
            fecha__year=año_actual
        ).count()

        reporte_docentes.append({
            'docente': docente,
            'clases_en_mes': clases_en_mes,
            'alumnos_impactados': alumnos_impactados,
        })

    total_alumnos = Alumno.objects.count()

    total_asistieron = Asistencia.objects.filter(
        fecha__month=mes_actual,
        fecha__year=año_actual,
        estatus__iexact='ASISTENCIA'
    ).count()

    total_faltaron = Asistencia.objects.filter(
        fecha__month=mes_actual,
        fecha__year=año_actual,
        estatus__iexact='FALTA'
    ).count()

    clases_disponibles = Clase.objects.all()

    context = {
        'reporte_docentes': reporte_docentes,
        'clases_disponibles': clases_disponibles,
        'total_alumnos': total_alumnos,
        'total_clases_impartidas': total_clases_impartidas,
        'total_asistieron': total_asistieron,
        'total_faltaron': total_faltaron,
        'mes_nombre': mes_nombre,
        'anio_actual': año_actual,
    }
    return render(request, 'authentication/panel_jefatura.html', context)

def logout_view(request):
    logout(request)
    return redirect('login')