export const STATUS = {
  aberto: { rotulo: "Aberto", cor: "#2563eb" },
  em_atendimento: { rotulo: "Em atendimento", cor: "#d97706" },
  aguardando: { rotulo: "Aguardando solicitante", cor: "#7c3aed" },
  resolvido: { rotulo: "Resolvido", cor: "#059669" },
  fechado: { rotulo: "Fechado", cor: "#6b7280" },
};

export const PRIORIDADE = {
  baixa: { rotulo: "Baixa", cor: "#6b7280" },
  media: { rotulo: "Média", cor: "#2563eb" },
  alta: { rotulo: "Alta", cor: "#d97706" },
  urgente: { rotulo: "Urgente", cor: "#dc2626" },
};

export const dataHora = (iso) =>
  iso ? new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" }) : "–";

/** "vence em 3 h", "venceu há 2 d" */
export function prazoRelativo(iso, resolvido) {
  if (resolvido) return null;
  const diffH = (new Date(iso) - Date.now()) / 36e5;
  const abs = Math.abs(diffH);
  const texto = abs < 1 ? `${Math.round(abs * 60)} min` : abs < 48 ? `${Math.round(abs)} h` : `${Math.round(abs / 24)} d`;
  return diffH >= 0 ? `vence em ${texto}` : `venceu há ${texto}`;
}
