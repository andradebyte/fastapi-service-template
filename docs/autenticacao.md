# Autenticação

Todas as rotas de `/admin` exigem um usuário logado na **API de autenticação**. O serviço não guarda usuários, senhas nem sessões:
a cada requisição ele pergunta à API de autenticação quem é o usuário (`GET /me`) e confere o papel.

## Como funciona

```
Navegador ──(cookie __Host-sid)──▶ nginx ──▶ o serviço /admin/...
                                                  │
                                                  └─ GET /me (com o mesmo cookie) ──▶ API de autenticação
                                                     200 {id, email, name, role}  |  401
```

- O painel e o serviço ficam no mesmo domínio (nginx): o navegador manda o cookie de sessão também para `/<prefixo-do-serviço>/admin/...`.
- O serviço repassa à API de autenticação **só** o cookie de sessão (`__Host-sid`, ou `sid` em HTTP sem TLS) ou o `Authorization: Bearer`.
  Outros cookies do navegador nunca saem do serviço. Também repassa o `X-Forwarded-For`, para o limite de requisições da API de autenticação
  contar por usuário final e não pelo IP do serviço.
- Não há cache: sair do painel, trocar o papel ou desativar um usuário vale na próxima requisição.

## Regras

| Situação | Resposta |
|---|---|
| Sem credencial, inválida, expirada ou usuário desativado | `401` |
| Logado, mas sem o papel exigido | `403` |
| API de autenticação fora do ar, lenta (3 s), com erro ou resposta inesperada | `503` (**o serviço bloqueia, nunca libera**) |
| Escrita (`POST`, `PUT`, `PATCH`, `DELETE`) vinda de outro site | `403` (proteção contra CSRF) |

Papéis, em `routes/`: qualquer usuário logado **lê**; só `admin` **escreve**. Para mudar a regra de uma rota,
troque o `require_role(...)` dela.

## CSRF

O cookie de sessão é enviado pelo navegador a qualquer origem, então toda escrita confere de onde veio: `Sec-Fetch-Site`
(`same-origin` passa), ou, sem ele, o `Origin` precisa ser igual ao `Host`. Clientes sem navegador (sem `Origin`) passam.
O nginx repassa o `Host` com a porta (`$http_host`) para essa comparação funcionar.

## Configuração

- `AUTH_API_URL` (no `.env`): endereço interno da API de autenticação, ex.: `http://auth-api:3000`.
- `/docs`, `/redoc` e `/openapi.json` estão desligados. `/health` continua público.
- No gateway (nginx), exponha só o que for preciso (ex.: `/<prefixo>/health` e `/<prefixo>/admin/`) e devolva 404 para o resto.

## Código

| Arquivo | Papel |
|---|---|
| `providers/auth_api.py` | Chama `GET /me` e valida a resposta |
| `services/auth.py` | Decide: autenticado, papel permitido |
| `routes/security.py` | Dependências do FastAPI: `current_user`, `require_role`, `csrf_guard` |
| `errors/` | `Unauthorized` (401), `Forbidden` (403), `AuthUnavailable` (503) |
