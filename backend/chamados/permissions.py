from rest_framework.permissions import BasePermission


def papel(usuario) -> str:
    perfil = getattr(usuario, "perfil", None)
    return perfil.papel if perfil else "solicitante"


def eh_equipe(usuario) -> bool:
    return papel(usuario) in {"atendente", "gestor"}


class EhEquipe(BasePermission):
    message = "Apenas atendentes e gestores podem fazer isso."

    def has_permission(self, request, view):
        return eh_equipe(request.user)


class EhGestor(BasePermission):
    message = "Apenas gestores podem fazer isso."

    def has_permission(self, request, view):
        return papel(request.user) == "gestor"
