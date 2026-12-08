<div align="center">

# 🎧 Help Desk — Django + Vue

**Sistema de chamados open source: o usuário abre a solicitação, a equipe de TI atende dentro do prazo (SLA) e a gestão acompanha tudo por indicadores.**

![Python](https://img.shields.io/badge/Python-3.12-1E4D7B?style=flat-square&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-REST%20Framework-1E4D7B?style=flat-square&logo=django&logoColor=white)
![Vue](https://img.shields.io/badge/Vue-3-1E4D7B?style=flat-square&logo=vuedotjs&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose-1E4D7B?style=flat-square&logo=docker&logoColor=white)
![CI](https://github.com/genuinovictor/helpdesk-django-vue/actions/workflows/ci.yml/badge.svg)

<img src="docs/dashboard.png" width="100%">

</div>

---

## O que o sistema faz

| Perfil | O que pode fazer |
|---|---|
| **Solicitante** | Abre chamados, acompanha só os próprios, conversa com a equipe e confirma ou reabre a solução |
| **Atendente** | Vê a fila completa, assume chamados, responde, registra notas internas e muda o status |
| **Gestor** | Tudo do atendente, mais o painel de indicadores e a redistribuição de chamados |

**Principais recursos**
- **SLA automático:** o prazo é calculado pela categoria e ajustado pela prioridade. Um chamado urgente tem 1/4 do prazo; um de baixa prioridade, o dobro.
- **Fluxo controlado:** uma máquina de estados impede saltos inválidos, como resolver sem antes atender. Toda mudança vai para o histórico, com autor e horário.
- **Notas internas:** a equipe conversa dentro do chamado sem que o solicitante veja.
- **Indicadores:** chamados em aberto, SLA estourado, percentual resolvido no prazo, tempo médio de resolução, volume por dia e por categoria, e carga por atendente.
- **Filtros:** busca por texto ou número, status, prioridade, categoria, SLA estourado e "atribuídos a mim".

<img src="docs/chamados.png" width="49%"> <img src="docs/detalhe.png" width="49%">

## Rodar com um comando

```bash
git clone https://github.com/genuinovictor/helpdesk-django-vue.git
cd helpdesk-django-vue
docker compose up --build
```

Abra http://localhost:8080. O banco já vem com 120 chamados fictícios. Na tela de login há botões para entrar com cada perfil (senha `demo1234`).

<details>
<summary>Rodar sem Docker</summary>

```bash
# Backend
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py popular_demo
python manage.py runserver

# Frontend (em outro terminal)
cd frontend
npm install
npm run dev     # http://localhost:5173
```
</details>

## Arquitetura

```mermaid
flowchart LR
    V[Vue 3 + Vite<br>SPA] -->|REST + Token| N[Nginx]
    N -->|/api| D[Django REST Framework<br>Gunicorn]
    D --> DB[(SQLite<br>trocável por PostgreSQL)]
```

| Endpoint | Descrição |
|---|---|
| `POST /api/auth/login/` | Login, retorna token e perfil (limite de 10 tentativas por minuto) |
| `GET/POST /api/chamados/` | Lista com filtros e paginação; abertura de chamado |
| `GET /api/chamados/{id}/` | Detalhe com conversas, histórico e próximas ações possíveis |
| `POST /api/chamados/{id}/transicao/` | Muda o status, validando a máquina de estados e o perfil |
| `POST /api/chamados/{id}/atribuir/` | Define o responsável (só equipe) |
| `POST /api/chamados/{id}/interacoes/` | Resposta ou nota interna |
| `GET /api/dashboard/?dias=30` | Indicadores da gestão (só equipe) |

## Decisões técnicas

- **Regras no backend, não na tela:** o frontend recebe `transicoes_possiveis` da API e só mostra os botões permitidos. Mesmo assim, a API revalida tudo, porque a interface não é barreira de segurança.
- **Concorrência:** a mudança de status usa `select_for_update` dentro de uma transação, para que dois atendentes não alterem o mesmo chamado ao mesmo tempo.
- **Isolamento de dados:** o solicitante recebe `404`, e não `403`, ao tentar abrir chamado de outra pessoa. Assim, ele não fica sabendo que o chamado existe.
- **Consultas eficientes:** `select_related` na listagem evita o problema de N+1 consultas, e há índice em `(status, prazo_sla)` para o filtro de SLA.

## Testes

```bash
cd backend && python manage.py test
```

São 13 testes cobrindo cálculo de SLA, fluxo completo, transições inválidas, isolamento entre solicitantes, notas internas, permissões do painel e a carga de dados de demonstração.

## Roadmap

- [ ] Notificações por e-mail quando o status muda
- [ ] Anexos (prints de tela)
- [ ] Pesquisa de satisfação ao fechar o chamado

---

<div align="center">
Feito por <a href="https://www.linkedin.com/in/joaovictorgenuino/">João Victor Genuino</a> · Licença MIT · Todos os dados de demonstração são fictícios
</div>
