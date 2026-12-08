from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("chamados", views.ChamadoViewSet, basename="chamado")
router.register("categorias", views.CategoriaViewSet)

urlpatterns = [
    path("auth/login/", views.Login.as_view()),
    path("auth/eu/", views.eu),
    path("atendentes/", views.atendentes),
    path("dashboard/", views.dashboard),
    path("", include(router.urls)),
]
