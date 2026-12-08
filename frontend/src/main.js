import { createApp } from "vue";
import { createRouter, createWebHashHistory } from "vue-router";
import App from "./App.vue";
import { sessao } from "./api.js";
import "./estilo.css";

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: "/login", component: () => import("./views/Login.vue"), meta: { publica: true } },
    { path: "/", redirect: () => (sessao.equipe ? "/dashboard" : "/chamados") },
    { path: "/dashboard", component: () => import("./views/Dashboard.vue"), meta: { equipe: true } },
    { path: "/chamados", component: () => import("./views/Chamados.vue") },
    { path: "/chamados/novo", component: () => import("./views/NovoChamado.vue") },
    { path: "/chamados/:id", component: () => import("./views/ChamadoDetalhe.vue"), props: true },
  ],
});

router.beforeEach((to) => {
  if (!to.meta.publica && !sessao.token) return "/login";
  if (to.meta.equipe && !sessao.equipe) return "/chamados";
});

createApp(App).use(router).mount("#app");
