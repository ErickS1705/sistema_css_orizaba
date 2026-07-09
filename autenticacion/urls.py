from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('dashboard/', views.dashboard_router, name='dashboard_router'),
    path('logout/', views.logout_view, name='logout'),

    path('administrador/', views.panel_admin, name='panel_admin'),
    path('jefatura/', views.panel_jefatura, name='panel_jefatura'),

    path('trabajo-social/', views.panel_trabajo_social, name='panel_trabajo_social'),
    path('trabajo-social/registrar-alumno/', views.registrar_alumno, name='registrar_alumno'),
    path('trabajo-social/expediente/<int:alumno_id>/', views.ver_expediente, name='ver_expediente'),
    
    path('trabajo-social/curso/alta/', views.dar_alta_clase, name='dar_alta_clase'),
    path('trabajo-social/curso/eliminar/', views.eliminar_clase, name='eliminar_clase'),
    path('trabajo-social/curso/inscribir/', views.inscribir_alumno_curso, name='inscribir_alumno_curso'),
    path('trabajo-social/pagos-validados/', views.pagos_validados, name='pagos_validados'),
    
    # Modificación para recibir variables de pago por POST
    path('trabajo-social/confirmar-pago/<int:alumno_id>/', views.confirmar_pago_alumno, name='confirmar_pago_alumno'),

    # NUEVA RUTA DE EXPORTACIÓN A EXCEL
    path('reportes/exportar-excel/', views.exportar_alumnos_excel, name='exportar_alumnos_excel'),

    path('docente/', views.panel_docente, name='panel_docente'),
    path('docente/pasar-lista/<int:clase_id>/', views.pasar_lista, name='pasar_lista'),

    path('api/v1/preinscribir/', views.api_preinscribir_alumno, name='api_preinscribir_alumno'),
    
    # Ruta pública para los ciudadanos
    path('preinscripcion/', views.preinscripcion_publica, name='preinscripcion_publica'),
    
    # Rutas de control para Trabajo Social
    path('preinscripcion/aprobar/<int:alumno_id>/', views.aprobar_preinscripcion, name='aprobar_preinscripcion'),
    path('preinscripcion/rechazar/<int:alumno_id>/', views.rechazar_preinscripcion, name='rechazar_preinscripcion'),
]