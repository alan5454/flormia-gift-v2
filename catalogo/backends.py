from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailBackend(ModelBackend):
    """Autentica con el correo electrónico, sin distinguir mayúsculas de minúsculas."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        correo = kwargs.get(UserModel.USERNAME_FIELD, username)
        if correo is None or password is None:
            return None
        try:
            user = UserModel._default_manager.get(**{f"{UserModel.USERNAME_FIELD}__iexact": str(correo).strip()})
        except UserModel.DoesNotExist:
            UserModel().set_password(password)  # mismo tiempo de respuesta exista o no el correo
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
