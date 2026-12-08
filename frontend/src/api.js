import { reactive } from "vue";

const BASE = import.meta.env.VITE_API_URL ?? "/api";

export const sessao = reactive({
  token: localStorage.getItem("token"),
  usuario: JSON.parse(localStorage.getItem("usuario") ?? "null"),
  get equipe() {
    return ["atendente", "gestor"].includes(this.usuario?.papel);
  },
});

export class ErroApi extends Error {
  constructor(status, dados) {
    super(typeof dados === "object" ? Object.values(dados).flat().join(" ") : String(dados));
    this.status = status;
    this.dados = dados;
  }
}

export async function api(caminho, { metodo = "GET", corpo } = {}) {
  const resp = await fetch(`${BASE}${caminho}`, {
    method: metodo,
    headers: {
      "Content-Type": "application/json",
      ...(sessao.token ? { Authorization: `Token ${sessao.token}` } : {}),
    },
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  if (resp.status === 401 && sessao.token) {
    sair();
    location.hash = "#/login";
  }
  const dados = resp.status === 204 ? null : await resp.json().catch(() => ({}));
  if (!resp.ok) throw new ErroApi(resp.status, dados);
  return dados;
}

export async function entrar(username, password) {
  const r = await api("/auth/login/", { metodo: "POST", corpo: { username, password } });
  sessao.token = r.token;
  sessao.usuario = r.usuario;
  localStorage.setItem("token", r.token);
  localStorage.setItem("usuario", JSON.stringify(r.usuario));
}

export function sair() {
  sessao.token = null;
  sessao.usuario = null;
  localStorage.removeItem("token");
  localStorage.removeItem("usuario");
}
