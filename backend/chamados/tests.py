from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Categoria, Chamado, Perfil

Usuario = get_user_model()


def criar_usuario(login, papel):
    u = Usuario.objects.create_user(login, password="senha-forte-123", first_name=login.title())
    Perfil.objects.create(usuario=u, papel=papel)
    return u


class BaseTest(APITestCase):
    def setUp(self):
        self.solicitante = criar_usuario("maria", "solicitante")
        self.outro = criar_usuario("jose", "solicitante")
        self.atendente = criar_usuario("bruno", "atendente")
        self.gestor = criar_usuario("ana", "gestor")
        self.categoria = Categoria.objects.create(nome="Impressoras", sla_horas=24)

    def como(self, usuario):
        self.client.force_authenticate(usuario)

    def abrir(self, usuario=None, prioridade="media"):
        self.como(usuario or self.solicitante)
        r = self.client.post("/api/chamados/", {"titulo": "Impressora parou", "descricao": "Não imprime",
                                                "categoria_id": self.categoria.id, "prioridade": prioridade})
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["id"]

    def mudar(self, chamado_id, status, usuario):
        self.como(usuario)
        return self.client.post(f"/api/chamados/{chamado_id}/transicao/", {"status": status})


class SLATest(BaseTest):
    def test_prazo_depende_da_prioridade(self):
        urgente = Chamado.objects.get(pk=self.abrir(prioridade="urgente"))
        baixa = Chamado.objects.get(pk=self.abrir(prioridade="baixa"))
        self.assertAlmostEqual((urgente.prazo_sla - urgente.criado_em).total_seconds() / 3600, 6)
        self.assertAlmostEqual((baixa.prazo_sla - baixa.criado_em).total_seconds() / 3600, 48)

    def test_sla_estourado(self):
        c = Chamado.objects.get(pk=self.abrir())
        c.prazo_sla = timezone.now() - timedelta(minutes=1)
        c.save()
        self.assertTrue(c.sla_estourado)
        self.como(self.atendente)
        r = self.client.get("/api/chamados/?sla=estourado")
        self.assertEqual(r.data["count"], 1)


class FluxoTest(BaseTest):
    def test_ciclo_completo(self):
        cid = self.abrir()
        self.assertEqual(self.mudar(cid, "em_atendimento", self.atendente).data["responsavel"]["username"], "bruno")
        self.assertEqual(self.mudar(cid, "resolvido", self.atendente).status_code, 200)
        r = self.mudar(cid, "fechado", self.solicitante)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([h["para"] for h in r.data["historico"]], ["aberto", "em_atendimento", "resolvido", "fechado"])

    def test_transicao_invalida(self):
        cid = self.abrir()
        r = self.mudar(cid, "resolvido", self.atendente)  # não pode pular o atendimento
        self.assertEqual(r.status_code, 400)

    def test_solicitante_nao_muda_status_livremente(self):
        cid = self.abrir()
        self.assertEqual(self.mudar(cid, "em_atendimento", self.solicitante).status_code, 403)

    def test_solicitante_pode_reabrir(self):
        cid = self.abrir()
        self.mudar(cid, "em_atendimento", self.atendente)
        self.mudar(cid, "resolvido", self.atendente)
        r = self.mudar(cid, "em_atendimento", self.solicitante)
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.data["resolvido_em"])


class PermissoesTest(BaseTest):
    def test_solicitante_ve_apenas_os_proprios(self):
        self.abrir(self.solicitante)
        self.abrir(self.outro)
        self.como(self.solicitante)
        self.assertEqual(self.client.get("/api/chamados/").data["count"], 1)
        self.como(self.atendente)
        self.assertEqual(self.client.get("/api/chamados/").data["count"], 2)

    def test_chamado_de_outro_retorna_404(self):
        cid = self.abrir(self.outro)
        self.como(self.solicitante)
        self.assertEqual(self.client.get(f"/api/chamados/{cid}/").status_code, 404)

    def test_nota_interna_invisivel_para_solicitante(self):
        cid = self.abrir()
        self.como(self.atendente)
        self.client.post(f"/api/chamados/{cid}/interacoes/", {"mensagem": "Ver com fornecedor", "interna": True})
        self.client.post(f"/api/chamados/{cid}/interacoes/", {"mensagem": "Estamos verificando"})
        self.como(self.solicitante)
        mensagens = [i["mensagem"] for i in self.client.get(f"/api/chamados/{cid}/").data["interacoes"]]
        self.assertEqual(mensagens, ["Estamos verificando"])

    def test_solicitante_nao_cria_nota_interna(self):
        cid = self.abrir()
        r = self.client.post(f"/api/chamados/{cid}/interacoes/", {"mensagem": "x", "interna": True})
        self.assertEqual(r.status_code, 400)

    def test_dashboard_so_para_equipe(self):
        self.como(self.solicitante)
        self.assertEqual(self.client.get("/api/dashboard/").status_code, 403)
        self.como(self.gestor)
        self.assertEqual(self.client.get("/api/dashboard/").status_code, 200)

    def test_sem_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/chamados/").status_code, 401)


class LoginEDemoTest(APITestCase):
    def test_popular_demo_e_login(self):
        call_command("popular_demo", chamados=40, verbosity=0)
        self.assertEqual(Chamado.objects.count(), 40)
        r = self.client.post("/api/auth/login/", {"username": "gestor", "password": "demo1234"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["usuario"]["papel"], "gestor")
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {r.data['token']}")
        dash = self.client.get("/api/dashboard/").data
        self.assertEqual(sum(dash["por_status"].values()), 40)
