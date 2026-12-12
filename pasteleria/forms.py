from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import encargo


class RegistroUsuarioForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        label='Correo electrónico',
        widget=forms.EmailInput(attrs={'autocomplete': 'email'}),
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'email')
        labels = {
            'username': 'Nombre de usuario',
            'first_name': 'Nombre',
        }
        widgets = {
            'username': forms.TextInput(attrs={'autocomplete': 'username'}),
            'first_name': forms.TextInput(attrs={'autocomplete': 'given-name'}),
        }

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'Ya existe una cuenta registrada con este correo electrónico.'
            )
        return email


class EncargoForm(forms.ModelForm):
    cantidad = forms.IntegerField(
        initial=1,
        label='Cantidad de unidades',
    )

    def __init__(self, *args, producto=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.producto = producto

    def clean_cantidad(self):
        cantidad = self.cleaned_data['cantidad']

        if cantidad < 1:
            raise forms.ValidationError(
                'La cantidad debe ser al menos 1 unidad.'
            )
        if self.producto and cantidad > self.producto.stock:
            raise forms.ValidationError(
                f'Solo hay {self.producto.stock} unidades disponibles.'
            )
        return cantidad

    class Meta:
        model = encargo
        fields = ('nombre', 'correo', 'telefono', 'fecha_retiro', 'cantidad')
        labels = {
            'nombre': 'Tu nombre',
            'correo': 'Correo electrónico',
            'telefono': 'Teléfono',
            'fecha_retiro': 'Fecha de retiro',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={'autocomplete': 'name'}),
            'correo': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'telefono': forms.TextInput(
                attrs={'type': 'tel', 'autocomplete': 'tel'}
            ),
            'fecha_retiro': forms.DateInput(attrs={'type': 'date'}),
        }
