# Flormia Gift — catálogo floral (Django)

## Local (SQLite)
    python -m venv venv
    venv\Scripts\activate          # Linux/Mac: source venv/bin/activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py cargar_datos
    python manage.py createsuperuser
    python manage.py runserver

## Render
Build Command:
    pip install -r requirements.txt && python manage.py collectstatic --no-input && python manage.py migrate && python manage.py cargar_datos && (python manage.py createsuperuser --noinput || true)
Start Command:
    gunicorn config.wsgi:application
Variables: PYTHON_VERSION=3.12.8, SECRET_KEY, DATABASE_URL (Supabase, Session pooler),
DJANGO_SUPERUSER_EMAIL (con él se inicia sesión), DJANGO_SUPERUSER_USERNAME (nombre para mostrar), DJANGO_SUPERUSER_PASSWORD.

## Usuarios
Modelo propio `catalogo.Usuario` (`AUTH_USER_MODEL`): el correo es único y obligatorio y es el identificador para
iniciar sesión en la tienda y en /admin/; el nombre (`username`) puede repetirse. Los correos se guardan en minúsculas.
Si vienes de la versión anterior (con `auth.User`), reinicia las tablas de Django en Supabase con `reiniciar_tablas_supabase.sql`
antes de desplegar (ver instrucciones en la entrega): cambiar el modelo de usuario no se puede migrar sobre una base existente.

Pantallas: / (inicio), /catalogo/ (7 ramos y 9 flores), /contacto/ (ubicación, mapa de Google Maps, Facebook, Instagram),
/cuenta/ (iniciar sesión / crear cuenta; con sesión: favoritos y pedidos). Todo se administra en /admin/ (el mapa se edita en Contacto → «mapa de Google Maps»).
