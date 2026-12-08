<script setup>
import { onMounted, ref } from "vue";
import { api, sessao } from "../api.js";
import Selo from "../components/Selo.vue";
import { dataHora, prazoRelativo, STATUS } from "../formato.js";

const props = defineProps({ id: { type: String, required: true } });
const chamado = ref(null);
const atendentes = ref([]);
const mensagem = ref("");
const interna = ref(false);
const erro = ref("");
const ocupado = ref(false);

const ROTULO_ACAO = {
  em_atendimento: "▶️ Iniciar / retomar atendimento",
  aguardando: "⏸️ Aguardar solicitante",
  resolvido: "✅ Marcar como resolvido",
  fechado: "🔒 Fechar chamado",
};

async function carregar() {
  chamado.value = await api(`/chamados/${props.id}/`);
}

async function executar(fn) {
  ocupado.value = true;
  erro.value = "";
  try {
    await fn();
  } catch (e) {
    erro.value = e.message;
  } finally {
    ocupado.value = false;
  }
}

const transicao = (status) =>
  executar(async () => {
    chamado.value = await api(`/chamados/${props.id}/transicao/`, { metodo: "POST", corpo: { status } });
  });

const responder = () =>
  executar(async () => {
    await api(`/chamados/${props.id}/interacoes/`, { metodo: "POST", corpo: { mensagem: mensagem.value, interna: interna.value } });
    mensagem.value = "";
    interna.value = false;
    await carregar();
  });

const atribuir = (e) =>
  executar(async () => {
    chamado.value = await api(`/chamados/${props.id}/atribuir/`, { metodo: "POST", corpo: { responsavel_id: Number(e.target.value) } });
  });

onMounted(async () => {
  await carregar();
  if (sessao.equipe) atendentes.value = await api("/atendentes/");
});
</script>

<template>
  <div v-if="chamado">
    <RouterLink to="/chamados" class="voltar">← Voltar</RouterLink>
    <h1>#{{ chamado.id }} · {{ chamado.titulo }}</h1>
    <p class="sub">Aberto por {{ chamado.solicitante.nome }} em {{ dataHora(chamado.criado_em) }}</p>
    <p v-if="erro" class="erro">{{ erro }}</p>

    <div class="detalhe">
      <section class="timeline">
        <article class="msg">
          <header><strong>{{ chamado.solicitante.nome }}</strong><span>{{ dataHora(chamado.criado_em) }}</span></header>
          <div class="texto">{{ chamado.descricao }}</div>
        </article>
        <article v-for="i in chamado.interacoes" :key="i.id" class="msg" :class="{ interna: i.interna }">
          <header>
            <strong>{{ i.autor.nome }} <span v-if="i.interna">· 🔒 nota interna</span></strong>
            <span>{{ dataHora(i.criado_em) }}</span>
          </header>
          <div class="texto">{{ i.mensagem }}</div>
        </article>

        <form v-if="chamado.status !== 'fechado'" class="cartao responder" @submit.prevent="responder">
          <textarea v-model="mensagem" placeholder="Escreva uma resposta…" required />
          <div class="acoes">
            <label v-if="sessao.equipe"><input v-model="interna" type="checkbox" /> Nota interna (só a equipe vê)</label>
            <button class="botao" :disabled="ocupado">Enviar</button>
          </div>
        </form>
      </section>

      <aside class="cartao">
        <dl class="meta">
          <dt>Status</dt><dd><Selo tipo="status" :valor="chamado.status" /></dd>
          <dt>Prioridade</dt><dd><Selo tipo="prioridade" :valor="chamado.prioridade" /></dd>
          <dt>Categoria</dt><dd>{{ chamado.categoria }}</dd>
          <dt>Prazo (SLA)</dt>
          <dd>
            {{ dataHora(chamado.prazo_sla) }}
            <div class="prazo" :class="{ estourado: chamado.sla_estourado }">{{ prazoRelativo(chamado.prazo_sla, chamado.resolvido_em) ?? (chamado.sla_estourado ? "resolvido fora do prazo" : "resolvido no prazo") }}</div>
          </dd>
          <dt>Responsável</dt>
          <dd>
            <select v-if="sessao.equipe" :value="chamado.responsavel?.id ?? ''" :disabled="ocupado" @change="atribuir">
              <option value="" disabled>Ninguém ainda</option>
              <option v-for="a in atendentes" :key="a.id" :value="a.id">{{ a.nome }}</option>
            </select>
            <span v-else>{{ chamado.responsavel?.nome ?? "Aguardando atribuição" }}</span>
          </dd>
        </dl>
        <div v-if="chamado.transicoes_possiveis.length" class="botoes">
          <button v-for="t in chamado.transicoes_possiveis" :key="t" class="botao secundario" :disabled="ocupado" @click="transicao(t)">
            {{ !sessao.equipe && t === "em_atendimento" ? "↩️ Reabrir: não foi resolvido" : ROTULO_ACAO[t] }}
          </button>
        </div>
        <h2 style="margin-top: 20px">Histórico</h2>
        <ol class="historico">
          <li v-for="(h, i) in chamado.historico" :key="i">
            <strong>{{ STATUS[h.para].rotulo }}</strong> · {{ h.autor.nome }}<br /><small>{{ dataHora(h.criado_em) }}</small>
          </li>
        </ol>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.voltar { font-size: 14px; text-decoration: none; display: inline-block; margin-bottom: 10px; }
.texto { white-space: pre-wrap; line-height: 1.5; }
.responder { display: grid; gap: 10px; }
.acoes { display: flex; justify-content: space-between; align-items: center; font-size: 14px; color: var(--suave); }
.botoes { display: grid; gap: 8px; margin-top: 18px; }
.meta select { width: 100%; }
.historico { padding-left: 18px; margin: 0; font-size: 13px; display: grid; gap: 8px; }
.historico small { color: var(--suave); }
</style>
