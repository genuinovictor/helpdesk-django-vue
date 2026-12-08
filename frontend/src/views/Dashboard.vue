<script setup>
import { Chart } from "chart.js/auto";
import { nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { api } from "../api.js";
import { STATUS } from "../formato.js";

const dias = ref(30);
const d = ref(null);
const cDia = ref(null);
const cCat = ref(null);
const cStatus = ref(null);
const graficos = [];

function limpar() {
  graficos.splice(0).forEach((g) => g.destroy());
}

async function carregar() {
  d.value = await api(`/dashboard/?dias=${dias.value}`);
  await nextTick();
  limpar();
  const base = { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } };
  graficos.push(new Chart(cDia.value, {
    type: "bar",
    data: { labels: d.value.criados_por_dia.map((x) => x.dia.slice(5).split("-").reverse().join("/")), datasets: [{ data: d.value.criados_por_dia.map((x) => x.total), backgroundColor: "#1e4d7b", borderRadius: 4 }] },
    options: { ...base, scales: { y: { ticks: { precision: 0 } }, x: { grid: { display: false } } } },
  }));
  graficos.push(new Chart(cCat.value, {
    type: "bar",
    data: { labels: d.value.por_categoria.map((x) => x.categoria__nome), datasets: [{ data: d.value.por_categoria.map((x) => x.total), backgroundColor: "#2e8b57", borderRadius: 4 }] },
    options: { ...base, indexAxis: "y", scales: { x: { ticks: { precision: 0 } }, y: { grid: { display: false } } } },
  }));
  const status = Object.keys(STATUS).filter((s) => d.value.por_status[s]);
  graficos.push(new Chart(cStatus.value, {
    type: "doughnut",
    data: { labels: status.map((s) => STATUS[s].rotulo), datasets: [{ data: status.map((s) => d.value.por_status[s]), backgroundColor: status.map((s) => STATUS[s].cor) }] },
    options: { ...base, plugins: { legend: { position: "right" } }, cutout: "62%" },
  }));
}

watch(dias, carregar);
onMounted(carregar);
onUnmounted(limpar);
const fmt = (v, suf = "") => (v == null ? "–" : `${String(v).replace(".", ",")}${suf}`);
</script>

<template>
  <div class="topo">
    <div>
      <h1>Indicadores</h1>
      <p class="sub">Visão da gestão sobre volume, prazos e gargalos</p>
    </div>
    <select v-model.number="dias">
      <option :value="7">Últimos 7 dias</option>
      <option :value="30">Últimos 30 dias</option>
      <option :value="90">Últimos 90 dias</option>
    </select>
  </div>

  <template v-if="d">
    <div class="grade-kpi">
      <div class="cartao kpi"><span>Em aberto agora</span><strong>{{ d.abertos }}</strong></div>
      <div class="cartao kpi alerta"><span>Em aberto com SLA estourado</span><strong>{{ d.abertos_sla_estourado }}</strong></div>
      <div class="cartao kpi"><span>Resolvidos no prazo</span><strong>{{ fmt(d.pct_resolvidos_no_prazo, "%") }}</strong></div>
      <div class="cartao kpi"><span>Tempo médio de resolução</span><strong>{{ fmt(d.tempo_medio_resolucao_horas, " h") }}</strong></div>
    </div>
    <div class="cartao" style="margin-bottom: 16px">
      <h2>Chamados abertos por dia</h2>
      <div style="height: 220px"><canvas ref="cDia" /></div>
    </div>
    <div class="grade-2">
      <div class="cartao"><h2>Por categoria</h2><div style="height: 240px"><canvas ref="cCat" /></div></div>
      <div class="cartao"><h2>Situação atual</h2><div style="height: 240px"><canvas ref="cStatus" /></div></div>
    </div>
    <div class="cartao">
      <h2>Carga por atendente (chamados em aberto)</h2>
      <table>
        <tbody>
          <tr v-for="a in d.por_atendente" :key="a.responsavel__username" style="cursor: default">
            <td>{{ a.responsavel__first_name || a.responsavel__username }}</td>
            <td style="width: 60%"><div class="barra"><i :style="{ width: (a.total / d.por_atendente[0].total) * 100 + '%' }" /></div></td>
            <td style="text-align: right"><strong>{{ a.total }}</strong></td>
          </tr>
        </tbody>
      </table>
    </div>
  </template>
</template>

<style scoped>
.topo { display: flex; justify-content: space-between; align-items: start; gap: 12px; }
.barra { height: 8px; background: var(--azul-claro); border-radius: 4px; }
.barra i { display: block; height: 100%; background: var(--azul); border-radius: 4px; }
</style>
