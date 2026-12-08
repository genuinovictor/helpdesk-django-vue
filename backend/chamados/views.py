from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import Categoria, Chamado, HistoricoStatus, Interacao
from .permissions import EhEquipe, eh_equipe
from .serializers import (
    AtribuicaoSerializer, CategoriaSerializer, ChamadoDetalheSerializer, ChamadoListaSerializer,
    InteracaoSerializer, TransicaoSerializer, UsuarioResumoSerializer,
)

Usuario = get_user_model()


class Login(ObtainAuthToken):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        resposta = super().post(request, *args, **kwargs)
        usuario = Usuario.objects.get(auth_token__key=resposta.data["token"])
        return Response({"token": resposta.data["token"], "usuario": UsuarioResumoSerializer(usuario).data})


@api_view(["GET"])
def eu(request):
    return Response(UsuarioResumoSerializer(request.user).data)


@api_view(["GET"])
@permission_classes([EhEquipe])
def atendentes(request):
    qs = Usuario.objects.filter(perfil__papel__in=["atendente", "gestor"]).select_related("perfil")
    return Response(UsuarioResumoSerializer(qs, many=True).data)


class CategoriaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer
    pagination_class = None


class ChamadoViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    """Chamados. Solicitantes veem só os próprios; a equipe vê todos.
    Status e responsável só mudam pelas ações dedicadas, que validam as regras e registram histórico."""

    def get_serializer_class(self):
        return ChamadoListaSerializer if self.action == "list" else ChamadoDetalheSerializer

    def get_queryset(self):
        qs = Chamado.objects.select_related("categoria", "solicitante__perfil", "responsavel__perfil")
        if not eh_equipe(self.request.user):
            qs = qs.filter(solicitante=self.request.user)
        p = self.request.query_params
        if p.get("status"):
            qs = qs.filter(status__in=p["status"].split(","))
        if p.get("prioridade"):
            qs = qs.filter(prioridade=p["prioridade"])
        if p.get("categoria"):
            qs = qs.filter(categoria_id=p["categoria"])
        if p.get("meus") == "1":
            qs = qs.filter(responsavel=self.request.user)
        if p.get("sla") == "estourado":
            qs = qs.filter(Q(resolvido_em__isnull=True, prazo_sla__lt=timezone.now()) | Q(resolvido_em__gt=F("prazo_sla")))
        if p.get("busca"):
            termo = p["busca"].strip()
            filtro = Q(titulo__icontains=termo) | Q(descricao__icontains=termo)
            if termo.lstrip("#").isdigit():
                filtro |= Q(pk=int(termo.lstrip("#")))
            qs = qs.filter(filtro)
        return qs

    @transaction.atomic
    def perform_create(self, serializer):
        chamado = serializer.save(solicitante=self.request.user)
        HistoricoStatus.objects.create(chamado=chamado, de="", para=chamado.status, autor=self.request.user)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def transicao(self, request, pk=None):
        chamado = Chamado.objects.select_for_update().get(pk=self.get_object().pk)
        dados = TransicaoSerializer(data=request.data)
        dados.is_valid(raise_exception=True)
        novo = dados.validated_data["status"]

        if not eh_equipe(request.user):
            if chamado.status != "resolvido" or novo not in {"fechado", "em_atendimento"}:
                raise PermissionDenied("O solicitante só pode confirmar ou reabrir um chamado resolvido.")
        if not chamado.pode_ir_para(novo):
            raise ValidationError({"status": f"Não é possível ir de '{chamado.get_status_display()}' para '{novo}'."})
        if novo == "em_atendimento" and chamado.responsavel is None:
            chamado.responsavel = request.user if eh_equipe(request.user) else None

        anterior = chamado.status
        chamado.status = novo
        if novo == "resolvido":
            chamado.resolvido_em = timezone.now()
        elif novo == "em_atendimento":
            chamado.resolvido_em = None
        chamado.save()
        HistoricoStatus.objects.create(chamado=chamado, de=anterior, para=novo, autor=request.user)
        if dados.validated_data.get("mensagem"):
            Interacao.objects.create(chamado=chamado, autor=request.user, mensagem=dados.validated_data["mensagem"])
        return Response(ChamadoDetalheSerializer(chamado, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[EhEquipe])
    def atribuir(self, request, pk=None):
        chamado = self.get_object()
        dados = AtribuicaoSerializer(data=request.data)
        dados.is_valid(raise_exception=True)
        chamado.responsavel = dados.validated_data["responsavel_id"]
        chamado.save(update_fields=["responsavel", "atualizado_em"])
        return Response(ChamadoDetalheSerializer(chamado, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def interacoes(self, request, pk=None):
        chamado = self.get_object()
        if chamado.status == "fechado":
            raise ValidationError({"detail": "Chamado fechado não recebe novas mensagens."})
        serializer = InteracaoSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save(chamado=chamado, autor=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([EhEquipe])
def dashboard(request):
    """Indicadores para a gestão: volume, SLA, tempo de resolução e gargalos."""
    agora = timezone.now()
    try:
        dias = max(1, min(int(request.query_params.get("dias", 30)), 365))
    except ValueError:
        dias = 30
    inicio = agora - timedelta(days=dias)
    periodo = Chamado.objects.filter(criado_em__gte=inicio)
    abertos = Chamado.objects.exclude(status__in=["resolvido", "fechado"])
    resolvidos = periodo.filter(resolvido_em__isnull=False)

    duracao = ExpressionWrapper(F("resolvido_em") - F("criado_em"), output_field=DurationField())
    tempo_medio = resolvidos.annotate(d=duracao).aggregate(m=Avg("d"))["m"]
    no_prazo = resolvidos.filter(resolvido_em__lte=F("prazo_sla")).count()

    por_dia = {}
    for c in periodo.values_list("criado_em", flat=True):
        dia = timezone.localtime(c).date().isoformat()
        por_dia[dia] = por_dia.get(dia, 0) + 1

    return Response({
        "periodo_dias": dias,
        "abertos": abertos.count(),
        "abertos_sla_estourado": abertos.filter(prazo_sla__lt=agora).count(),
        "criados_no_periodo": periodo.count(),
        "resolvidos_no_periodo": resolvidos.count(),
        "pct_resolvidos_no_prazo": round(100 * no_prazo / resolvidos.count(), 1) if resolvidos.exists() else None,
        "tempo_medio_resolucao_horas": round(tempo_medio.total_seconds() / 3600, 1) if tempo_medio else None,
        "por_status": dict(Chamado.objects.values_list("status").annotate(n=Count("id"))),
        "por_categoria": list(periodo.values("categoria__nome").annotate(total=Count("id")).order_by("-total")),
        "por_atendente": list(
            abertos.filter(responsavel__isnull=False)
            .values("responsavel__first_name", "responsavel__username").annotate(total=Count("id")).order_by("-total")
        ),
        "criados_por_dia": [{"dia": d, "total": n} for d, n in sorted(por_dia.items())],
    })
