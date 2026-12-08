from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Categoria, Chamado, HistoricoStatus, Interacao
from .permissions import eh_equipe

Usuario = get_user_model()


class UsuarioResumoSerializer(serializers.ModelSerializer):
    nome = serializers.SerializerMethodField()
    papel = serializers.CharField(source="perfil.papel", default="solicitante")

    class Meta:
        model = Usuario
        fields = ["id", "username", "nome", "papel"]

    def get_nome(self, obj):
        return obj.get_full_name() or obj.username


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nome", "sla_horas"]


class InteracaoSerializer(serializers.ModelSerializer):
    autor = UsuarioResumoSerializer(read_only=True)

    class Meta:
        model = Interacao
        fields = ["id", "autor", "mensagem", "interna", "criado_em"]
        read_only_fields = ["id", "autor", "criado_em"]

    def validate_interna(self, valor):
        if valor and not eh_equipe(self.context["request"].user):
            raise serializers.ValidationError("Apenas a equipe pode registrar notas internas.")
        return valor


class HistoricoSerializer(serializers.ModelSerializer):
    autor = UsuarioResumoSerializer(read_only=True)

    class Meta:
        model = HistoricoStatus
        fields = ["de", "para", "autor", "criado_em"]


class ChamadoListaSerializer(serializers.ModelSerializer):
    categoria = serializers.CharField(source="categoria.nome", read_only=True)
    solicitante = UsuarioResumoSerializer(read_only=True)
    responsavel = UsuarioResumoSerializer(read_only=True)
    sla_estourado = serializers.BooleanField(read_only=True)

    class Meta:
        model = Chamado
        fields = ["id", "titulo", "categoria", "prioridade", "status", "solicitante", "responsavel",
                  "criado_em", "prazo_sla", "resolvido_em", "sla_estourado"]


class ChamadoDetalheSerializer(ChamadoListaSerializer):
    categoria_id = serializers.PrimaryKeyRelatedField(source="categoria", queryset=Categoria.objects.all(), write_only=True)
    interacoes = serializers.SerializerMethodField()
    historico = HistoricoSerializer(many=True, read_only=True)
    transicoes_possiveis = serializers.SerializerMethodField()

    class Meta(ChamadoListaSerializer.Meta):
        fields = ChamadoListaSerializer.Meta.fields + ["descricao", "categoria_id", "interacoes", "historico", "transicoes_possiveis"]
        read_only_fields = ["status", "prazo_sla", "resolvido_em"]

    def get_interacoes(self, obj):
        qs = obj.interacoes.select_related("autor__perfil")
        if not eh_equipe(self.context["request"].user):
            qs = qs.filter(interna=False)  # solicitante nunca vê notas internas
        return InteracaoSerializer(qs, many=True, context=self.context).data

    def get_transicoes_possiveis(self, obj):
        if not eh_equipe(self.context["request"].user):
            return ["em_atendimento", "fechado"] if obj.status == "resolvido" else []
        return sorted(obj.TRANSICOES[obj.status])


class TransicaoSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Chamado.Status.choices)
    mensagem = serializers.CharField(required=False, allow_blank=True)


class AtribuicaoSerializer(serializers.Serializer):
    responsavel_id = serializers.PrimaryKeyRelatedField(queryset=Usuario.objects.filter(perfil__papel__in=["atendente", "gestor"]))
