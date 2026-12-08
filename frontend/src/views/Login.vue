<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { entrar } from "../api.js";

const router = useRouter();
const usuario = ref("");
const senha = ref("");
const erro = ref("");
const carregando = ref(false);
const demos = [
  { login: "gestor", papel: "Gestora: vê indicadores e todos os chamados" },
  { login: "bruno", papel: "Atendente: trata e responde chamados" },
  { login: "diego", papel: "Solicitante: abre e acompanha os próprios chamados" },
];

async function enviar() {
  erro.value = "";
  carregando.value = true;
  try {
    await entrar(usuario.value, senha.value);
    router.push("/");
  } catch (e) {
    erro.value = e.status === 400 ? "Usuário ou senha inválidos." : "Não foi possível conectar à API.";
  } finally {
    carregando.value = false;
  }
}

function usarDemo(login) {
  usuario.value = login;
  senha.value = "demo1234";
  enviar();
}
</script>

<template>
  <div class="tela-login">
    <form class="cartao" @submit.prevent="enviar">
      <h1>🎧 Help Desk</h1>
      <p class="sub">Entre para abrir e acompanhar chamados</p>
      <label>Usuário <input v-model="usuario" autocomplete="username" required /></label>
      <label>Senha <input v-model="senha" type="password" autocomplete="current-password" required /></label>
      <p v-if="erro" class="erro">{{ erro }}</p>
      <button class="botao" :disabled="carregando">{{ carregando ? "Entrando…" : "Entrar" }}</button>
      <div class="demos">
        <small>Contas de demonstração:</small>
        <button v-for="d in demos" :key="d.login" type="button" class="demo" @click="usarDemo(d.login)">
          <strong>{{ d.login }}</strong> <span>{{ d.papel }}</span>
        </button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.tela-login { min-height: 100vh; display: grid; place-items: center; background: linear-gradient(135deg, #0f2c4a, #1e4d7b); padding: 20px; }
form { width: min(400px, 100%); display: grid; gap: 14px; padding: 28px; }
label { display: grid; gap: 6px; font-size: 13px; font-weight: 600; color: var(--suave); }
.demos { display: grid; gap: 6px; border-top: 1px solid var(--borda); padding-top: 14px; }
.demos small { color: var(--suave); }
.demo { text-align: left; background: var(--fundo); border: 1px solid var(--borda); border-radius: 8px; padding: 8px 10px; cursor: pointer; font: inherit; font-size: 13px; }
.demo:hover { border-color: var(--azul); }
.demo span { color: var(--suave); }
</style>
