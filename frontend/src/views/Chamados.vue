<script setup>
import { onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { api, sessao } from "../api.js";
import Selo from "../components/Selo.vue";
import { dataHora, prazoRelativo, PRIORIDADE, STATUS } from "../formato.js";

const router = useRouter();
const filtros = reactive({ busca: "", status: "aberto,em_atendimento,aguardando", prioridade: "", categoria: "", sla: "", meus: "" });
const pagina = ref(1);
const dados = ref({ results: [], count: 0, next: null });
const categorias = ref([]);
const carregando = ref(true);
const erro = ref("");

async function carregar() {
  carregando.value = true;
  erro.value = "";
  const params = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v));
  params.set("page", pagina.value);
  try {
    dados.value = await api(`/chamados/?${params}`);
  } catch (e) {
    erro.value = e.message;
  } finally {
    carregando.value = false;
  }
}

let atraso;
watch(filtros, () => {
  clearTimeout(atraso);
  atraso = setTimeout(() => { pagina.value = 1; carregar(); }, 250);
});
watch(pagina, carregar);
onMounted(async () => {
  categorias.value = await api("/categorias/");
  carregar();
});
</script>

<template>
  <h1>{{ sessao.equipe ? "Chamados" : "Meus chamados" }}</h1>
  <p class="sub">{{ dados.count }} chamado(s) encontrados</p>

  <div class="filtros">
    <input v-model="filtros.busca" placeholder="Buscar por título ou #número" style="min-width: 240px" />
    <select v-model="filtros.status">
      <option value="aberto,em_atendimento,aguardando">Em andamento</option>
      <option value="">Todos os status</option>
      <option v-for="(s, k) in STATUS" :key="k" :value="k">{{ s.rotulo }}</option>
    </select>
    <select v-model="filtros.prioridade">
      <option value="">Todas as prioridades</option>
      <option v-for="(p, k) in PRIORIDADE" :key="k" :value="k">{{ p.rotulo }}</option>
    </select>
    <select v-model="filtros.categoria">
      <option value="">Todas as categorias</option>
      <option v-for="c in categorias" :key="c.id" :value="c.id">{{ c.nome }}</option>
    </select>
    <select v-if="sessao.equipe" v-model="filtros.sla">
      <option value="">Qualquer prazo</option>
      <option value="estourado">SLA estourado</option>
    </select>
    <select v-if="sessao.equipe" v-model="filtros.meus">
      <option value="">Todos os responsáveis</option>
      <option value="1">Atribuídos a mim</option>
    </select>
  </div>

  <p v-if="erro" class="erro">{{ erro }}</p>
  <div class="cartao" style="padding: 0; overflow-x: auto">
    <table>
      <thead>
        <tr><th>#</th><th>Título</th><th>Status</th><th>Prioridade</th><th>Categoria</th><th v-if="sessao.equipe">Solicitante</th><th>Responsável</th><th>Prazo (SLA)</th></tr>
      </thead>
      <tbody>
        <tr v-for="c in dados.results" :key="c.id" @click="router.push(`/chamados/${c.id}`)">
          <td>{{ c.id }}</td>
          <td><strong>{{ c.titulo }}</strong><div class="prazo">aberto em {{ dataHora(c.criado_em) }}</div></td>
          <td><Selo tipo="status" :valor="c.status" /></td>
          <td><Selo tipo="prioridade" :valor="c.prioridade" /></td>
          <td>{{ c.categoria }}</td>
          <td v-if="sessao.equipe">{{ c.solicitante.nome }}</td>
          <td>{{ c.responsavel?.nome ?? "—" }}</td>
          <td>
            {{ dataHora(c.prazo_sla) }}
            <div class="prazo" :class="{ estourado: c.sla_estourado }">
              {{ prazoRelativo(c.prazo_sla, c.resolvido_em) ?? (c.sla_estourado ? "resolvido fora do prazo" : "resolvido no prazo") }}
            </div>
          </td>
        </tr>
      </tbody>
    </table>
    <p v-if="!carregando && !dados.results.length" class="vazio">Nenhum chamado com esses filtros.</p>
  </div>
  <div class="filtros" style="margin-top: 14px; justify-content: flex-end">
    <button class="botao secundario" :disabled="pagina === 1" @click="pagina--">Anterior</button>
    <button class="botao secundario" :disabled="!dados.next" @click="pagina++">Próxima</button>
  </div>
</template>
