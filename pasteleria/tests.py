from datetime import timedelta
from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from .models import encargo, linea, producto


class RegistroUsuarioTests(TestCase):
    def test_registra_cuenta_con_correo_obligatorio_y_password_confirmado(self):
        response = self.client.post(
            reverse('registro'),
            {
                'username': 'ana',
                'first_name': 'Ana Pérez',
                'email': 'ana@example.com',
                'password1': 'UnaClaveSegura!482',
                'password2': 'UnaClaveSegura!482',
            },
        )

        self.assertRedirects(response, reverse('catalogo'))
        usuario = User.objects.get(username='ana')
        self.assertEqual(usuario.first_name, 'Ana Pérez')
        self.assertEqual(usuario.email, 'ana@example.com')
        self.assertTrue(usuario.check_password('UnaClaveSegura!482'))

    def test_rechaza_correo_duplicado_sin_distinguir_mayusculas(self):
        User.objects.create_user(
            username='ana',
            email='ana@example.com',
            password='UnaClaveSegura!482',
        )

        response = self.client.post(
            reverse('registro'),
            {
                'username': 'otra-ana',
                'first_name': 'Otra Ana',
                'email': 'ANA@example.com',
                'password1': 'OtraClaveSegura!482',
                'password2': 'OtraClaveSegura!482',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Ya existe una cuenta registrada con este correo electrónico.',
        )
        self.assertEqual(User.objects.count(), 1)

    def test_rechaza_passwords_distintas(self):
        response = self.client.post(
            reverse('registro'),
            {
                'username': 'ana',
                'first_name': 'Ana',
                'email': 'ana@example.com',
                'password1': 'UnaClaveSegura!482',
                'password2': 'OtraClaveSegura!482',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.exists())

    def test_correo_es_obligatorio(self):
        response = self.client.post(
            reverse('registro'),
            {
                'username': 'ana',
                'first_name': 'Ana',
                'email': '',
                'password1': 'UnaClaveSegura!482',
                'password2': 'UnaClaveSegura!482',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)
        self.assertFalse(User.objects.exists())

    def test_nombre_es_obligatorio(self):
        response = self.client.post(
            reverse('registro'),
            {
                'username': 'ana',
                'first_name': '',
                'email': 'ana@example.com',
                'password1': 'UnaClaveSegura!482',
                'password2': 'UnaClaveSegura!482',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('first_name', response.context['form'].errors)
        self.assertFalse(User.objects.exists())

    def test_rechaza_contrasena_que_no_cumple_validadores_django(self):
        response = self.client.post(
            reverse('registro'),
            {
                'username': 'ana',
                'first_name': 'Ana Pérez',
                'email': 'ana@example.com',
                'password1': 'password',
                'password2': 'password',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.exists())


class SesionCuentaTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='ana',
            first_name='Ana Pérez',
            email='ana@example.com',
            password='UnaClaveSegura!482',
        )

    def test_iniciar_y_cerrar_sesion_actualiza_el_menu(self):
        respuesta_anonima = self.client.get(reverse('catalogo'))
        self.assertContains(respuesta_anonima, reverse('login'))
        self.assertContains(respuesta_anonima, reverse('registro'))
        self.assertNotContains(respuesta_anonima, reverse('mis_encargos'))
        self.assertNotContains(respuesta_anonima, 'Hola, Ana Pérez')

        respuesta_ingreso = self.client.post(
            reverse('login'),
            {
                'username': 'ana',
                'password': 'UnaClaveSegura!482',
            },
            follow=True,
        )

        self.assertRedirects(respuesta_ingreso, reverse('catalogo'))
        self.assertContains(respuesta_ingreso, 'Hola, Ana Pérez')
        self.assertContains(respuesta_ingreso, 'Salir')
        self.assertContains(respuesta_ingreso, reverse('mis_encargos'))
        self.assertNotContains(respuesta_ingreso, 'Registrarse')

        respuesta_salida = self.client.post(reverse('logout'), follow=True)

        self.assertRedirects(respuesta_salida, reverse('catalogo'))
        self.assertContains(respuesta_salida, 'Entrar')
        self.assertContains(respuesta_salida, 'Registrarse')
        self.assertNotContains(respuesta_salida, 'Hola, Ana Pérez')


class MisEncargosTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='ana',
            first_name='Ana Pérez',
            email='ana@example.com',
            password='UnaClaveSegura!482',
        )
        otro_usuario = User.objects.create_user(
            username='otra',
            first_name='Otra Persona',
            email='otra@example.com',
            password='OtraClaveSegura!482',
        )
        linea_productos = linea.objects.create(nombre='Tortas')
        self.producto = producto.objects.create(
            nombre='Torta de frutilla',
            linea=linea_productos,
            descripcion='Torta fresca.',
            precio='18000.00',
            stock=3,
            porcion='8 porciones',
        )
        producto_ajeno = producto.objects.create(
            nombre='Torta de chocolate',
            linea=linea_productos,
            descripcion='Torta de chocolate.',
            precio='22000.00',
            stock=2,
            porcion='8 porciones',
        )
        self.fecha_retiro = timezone.localdate() + timedelta(days=2)
        self.antiguo = encargo.objects.create(
            usuario=self.usuario,
            nombre=self.usuario.get_full_name(),
            correo=self.usuario.email,
            fecha_retiro=self.fecha_retiro,
            producto=self.producto,
            cantidad=1,
            precio_unitario='15000.00',
        )
        self.reciente = encargo.objects.create(
            usuario=self.usuario,
            nombre=self.usuario.get_full_name(),
            correo=self.usuario.email,
            fecha_retiro=self.fecha_retiro,
            producto=self.producto,
            cantidad=2,
            precio_unitario='18000.00',
        )
        self.ajeno = encargo.objects.create(
            usuario=otro_usuario,
            nombre=otro_usuario.get_full_name(),
            correo=otro_usuario.email,
            fecha_retiro=self.fecha_retiro,
            producto=producto_ajeno,
            cantidad=1,
            precio_unitario='22000.00',
        )
        ahora = timezone.now()
        encargo.objects.filter(pk=self.antiguo.pk).update(
            creado=ahora - timedelta(days=2)
        )
        encargo.objects.filter(pk=self.reciente.pk).update(
            creado=ahora - timedelta(days=1)
        )
        encargo.objects.filter(pk=self.ajeno.pk).update(
            creado=ahora,
        )

    def test_lista_solo_encargos_propios_del_mas_reciente_al_antiguo(self):
        self.client.force_login(self.usuario)

        response = self.client.get(reverse('mis_encargos'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['encargos']),
            [self.reciente, self.antiguo],
        )
        self.assertContains(response, str(self.reciente.codigo))
        self.assertContains(response, self.producto.nombre)
        self.assertContains(response, '<td>2</td>', html=True)
        self.assertContains(
            response,
            self.fecha_retiro.strftime('%d/%m/%Y'),
        )
        self.assertContains(response, 'CLP $36.000')
        self.assertContains(response, 'CLP $15.000')
        self.assertNotContains(response, str(self.ajeno.codigo))
        self.assertNotContains(response, 'Torta de chocolate')

    def test_mis_encargos_requiere_iniciar_sesion(self):
        response = self.client.get(reverse('mis_encargos'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(urlparse(response.url).path, reverse('login'))
        self.assertEqual(
            parse_qs(urlparse(response.url).query).get('next'),
            [reverse('mis_encargos')],
        )


class ApiCatalogoPublicaTests(APITestCase):
    def setUp(self):
        self.linea_tortas = linea.objects.create(nombre='Tortas')
        self.linea_kuchenes = linea.objects.create(nombre='Kuchenes')
        self.disponible = producto.objects.create(
            nombre='Torta de frutilla',
            linea=self.linea_tortas,
            descripcion='Torta de frutilla fresca.',
            precio='18000.00',
            stock=3,
            porcion='8 porciones',
            imagen='productos/torta-frutilla.jpg',
        )
        self.agotado = producto.objects.create(
            nombre='Torta agotada',
            linea=self.linea_tortas,
            descripcion='Sin stock.',
            precio='16000.00',
            stock=0,
            porcion='8 porciones',
        )
        self.oculto = producto.objects.create(
            nombre='Torta oculta',
            linea=self.linea_tortas,
            descripcion='No publicada.',
            precio='14000.00',
            stock=2,
            porcion='6 porciones',
            visible_en_catalogo=False,
        )
        self.otro_producto = producto.objects.create(
            nombre='Kuchen de manzana',
            linea=self.linea_kuchenes,
            descripcion='Kuchen casero.',
            precio='12000.00',
            stock=2,
            porcion='6 porciones',
        )

    def test_lineas_se_consultan_sin_autenticacion(self):
        response = self.client.get(reverse('linea-list'))

        self.assertEqual(response.status_code, 200)
        nombres_lineas = {item['nombre'] for item in response.data}
        self.assertTrue({'Tortas', 'Kuchenes'}.issubset(nombres_lineas))

    def test_productos_disponibles_exponen_campos_y_url_completa_de_imagen(self):
        response = self.client.get(reverse('producto-list'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        torta = next(
            item for item in response.data
            if item['id'] == self.disponible.pk
        )
        self.assertEqual(torta['linea'], 'Tortas')
        self.assertEqual(torta['precio'], '18000.00')
        self.assertEqual(torta['stock'], 3)
        self.assertFalse(torta['agotado'])
        self.assertEqual(
            torta['imagen'],
            'http://testserver/media/productos/torta-frutilla.jpg',
        )
        self.assertNotIn(
            self.agotado.pk,
            [item['id'] for item in response.data],
        )
        self.assertNotIn(
            self.oculto.pk,
            [item['id'] for item in response.data],
        )

    def test_productos_se_filtran_por_linea_y_nombre_a_la_vez(self):
        response = self.client.get(
            reverse('producto-list'),
            {'linea': self.linea_tortas.pk, 'buscar': 'FRUTILLA'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item['id'] for item in response.data],
            [self.disponible.pk],
        )

    def test_detalle_solo_devuelve_producto_visible_con_stock(self):
        response = self.client.get(
            reverse('producto-detail', args=[self.disponible.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['linea'], 'Tortas')

        for producto_no_disponible in (
            self.agotado,
            self.oculto,
        ):
            with self.subTest(producto=producto_no_disponible.nombre):
                response = self.client.get(
                    reverse(
                        'producto-detail',
                        args=[producto_no_disponible.pk],
                    )
                )
                self.assertEqual(response.status_code, 404)

        response = self.client.get(
            reverse('producto-detail', args=[9999])
        )
        self.assertEqual(response.status_code, 404)

    def test_rutas_publicas_rechazan_metodos_de_escritura_sin_token(self):
        rutas = (
            (reverse('linea-list'), 'post'),
            (reverse('linea-list'), 'delete'),
            (reverse('linea-detail', args=[self.linea_tortas.pk]), 'delete'),
            (reverse('producto-list'), 'post'),
            (reverse('producto-list'), 'delete'),
            (reverse('producto-detail', args=[self.disponible.pk]), 'put'),
            (reverse('producto-detail', args=[self.disponible.pk]), 'delete'),
        )

        for url, metodo in rutas:
            with self.subTest(url=url, metodo=metodo):
                response = getattr(self.client, metodo)(
                    url,
                    {},
                    format='json',
                )
                self.assertEqual(response.status_code, 405)


class ApiPrivadaTests(APITestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='ana',
            first_name='Ana Pérez',
            email='ana@example.com',
            password='UnaClaveSegura!482',
        )
        self.otro_usuario = User.objects.create_user(
            username='otra',
            first_name='Otra Persona',
            email='otra@example.com',
            password='OtraClaveSegura!482',
        )
        self.staff = User.objects.create_user(
            username='staff',
            first_name='Personal',
            email='staff@example.com',
            password='StaffClave!482',
            is_staff=True,
        )
        self.linea = linea.objects.create(nombre='Tortas')
        self.disponible = producto.objects.create(
            nombre='Torta de frutilla',
            linea=self.linea,
            descripcion='Torta fresca.',
            precio='18000.00',
            stock=3,
            porcion='8 porciones',
        )
        self.agotado = producto.objects.create(
            nombre='Torta agotada',
            linea=self.linea,
            descripcion='Sin stock.',
            precio='16000.00',
            stock=0,
            porcion='8 porciones',
        )
        self.oculto = producto.objects.create(
            nombre='Torta oculta',
            linea=self.linea,
            descripcion='No publicada.',
            precio='14000.00',
            stock=2,
            porcion='6 porciones',
            visible_en_catalogo=False,
        )

    def obtener_token(self, usuario=None, password='UnaClaveSegura!482'):
        usuario = usuario or self.usuario
        response = self.client.post(
            reverse('token_obtain_pair'),
            {'username': usuario.username, 'password': password},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )
        return response.data

    def crear_encargo(self, usuario, producto_actual=None):
        return encargo.objects.create(
            usuario=usuario,
            nombre=usuario.get_full_name(),
            correo=usuario.email,
            producto=producto_actual or self.disponible,
            cantidad=1,
            fecha_retiro=timezone.localdate() + timedelta(days=1),
            precio_unitario=(producto_actual or self.disponible).precio,
        )

    def test_token_de_acceso_dura_30_minutos_y_se_puede_renovar(self):
        tokens = self.obtener_token()

        access_token = AccessToken(tokens['access'])
        self.assertEqual(access_token['exp'] - access_token['iat'], 1800)

        response = self.client.post(
            reverse('token_refresh'),
            {'refresh': tokens['refresh']},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)

    def test_rutas_privadas_rechazan_sin_token_o_con_token_vencido(self):
        encargo_propio = self.crear_encargo(self.usuario)
        response = self.client.get(reverse('encargo-list'))
        self.assertEqual(response.status_code, 401)

        response = self.client.get(
            reverse('encargo-detail', args=[encargo_propio.pk])
        )
        self.assertEqual(response.status_code, 401)

        response = self.client.post(
            reverse('encargo-list'),
            {},
            format='json',
        )
        self.assertEqual(response.status_code, 401)

        expired_token = AccessToken.for_user(self.usuario)
        expired_token.set_exp(lifetime=timedelta(seconds=-1))
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {expired_token}',
        )

        response = self.client.get(reverse('encargo-list'))
        self.assertEqual(response.status_code, 401)
        response = self.client.get(
            reverse('encargo-detail', args=[encargo_propio.pk])
        )
        self.assertEqual(response.status_code, 401)

    def test_encargos_listados_y_detallados_solo_pertenecen_al_usuario(self):
        propio = self.crear_encargo(self.usuario)
        ajeno = self.crear_encargo(self.otro_usuario)
        self.obtener_token()

        response_lista = self.client.get(reverse('encargo-list'))
        self.assertEqual(response_lista.status_code, 200)
        self.assertEqual(
            [item['id'] for item in response_lista.data],
            [propio.pk],
        )

        response_propio = self.client.get(
            reverse('encargo-detail', args=[propio.pk])
        )
        self.assertEqual(response_propio.status_code, 200)

        response_ajeno = self.client.get(
            reverse('encargo-detail', args=[ajeno.pk])
        )
        self.assertEqual(response_ajeno.status_code, 404)

    def test_api_crea_encargo_desde_token_y_descuenta_stock(self):
        self.obtener_token()
        response = self.client.post(
            reverse('encargo-list'),
            {
                'producto': self.disponible.pk,
                'cantidad': 2,
                'fecha_retiro': (
                    timezone.localdate() + timedelta(days=1)
                ).isoformat(),
                'usuario': self.otro_usuario.pk,
                'nombre': 'Nombre falsificado',
                'correo': 'falso@example.com',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        nuevo_encargo = encargo.objects.get(codigo=response.data['codigo'])
        self.assertEqual(nuevo_encargo.usuario, self.usuario)
        self.assertEqual(nuevo_encargo.nombre, self.usuario.get_full_name())
        self.assertEqual(nuevo_encargo.correo, self.usuario.email)
        self.assertEqual(response.data['total'], '36000.00')
        self.disponible.refresh_from_db()
        self.assertEqual(self.disponible.stock, 1)

    def test_api_rechaza_encargos_fuera_de_reglas_con_400(self):
        self.obtener_token()
        fecha_futura = (
            timezone.localdate() + timedelta(days=1)
        ).isoformat()
        url_encargos = reverse('encargo-list')

        response = self.client.post(
            url_encargos,
            {
                'producto': self.disponible.pk,
                'cantidad': 4,
                'fecha_retiro': fecha_futura,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(
            'La cantidad máxima por encargo es 3 unidades.',
            response.data['cantidad'][0],
        )

        response = self.client.post(
            url_encargos,
            {
                'producto': self.disponible.pk,
                'cantidad': 0,
                'fecha_retiro': fecha_futura,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('La cantidad debe ser al menos 1 unidad.', response.data['cantidad'][0])

        self.disponible.stock = 2
        self.disponible.save(update_fields=['stock'])
        response = self.client.post(
            url_encargos,
            {
                'producto': self.disponible.pk,
                'cantidad': 3,
                'fecha_retiro': fecha_futura,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('Solo hay 2 unidades disponibles.', response.data['cantidad'][0])

        response = self.client.post(
            url_encargos,
            {
                'producto': self.disponible.pk,
                'cantidad': 1,
                'fecha_retiro': (
                    timezone.localdate() - timedelta(days=1)
                ).isoformat(),
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(
            'La fecha de retiro no puede ser anterior a hoy.',
            response.data['fecha_retiro'][0],
        )

        for producto_no_disponible in (self.agotado, self.oculto):
            with self.subTest(producto=producto_no_disponible.nombre):
                response = self.client.post(
                    url_encargos,
                    {
                        'producto': producto_no_disponible.pk,
                        'cantidad': 1,
                        'fecha_retiro': fecha_futura,
                    },
                    format='json',
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.data['producto'][0],
                    'El producto no está disponible.',
                )

        self.assertFalse(encargo.objects.exists())

    def test_api_no_permite_modificar_ni_eliminar_encargos(self):
        encargo_propio = self.crear_encargo(self.usuario)
        self.obtener_token()
        url = reverse('encargo-detail', args=[encargo_propio.pk])

        respuesta_patch = self.client.patch(
            url,
            {'cantidad': 2},
            format='json',
        )
        self.assertEqual(respuesta_patch.status_code, 405)

        respuesta_put = self.client.put(
            url,
            {'cantidad': 2},
            format='json',
        )
        self.assertEqual(respuesta_put.status_code, 405)

        respuesta_delete = self.client.delete(url)
        self.assertEqual(respuesta_delete.status_code, 405)

        respuesta_delete_lista = self.client.delete(reverse('encargo-list'))
        self.assertEqual(respuesta_delete_lista.status_code, 405)
        encargo_propio.refresh_from_db()
        self.assertEqual(encargo_propio.cantidad, 1)

    def test_patch_producto_solo_permite_staff_con_jwt(self):
        url = reverse('producto-detail', args=[self.disponible.pk])
        url_producto_oculto = reverse(
            'producto-detail',
            args=[self.oculto.pk],
        )
        response_sin_token = self.client.patch(
            url,
            {'stock': 8},
            format='json',
        )
        self.assertEqual(response_sin_token.status_code, 401)

        self.obtener_token()
        response_usuario = self.client.patch(
            url,
            {'stock': 8},
            format='json',
        )
        self.assertEqual(response_usuario.status_code, 403)

        self.obtener_token(self.staff, password='StaffClave!482')
        response_lista_staff = self.client.get(reverse('producto-list'))
        self.assertEqual(response_lista_staff.status_code, 200)
        ids_staff = {item['id'] for item in response_lista_staff.data}
        self.assertIn(self.disponible.pk, ids_staff)
        self.assertIn(self.agotado.pk, ids_staff)
        self.assertIn(self.oculto.pk, ids_staff)

        response_detalle_oculto_staff = self.client.get(url_producto_oculto)
        self.assertEqual(response_detalle_oculto_staff.status_code, 200)
        self.assertEqual(
            response_detalle_oculto_staff.data['id'],
            self.oculto.pk,
        )

        response_staff = self.client.patch(
            url_producto_oculto,
            {
                'precio': '24000.00',
                'stock': 5,
                'visible_en_catalogo': True,
            },
            format='json',
        )

        self.assertEqual(response_staff.status_code, 200)
        self.oculto.refresh_from_db()
        self.assertEqual(self.oculto.precio, 24000)
        self.assertEqual(self.oculto.stock, 5)
        self.assertTrue(self.oculto.visible_en_catalogo)

    def test_usuario_normal_solo_ve_productos_disponibles_en_la_api(self):
        response_publico = self.client.get(reverse('producto-list'))
        self.assertEqual(response_publico.status_code, 200)
        ids_publicos = {item['id'] for item in response_publico.data}
        self.assertEqual(ids_publicos, {self.disponible.pk})

        self.obtener_token()
        response_usuario = self.client.get(reverse('producto-list'))
        self.assertEqual(response_usuario.status_code, 200)
        ids_usuario = {item['id'] for item in response_usuario.data}
        self.assertEqual(ids_usuario, {self.disponible.pk})


class CatalogoTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username='comprador',
            first_name='Ana Pérez',
            email='ana@example.com',
            password='UnaClaveSegura!482',
        )
        self.linea = linea.objects.create(nombre='Tortas')
        self.disponible = producto.objects.create(
            nombre='Torta de frutilla',
            linea=self.linea,
            descripcion='Bizcocho con crema y frutillas frescas.',
            precio='18000.00',
            stock=3,
            porcion='8 porciones',
        )
        self.agotado = producto.objects.create(
            nombre='Torta de chocolate',
            linea=self.linea,
            descripcion='Bizcocho de chocolate con ganache.',
            precio='20000.00',
            stock=0,
            porcion='10 porciones',
        )

    def iniciar_sesion(self):
        self.client.force_login(self.usuario)

    def test_catalogo_muestra_productos(self):
        response = self.client.get(reverse('catalogo'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.disponible.nombre)
        self.assertNotContains(response, self.agotado.nombre)
        self.assertContains(response, 'CLP $18.000')
        self.assertContains(
            response,
            reverse('crear_encargo', args=[self.disponible.pk]),
        )
        self.assertContains(response, 'css/catalogo.css')
        self.assertContains(response, 'Tortas')

    def test_catalogo_no_muestra_productos_ocultos(self):
        oculto = producto.objects.create(
            nombre='Pastel oculto',
            linea=self.linea,
            descripcion='No aparece en el catálogo.',
            precio='12000.00',
            stock=2,
            porcion='4 porciones',
            visible_en_catalogo=False,
        )

        response = self.client.get(reverse('catalogo'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, oculto.nombre)

    def test_catalogo_busca_por_nombre_y_filtra_por_linea(self):
        otra_linea = linea.objects.create(nombre='Kuchenes')
        otro_producto = producto.objects.create(
            nombre='Kuchen de manzana',
            linea=otra_linea,
            descripcion='Kuchen casero de manzana.',
            precio='15000.00',
            stock=2,
            porcion='6 porciones',
        )

        response = self.client.get(
            reverse('catalogo'),
            {'q': 'Kuchen', 'linea': otra_linea.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, otro_producto.nombre)
        self.assertNotContains(response, self.disponible.nombre)

    def test_detalle_de_producto_disponible(self):
        response = self.client.get(
            reverse('detalle_producto', args=[self.disponible.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.disponible.nombre)
        self.assertContains(response, 'CLP $18.000')
        self.assertContains(response, 'site-footer')

    def test_producto_disponible_abre_formulario_de_encargo(self):
        self.iniciar_sesion()
        response = self.client.get(
            reverse('crear_encargo', args=[self.disponible.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Encargar Torta de frutilla')
        self.assertEqual(
            list(response.context['form'].fields),
            ['fecha_retiro', 'cantidad'],
        )
        self.assertNotContains(response, 'name="nombre"')
        self.assertNotContains(response, 'name="correo"')
        self.assertNotContains(response, 'name="telefono"')

    def test_encargar_requiere_sesion_y_retorna_al_producto_tras_ingresar(self):
        url_encargo = reverse('crear_encargo', args=[self.disponible.pk])

        respuesta_anonima = self.client.get(url_encargo)
        self.assertEqual(respuesta_anonima.status_code, 302)
        self.assertEqual(urlparse(respuesta_anonima.url).path, reverse('login'))
        self.assertEqual(
            parse_qs(urlparse(respuesta_anonima.url).query).get('next'),
            [url_encargo],
        )

        respuesta_post_anonimo = self.client.post(
            url_encargo,
            {
                'fecha_retiro': (
                    timezone.localdate() + timedelta(days=1)
                ).isoformat(),
                'cantidad': 1,
            },
        )
        self.assertEqual(respuesta_post_anonimo.status_code, 302)
        self.assertEqual(
            parse_qs(urlparse(respuesta_post_anonimo.url).query).get('next'),
            [url_encargo],
        )
        self.assertFalse(encargo.objects.exists())
        self.disponible.refresh_from_db()
        self.assertEqual(self.disponible.stock, 3)

        respuesta_ingreso = self.client.post(
            reverse('login'),
            {
                'username': 'comprador',
                'password': 'UnaClaveSegura!482',
                'next': url_encargo,
            },
        )

        self.assertRedirects(
            respuesta_ingreso,
            url_encargo,
            fetch_redirect_response=False,
        )
        self.assertEqual(self.client.get(url_encargo).status_code, 200)

    def test_formulario_crea_encargo_para_producto(self):
        self.iniciar_sesion()
        fecha_retiro = timezone.localdate() + timedelta(days=1)
        respuesta_post = self.client.post(
            reverse('crear_encargo', args=[self.disponible.pk]),
            {
                'fecha_retiro': fecha_retiro.isoformat(),
                'cantidad': 2,
            },
        )

        self.assertEqual(respuesta_post.status_code, 302)
        nuevo_encargo = encargo.objects.get(
            usuario=self.usuario,
            producto=self.disponible,
        )
        self.assertEqual(nuevo_encargo.nombre, self.usuario.get_full_name())
        self.assertEqual(nuevo_encargo.correo, self.usuario.email)
        self.assertEqual(nuevo_encargo.telefono, '')
        self.assertRedirects(
            respuesta_post,
            reverse(
                'comprobante_encargo',
                args=[nuevo_encargo.codigo],
            ),
            fetch_redirect_response=False,
        )
        response = self.client.get(respuesta_post['Location'])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Comprobante de encargo')
        self.assertContains(response, str(nuevo_encargo.codigo))
        self.assertContains(response, '<dd>2</dd>', html=True)
        self.assertContains(response, 'CLP $36.000')
        self.assertContains(response, fecha_retiro.strftime('%d/%m/%Y'))
        self.assertEqual(nuevo_encargo.fecha_retiro, fecha_retiro)
        self.assertEqual(nuevo_encargo.total, 36000)
        self.disponible.refresh_from_db()
        self.assertEqual(self.disponible.stock, 1)

        self.client.get(respuesta_post['Location'])
        self.assertEqual(encargo.objects.count(), 1)

    def test_comprobante_de_otro_usuario_responde_404(self):
        otro_usuario = User.objects.create_user(
            username='otra-persona',
            first_name='Otra Persona',
            email='otra@example.com',
            password='OtraClaveSegura!482',
        )
        encargo_ajeno = encargo.objects.create(
            usuario=otro_usuario,
            nombre=otro_usuario.get_full_name(),
            correo=otro_usuario.email,
            producto=self.disponible,
            fecha_retiro=timezone.localdate() + timedelta(days=1),
            cantidad=1,
            precio_unitario=self.disponible.precio,
        )
        self.iniciar_sesion()

        response = self.client.get(
            reverse('comprobante_encargo', args=[encargo_ajeno.codigo])
        )

        self.assertEqual(response.status_code, 404)

    def test_comprobante_requiere_iniciar_sesion(self):
        encargo_propio = encargo.objects.create(
            usuario=self.usuario,
            nombre=self.usuario.get_full_name(),
            correo=self.usuario.email,
            producto=self.disponible,
            fecha_retiro=timezone.localdate() + timedelta(days=1),
            cantidad=1,
            precio_unitario=self.disponible.precio,
        )

        response = self.client.get(
            reverse('comprobante_encargo', args=[encargo_propio.codigo])
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(urlparse(response.url).path, reverse('login'))

    def test_formulario_muestra_stock_disponible_si_cantidad_se_excede(self):
        self.iniciar_sesion()
        self.disponible.stock = 2
        self.disponible.save(update_fields=['stock'])
        response = self.client.post(
            reverse('crear_encargo', args=[self.disponible.pk]),
            {
                'fecha_retiro': (
                    timezone.localdate() + timedelta(days=1)
                ).isoformat(),
                'cantidad': 3,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Solo hay 2 unidades disponibles.')
        self.assertFalse(encargo.objects.exists())

    def test_formulario_rechaza_mas_de_tres_aunque_haya_stock(self):
        self.iniciar_sesion()
        self.disponible.stock = 5
        self.disponible.save(update_fields=['stock'])

        response = self.client.post(
            reverse('crear_encargo', args=[self.disponible.pk]),
            {
                'fecha_retiro': (
                    timezone.localdate() + timedelta(days=1)
                ).isoformat(),
                'cantidad': 4,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'La cantidad máxima por encargo es 3 unidades.',
        )
        self.assertFalse(encargo.objects.exists())
        self.disponible.refresh_from_db()
        self.assertEqual(self.disponible.stock, 5)

    def test_modelo_rechaza_mas_de_tres_unidades(self):
        encargo_invalido = encargo(
            usuario=self.usuario,
            nombre=self.usuario.get_full_name(),
            correo=self.usuario.email,
            fecha_retiro=timezone.localdate() + timedelta(days=1),
            producto=self.disponible,
            cantidad=4,
        )

        with self.assertRaises(ValidationError) as error:
            encargo_invalido.full_clean()

        self.assertIn(
            'La cantidad máxima por encargo es 3 unidades.',
            error.exception.message_dict['cantidad'],
        )

    def test_encargo_agota_stock_y_bloquea_nuevos_pedidos(self):
        self.iniciar_sesion()
        response = self.client.post(
            reverse('crear_encargo', args=[self.disponible.pk]),
            {
                'fecha_retiro': (
                    timezone.localdate() + timedelta(days=1)
                ).isoformat(),
                'cantidad': 3,
            },
        )

        self.assertEqual(response.status_code, 302)
        self.disponible.refresh_from_db()
        self.assertEqual(self.disponible.stock, 0)
        self.assertEqual(encargo.objects.count(), 1)
        respuesta_sin_stock = self.client.get(
            reverse('crear_encargo', args=[self.disponible.pk]),
            follow=True,
        )
        self.assertEqual(respuesta_sin_stock.status_code, 404)

    def test_producto_agotado_no_puede_encargarse(self):
        self.iniciar_sesion()
        response = self.client.get(
            reverse('crear_encargo', args=[self.agotado.pk]),
            follow=True,
        )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(encargo.objects.exists())

    def test_fecha_de_retiro_es_obligatoria(self):
        self.iniciar_sesion()
        response = self.client.post(
            reverse('crear_encargo', args=[self.disponible.pk]),
            {},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Fecha de retiro')
        self.assertFalse(encargo.objects.exists())

    def test_detalle_de_producto_agotado_muestra_404(self):
        response = self.client.get(
            reverse('detalle_producto', args=[self.agotado.pk])
        )

        self.assertEqual(response.status_code, 404)
        self.assertContains(
            response,
            'Este pastel no está disponible',
            status_code=404,
        )

    def test_detalle_de_producto_oculto_muestra_404(self):
        self.disponible.visible_en_catalogo = False
        self.disponible.save(update_fields=['visible_en_catalogo'])

        response = self.client.get(
            reverse('detalle_producto', args=[self.disponible.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_formulario_valida_que_fecha_retiro_no_sea_pasada(self):
        self.iniciar_sesion()
        response = self.client.post(
            reverse('crear_encargo', args=[self.disponible.pk]),
            {
                'fecha_retiro': (
                    timezone.localdate() - timedelta(days=1)
                ).isoformat(),
                'cantidad': 1,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'La fecha de retiro no puede ser anterior a hoy.')
        self.assertFalse(encargo.objects.exists())

    def test_producto_inexistente_muestra_error_404(self):
        response = self.client.get(reverse('detalle_producto', args=[9999]))

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'Volver al catálogo', status_code=404)
