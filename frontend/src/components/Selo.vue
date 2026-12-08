<script setup>
import { PRIORIDADE, STATUS } from "../formato.js";
const props = defineProps({ tipo: { type: String, required: true }, valor: { type: String, required: true } });
const mapa = props.tipo === "status" ? STATUS : PRIORIDADE;
</script>

<template>
  <span class="selo" :style="{ color: mapa[valor].cor, background: mapa[valor].cor + '18' }">{{ mapa[valor].rotulo }}</span>
</template>
