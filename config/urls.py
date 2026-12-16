"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.conf.urls.static import static
from django.urls import include, path, re_path
from django.views.static import serve

from pasteleria import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('pasteleria.api_urls')),
    path(
        'cuenta/entrar/',
        auth_views.LoginView.as_view(
            template_name='pasteleria/ingresar.html',
            next_page='catalogo',
        ),
        name='login',
    ),
    path(
        'cuenta/salir/',
        auth_views.LogoutView.as_view(next_page='catalogo'),
        name='logout',
    ),
    path('cuenta/crear/', views.registro, name='registro'),
    path('cuenta/encargos/', views.mis_encargos, name='mis_encargos'),
    path('', views.catalogo, name='catalogo'),
    path(
        'pastel/<int:producto_id>/',
        views.detalle_producto,
        name='detalle_producto',
    ),
    path(
        'encargar/<int:producto_id>/',
        views.crear_encargo,
        name='crear_encargo',
    ),
    path(
        'comprobante/<uuid:codigo>/',
        views.comprobante_encargo,
        name='comprobante_encargo',
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns += [
        re_path(
            r'^media/(?P<path>.*)$',
            serve,
            {'document_root': settings.MEDIA_ROOT},
        ),
    ]
