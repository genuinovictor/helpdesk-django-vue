<script setup>
import { useRouter } from "vue-router";
import { sair, sessao } from "./api.js";

const router = useRouter();
function logout() {
  sair();
  router.push("/login");
}
</script>

<template>
  <div v-if="sessao.token" class="layout">
    <aside class="lateral">
      <div class="marca">🎧 <strong>Help Desk</strong></div>
      <nav>
        <RouterLink v-if="sessao.equipe" to="/dashboard">📊 Indicadores</RouterLink>
        <RouterLink to="/chamados" :class="{ 'router-link-active': $route.path.startsWith('/chamados') && $route.path !== '/chamados/novo' }">
          🗂️ {{ sessao.equipe ? "Chamados" : "Meus chamados" }}
        </RouterLink>
        <RouterLink to="/chamados/novo">➕ Abrir chamado</RouterLink>
      </nav>
      <div class="usuario">
        <div>
          <strong>{{ sessao.usuario?.nome }}</strong>
          <small>{{ sessao.usuario?.papel }}</small>
        </div>
        <button class="link" @click="logout">Sair</button>
      </div>
    </aside>
    <main class="conteudo"><RouterView /></main>
  </div>
  <RouterView v-else />
</template>
