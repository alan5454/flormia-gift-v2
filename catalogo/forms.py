from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm, UserChangeForm

Usuario = get_user_model()


class RegistroForm(BaseUserCreationForm):
    """Registro: Nombre (puede repetirse), correo (único) y contraseña."""

    error_messages = {**BaseUserCreationForm.error_messages, "password_mismatch": "Las contraseñas no coinciden."}

    class Meta(BaseUserCreationForm.Meta):
        model = Usuario
        fields = ("username", "email")
        labels = {"username": "Nombre", "email": "Correo electrónico"}
        field_classes = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"autocomplete": "name"})
        self.fields["email"].widget.attrs.update({"autocomplete": "email"})
        self.fields["password1"].label = "Contraseña"
        self.fields["password2"].label = "Confirmar contraseña"
        self.fields["password2"].help_text = ""
        self.fields["password2"].error_messages["required"] = "Confirma tu contraseña."

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


class LoginForm(AuthenticationForm):
    """Inicio de sesión con correo electrónico y contraseña."""
    error_messages = {
        "invalid_login": "El correo electrónico o la contraseña son incorrectos.",
        "inactive": "Esta cuenta está desactivada.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Correo electrónico"
        self.fields["username"].widget = forms.EmailInput(attrs={"autocomplete": "email"})
        self.fields["username"].error_messages["required"] = "Escribe tu correo electrónico."
        self.fields["password"].label = "Contraseña"
        self.fields["password"].error_messages["required"] = "Escribe tu contraseña."

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


# --- Formularios del panel /admin/ (los de Django apuntan a auth.User) ---
class UsuarioAdminCreationForm(BaseUserCreationForm):
    class Meta(BaseUserCreationForm.Meta):
        model = Usuario
        fields = ("email", "username")
        field_classes = {}

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


class UsuarioAdminChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Usuario
        fields = "__all__"
        field_classes = {}

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()
