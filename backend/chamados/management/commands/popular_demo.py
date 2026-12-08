"""Cria usuários e chamados fictícios para demonstração: ``python manage.py popular_demo``."""

import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from chamados.models import Categoria, Chamado, HistoricoStatus, Interacao, Perfil

Usuario = get_user_model()
SENHA = "demo1234"

CATEGORIAS = {
    "Acesso e senha": 8,
    "Computadores e periféricos": 24,
    "Impressoras": 24,
    "Rede e internet": 8,
    "Sistemas internos": 16,
    "Instalação de software": 48,
}

EXEMPLOS = {
    "Acesso e senha": ["Senha do e-mail expirou", "Usuário bloqueado no sistema", "Novo colaborador precisa de acesso"],
    "Computadores e periféricos": ["Computador não liga", "Monitor piscando", "Teclado com teclas falhando", "PC muito lento"],
    "Impressoras": ["Impressora atolando papel", "Impressora não aparece na rede", "Toner acabou"],
    "Rede e internet": ["Sem internet na sala de reunião", "Wi-Fi caindo toda hora", "VPN não conecta"],
    "Sistemas internos": ["Erro ao gerar relatório mensal", "Sistema de protocolo fora do ar", "Campo de CPF não aceita valor"],
    "Instalação de software": ["Instalar pacote Office", "Instalar Power BI Desktop", "Atualizar navegador"],
}

DESCRICOES = [
    "Começou hoje de manhã. Já reiniciei o computador e o problema continua.",
    "Preciso disso resolvido para fechar o relatório da semana. Pode verificar?",
    "Aparece uma mensagem de erro, mas ela some rápido e não consigo ler.",
    "Acontece com outras pessoas do setor também.",
    "Desde ontem à tarde está assim. Fico no ramal 2045.",
]

PESSOAS = [
    ("gestor", "Ana", "Souza", "gestor", "TI"),
    ("bruno", "Bruno", "Lima", "atendente", "TI"),
    ("carla", "Carla", "Melo", "atendente", "TI"),
    ("diego", "Diego", "Alves", "solicitante", "Financeiro"),
    ("elisa", "Elisa", "Rocha", "solicitante", "RH"),
    ("felipe", "Felipe", "Costa", "solicitante", "Compras"),
    ("gabi", "Gabriela", "Nunes", "solicitante", "Jurídico"),
]


class Command(BaseCommand):
    help = "Popula o banco com dados fictícios de demonstração"

    def add_arguments(self, parser):
        parser.add_argument("--chamados", type=int, default=120)
        parser.add_argument("--seed", type=int, default=7)

    @transaction.atomic
    def handle(self, *args, **opts):
        rng = random.Random(opts["seed"])
        Chamado.objects.all().delete()

        usuarios = {}
        for login, nome, sobrenome, papel, setor in PESSOAS:
            u, _ = Usuario.objects.get_or_create(username=login, defaults={"first_name": nome, "last_name": sobrenome})
            u.set_password(SENHA)
            u.is_staff = papel == "gestor"
            u.save()
            Perfil.objects.update_or_create(usuario=u, defaults={"papel": papel, "setor": setor})
            usuarios[login] = u
        equipe = [usuarios["bruno"], usuarios["carla"], usuarios["gestor"]]
        solicitantes = [u for k, u in usuarios.items() if k in {"diego", "elisa", "felipe", "gabi"}]

        categorias = {n: Categoria.objects.update_or_create(nome=n, defaults={"sla_horas": h})[0] for n, h in CATEGORIAS.items()}
        agora = timezone.now()

        for _ in range(opts["chamados"]):
            nome_cat = rng.choices(list(CATEGORIAS), weights=[3, 3, 2, 2, 3, 1])[0]
            criado = agora - timedelta(days=rng.uniform(0, 45), hours=rng.uniform(0, 8))
            chamado = Chamado.objects.create(
                titulo=rng.choice(EXEMPLOS[nome_cat]),
                descricao=rng.choice(DESCRICOES),
                categoria=categorias[nome_cat],
                prioridade=rng.choices(["baixa", "media", "alta", "urgente"], weights=[2, 5, 2, 1])[0],
                solicitante=rng.choice(solicitantes),
                criado_em=criado,
            )
            HistoricoStatus.objects.create(chamado=chamado, para="aberto", autor=chamado.solicitante, criado_em=criado)

            idade_h = (agora - criado).total_seconds() / 3600
            sla_h = (chamado.prazo_sla - criado).total_seconds() / 3600
            # Chamados antigos tendem a estar concluídos; os recentes, em andamento.
            pesos = [0.1, 0.4, 0.2, 2, 8] if idade_h > sla_h * 1.5 else [4, 4, 1, 2, 1]
            destino = rng.choices(["aberto", "em_atendimento", "aguardando", "resolvido", "fechado"], weights=pesos)[0]
            if destino in {"aberto", "em_atendimento", "aguardando"} and rng.random() < 0.65:
                # A maior parte da fila atual ainda está dentro do prazo, como numa operação saudável.
                criado = agora - timedelta(hours=rng.uniform(0.3, sla_h * 0.8))
                idade_h = (agora - criado).total_seconds() / 3600
                chamado.criado_em = criado
                chamado.prazo_sla = chamado.calcular_prazo()
                chamado.save()
                chamado.historico.update(criado_em=criado)
            if destino == "aberto":
                continue

            atendente = rng.choice(equipe)
            momento = criado + timedelta(hours=min(rng.uniform(0.2, 3), idade_h * 0.5))
            chamado.responsavel = atendente
            etapas = ["em_atendimento"] + {"em_atendimento": [], "aguardando": ["aguardando"],
                                          "resolvido": ["resolvido"], "fechado": ["resolvido", "fechado"]}[destino]
            anterior = "aberto"
            for etapa in etapas:
                if etapa == "resolvido":
                    momento = criado + timedelta(hours=min(idade_h * 0.9, sla_h * rng.uniform(0.2, 1.4)))
                    chamado.resolvido_em = momento
                    Interacao.objects.create(chamado=chamado, autor=atendente, criado_em=momento,
                                             mensagem="Problema resolvido. Pode confirmar, por favor?")
                elif etapa == "fechado":
                    momento += timedelta(hours=rng.uniform(1, 24))
                elif etapa == "aguardando":
                    Interacao.objects.create(chamado=chamado, autor=atendente, criado_em=momento,
                                             mensagem="Pode enviar um print da tela de erro?")
                HistoricoStatus.objects.create(chamado=chamado, de=anterior, para=etapa, autor=atendente, criado_em=min(momento, agora))
                anterior = etapa
            chamado.status = destino
            chamado.save()

        self.stdout.write(self.style.SUCCESS(
            f"{Chamado.objects.count()} chamados criados. Logins: gestor, bruno, carla (equipe) e diego, elisa (solicitantes). Senha: {SENHA}"
        ))
