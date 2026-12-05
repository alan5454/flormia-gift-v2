from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import UsuarioAdminChangeForm, UsuarioAdminCreationForm
from .models import Contacto, Favorito, ItemPedido, Pedido, Ramo, TipoFlor, Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    form = UsuarioAdminChangeForm
    add_form = UsuarioAdminCreationForm
    ordering = ("email",)
    list_display = ("email", "username", "is_staff", "is_active", "date_joined")
    search_fields = ("email", "username")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Información personal", {"fields": ("username", "first_name", "last_name")}),
        ("Permisos", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Fechas importantes", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "username", "password1", "password2")}),
    )


@admin.register(TipoFlor)
class TipoFlorAdmin(admin.ModelAdmin):
    list_display = ("nombre", "descripcion", "orden", "activo")
    list_editable = ("orden", "activo")


@admin.register(Ramo)
class RamoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "precio", "orden", "activo")
    list_editable = ("precio", "orden", "activo")
    list_filter = ("activo",)
    filter_horizontal = ("flores",)


@admin.register(Contacto)
class ContactoAdmin(admin.ModelAdmin):
    list_display = ("direccion", "telefono", "whatsapp", "facebook", "instagram")


@admin.register(Favorito)
class FavoritoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "ramo", "creado")
    list_filter = ("ramo",)
    search_fields = ("usuario__username", "ramo__nombre")


class ItemPedidoInline(admin.TabularInline):
    model = ItemPedido
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "estado", "forma_pago", "entrega", "cantidad_total", "total", "actualizado")
    list_filter = ("estado", "forma_pago", "entrega")
    search_fields = ("usuario__username",)
    inlines = [ItemPedidoInline]


@admin.register(ItemPedido)
class ItemPedidoAdmin(admin.ModelAdmin):
    list_display = ("pedido", "ramo", "cantidad")
