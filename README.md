# fastapi-service-template

Modelo de serviço Python (FastAPI + Postgres) com login delegado a uma API de autenticação. Copie, troque o nome e o recurso de exemplo (`users`) pelo seu.

## O que já vem pronto

- **FastAPI** com `/docs`, `/redoc` e `/openapi.json` desligados e `/health` público.
- **Login por uma API de autenticação** (`AUTH_API_URL`; precisa responder `GET /me` com `{id, email, name, role}`): todas as rotas de `/admin` exigem usuário logado (`GET /me`), com papéis (`admin` escreve, `operator` lê),
  proteção CSRF e bloqueio (503) se a API de autenticação estiver fora. Veja [`docs/autenticacao.md`](docs/autenticacao.md).
- **Postgres com Piccolo:** modelo, migração inicial e pool de conexões. As migrações rodam ao subir o contêiner.
- **Docker** (`docker/`), usuário sem privilégios, e testes (`pytest`) sem rede e sem banco.

## Estrutura

```
main.py                 app FastAPI, erros, rotas e ciclo de vida
configs/                Settings (.env), logger, fuso
routes/                 admin.py (agrupa /admin), security.py (login, papéis, CSRF), users.py (exemplo)
services/               regras: auth.py, users.py (exemplo: valida, usa o repositório e chama o provider) e llm.py (valida a pergunta e chama o provider do LLM)
database/               connection.py, piccolo_app.py, models/, repositories/, migrations/
providers/              integrações externas: auth_api.py (API de autenticação), mailer.py (e-mail, exemplo), llm.py (chamada ao modelo de linguagem)
schemas/                modelos de entrada e saída (user.py)
utils/                  funções pequenas e reutilizáveis, sem dependência de banco nem de rede (text.py)
errors/                 exceções e o mapeamento para HTTP (404, 401, 403, 409, 503)
docker/                 Dockerfile e Dockerfile.dockerignore
test/                   testes
```

Camadas: **rota → serviço → (provider e repositório) → modelo**. A rota só valida a entrada e o papel; a regra fica no serviço, que chama os
**providers** (APIs e serviços externos) e os **repositórios** (banco); o repositório não tem regra de negócio. No exemplo, `UserService.create`
valida os dados, confere e-mail repetido no `UserRepository`, salva e chama o `MailerProvider` (falha de e-mail não desfaz o cadastro).

## Como usar

Com Docker (serviço + Postgres, em `127.0.0.1:8000`):

```bash
cp .env.example .env          # troque a senha (POSTGRES_PASSWORD e DATABASE_URL) e o AUTH_API_URL
docker compose up -d --build
```

Sem Docker:

```bash
cp .env.example .env          # preencha DATABASE_URL (host localhost) e AUTH_API_URL
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
set -a && . ./.env && set +a  # o piccolo_conf.py lê DATABASE_URL do ambiente
.venv/bin/piccolo migrations forwards template
.venv/bin/uvicorn main:app --reload
.venv/bin/pytest
```

## Começar um serviço novo

1. Copie a pasta e troque o nome (título em `main.py`, README, `app_name="template"` em `database/piccolo_app.py` e no `CMD` do `docker/Dockerfile`).
2. Troque `users` pelo seu recurso: `database/models/`, `database/repositories/`, `services/`, `routes/`, `schemas/` e os testes.
3. Gere a migração: `piccolo migrations new <app_name> --auto` (apague a migração do exemplo antes, se ainda não foi aplicada).
4. Variáveis novas vão em `configs/config.py` e no `.env.example`.
5. No compose da plataforma, use um banco e um usuário só do serviço e `env_file` apontando para o `.env` dele.
