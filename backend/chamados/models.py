from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class Perfil(models.Model):
    class Papel(models.TextChoices):
        SOLICITANTE = "solicitante", "Solicitante"
        ATENDENTE = "atendente", "Atendente"
        GESTOR = "gestor", "Gestor"

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="perfil")
    papel = models.CharField(max_length=20, choices=Papel.choices, default=Papel.SOLICITANTE)
    setor = models.CharField(max_length=80, blank=True)

    def __str__(self):
        return f"{self.usuario.get_full_name() or self.usuario.username} ({self.get_papel_display()})"


class Categoria(models.Model):
    nome = models.CharField(max_length=80, unique=True)
    sla_horas = models.PositiveIntegerField(help_text="Prazo de resolução para prioridade média")

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Chamado(models.Model):
    class Prioridade(models.TextChoices):
        BAIXA = "baixa", "Baixa"
        MEDIA = "media", "Média"
        ALTA = "alta", "Alta"
        URGENTE = "urgente", "Urgente"

    class Status(models.TextChoices):
        ABERTO = "aberto", "Aberto"
        EM_ATENDIMENTO = "em_atendimento", "Em atendimento"
        AGUARDANDO = "aguardando", "Aguardando solicitante"
        RESOLVIDO = "resolvido", "Resolvido"
        FECHADO = "fechado", "Fechado"

    # Prioridade maior encurta o prazo; menor alonga.
    FATOR_SLA = {"baixa": 2.0, "media": 1.0, "alta": 0.5, "urgente": 0.25}

    # Máquina de estados: de onde se pode ir para onde.
    TRANSICOES = {
        "aberto": {"em_atendimento", "fechado"},
        "em_atendimento": {"aguardando", "resolvido"},
        "aguardando": {"em_atendimento", "resolvido"},
        "resolvido": {"fechado", "em_atendimento"},  # reabrir se o solicitante não concordar
        "fechado": set(),
    }

    titulo = models.CharField(max_length=150)
    descricao = models.TextField()
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="chamados")
    prioridade = models.CharField(max_length=10, choices=Prioridade.choices, default=Prioridade.MEDIA)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ABERTO, db_index=True)
    solicitante = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="chamados_abertos")
    responsavel = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="chamados_atribuidos"
    )
    criado_em = models.DateTimeField(default=timezone.now, db_index=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    prazo_sla = models.DateTimeField()
    resolvido_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-criado_em"]
        indexes = [models.Index(fields=["status", "prazo_sla"])]

    def __str__(self):
        return f"#{self.pk} {self.titulo}"

    def calcular_prazo(self):
        horas = self.categoria.sla_horas * self.FATOR_SLA[self.prioridade]
        return self.criado_em + timedelta(hours=horas)

    def save(self, *args, **kwargs):
        if not self.prazo_sla:
            self.prazo_sla = self.calcular_prazo()
        super().save(*args, **kwargs)

    @property
    def sla_estourado(self) -> bool:
        referencia = self.resolvido_em or timezone.now()
        return referencia > self.prazo_sla

    def pode_ir_para(self, novo_status: str) -> bool:
        return novo_status in self.TRANSICOES[self.status]


class Interacao(models.Model):
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE, related_name="interacoes")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    mensagem = models.TextField()
    interna = models.BooleanField(default=False, help_text="Nota visível apenas para a equipe")
    criado_em = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["criado_em"]


class HistoricoStatus(models.Model):
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE, related_name="historico")
    de = models.CharField(max_length=20, blank=True)
    para = models.CharField(max_length=20)
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    criado_em = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["criado_em"]
