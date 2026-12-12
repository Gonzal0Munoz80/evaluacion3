from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import encargo


class RegistroUsuarioForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=150,
        required=True,
        label='Nombre',
        widget=forms.TextInput(attrs={'autocomplete': 'given-name'}),
    )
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
        min_value=1,
        max_value=3,
        error_messages={
            'min_value': 'La cantidad debe ser al menos 1 unidad.',
            'max_value': 'La cantidad máxima por encargo es 3 unidades.',
        },
    )

    def __init__(self, *args, producto=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.producto = producto

    def clean_cantidad(self):
        cantidad = self.cleaned_data['cantidad']

        if self.producto and cantidad > self.producto.stock:
            raise forms.ValidationError(
                f'Solo hay {self.producto.stock} unidades disponibles.'
            )
        return cantidad

    class Meta:
        model = encargo
        fields = ('fecha_retiro', 'cantidad')
        labels = {
            'fecha_retiro': 'Fecha de retiro',
        }
        widgets = {
            'fecha_retiro': forms.DateInput(attrs={'type': 'date'}),
        }
