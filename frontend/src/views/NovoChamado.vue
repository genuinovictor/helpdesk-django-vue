<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api.js";
import { PRIORIDADE } from "../formato.js";

const router = useRouter();
const categorias = ref([]);
const form = reactive({ titulo: "", descricao: "", categoria_id: "", prioridade: "media" });
const erro = ref("");
const enviando = ref(false);
const FATOR = { baixa: 2, media: 1, alta: 0.5, urgente: 0.25 };

const prazo = computed(() => {
  const c = categorias.value.find((x) => x.id === Number(form.categoria_id));
  if (!c) return null;
  const h = c.sla_horas * FATOR[form.prioridade];
  return h < 24 ? `${h} horas` : `${h / 24} dia(s)`;
});

onMounted(async () => (categorias.value = await api("/categorias/")));

async function enviar() {
  enviando.value = true;
  erro.value = "";
  try {
    const c = await api("/chamados/", { metodo: "POST", corpo: form });
    router.push(`/chamados/${c.id}`);
  } catch (e) {
    erro.value = e.message;
  } finally {
    enviando.value = false;
  }
}
</script>

<template>
  <h1>Abrir chamado</h1>
  <p class="sub">Descreva o problema com o máximo de detalhes. A equipe responde pelo próprio chamado.</p>
  <form class="cartao form" @submit.prevent="enviar">
    <label>Título <input v-model="form.titulo" maxlength="150" required placeholder="Ex.: Impressora do 2º andar não imprime" /></label>
    <div class="linha">
      <label>Categoria
        <select v-model="form.categoria_id" required>
          <option value="" disabled>Selecione</option>
          <option v-for="c in categorias" :key="c.id" :value="c.id">{{ c.nome }}</option>
        </select>
      </label>
      <label>Prioridade
        <select v-model="form.prioridade">
          <option v-for="(p, k) in PRIORIDADE" :key="k" :value="k">{{ p.rotulo }}</option>
        </select>
      </label>
    </div>
    <p v-if="prazo" class="sub" style="margin: 0">⏱️ Prazo de atendimento (SLA): <strong>{{ prazo }}</strong></p>
    <label>Descrição <textarea v-model="form.descricao" required placeholder="O que aconteceu? Desde quando? Aparece alguma mensagem de erro?" /></label>
    <p v-if="erro" class="erro">{{ erro }}</p>
    <div><button class="botao" :disabled="enviando">{{ enviando ? "Enviando…" : "Abrir chamado" }}</button></div>
  </form>
</template>

<style scoped>
.form { display: grid; gap: 14px; max-width: 720px; }
label { display: grid; gap: 6px; font-size: 13px; font-weight: 600; color: var(--suave); }
.linha { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
</style>
