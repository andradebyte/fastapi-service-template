# fastapi-service-template

Modelo de serviço Python (FastAPI + Postgres) com login delegado a uma API de autenticação. Copie, troque o nome e o recurso de exemplo (`users`) pelo seu.

## O que já vem pronto

- **FastAPI** com `/docs`, `/redoc` e `/openapi.json` desligados e `/health` público.
- **Login por uma API de autenticação** (`AUTH_API_URL`; precisa responder `GET /me` com `{id, email, name, role}`): todas as rotas de `/admin` exigem usuário logado, com papéis (`admin` escreve, `operator` lê),
  proteção CSRF e bloqueio (503) se a API de autenticação estiver fora. Veja [`docs/autenticacao.md`](docs/autenticacao.md).
- **Postgres com Piccolo:** modelo, migração inicial e pool de conexões. As migrações rodam ao subir o contêiner.
- **Exemplos:** usuários (rota, serviço, repositório e e-mail de boas-vindas) e uma chamada a LLM (provider e serviço).
- **Docker** (`docker/` e `docker-compose.yml`), usuário sem privilégios, e testes (`pytest`) sem rede e sem banco.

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

## O que é cada pasta

```
main.py                 ponto de entrada
piccolo_conf.py         configuração do Piccolo (migrações)
docker-compose.yml      serviço + Postgres
configs/                configuração
routes/                 camada HTTP
services/               regras de negócio
providers/              integrações externas
database/               banco de dados
schemas/                entrada e saída da API
utils/                  funções pequenas e reutilizáveis
errors/                 exceções e o mapeamento para HTTP
docker/                 Dockerfile e Dockerfile.dockerignore
docs/                   documentação
test/                   testes
```

| Pasta | O que tem | O que **não** entra |
|---|---|---|
| `main.py` | Cria o app, liga o pool do banco ao subir e fecha ao parar, registra os tratadores de erro e as rotas, expõe `/` e `/health` | Regra de negócio e rotas de verdade |
| `configs/` | `config.py` (`Settings`, lidas do `.env`), `logger.py`, `timezone.py` | Valores secretos escritos no código |
| `routes/` | `admin.py` (agrupa tudo em `/admin` com login e CSRF), `security.py` (login, papéis, CSRF), `users.py` (exemplo). Cada rota valida a entrada, exige o papel e chama **um serviço** | Regra de negócio e acesso direto ao banco |
| `services/` | Regras: `auth.py`, `users.py` e `llm.py`. Um serviço valida, chama os **providers** e os **repositórios** e decide o que fazer com o resultado | Detalhes de HTTP (status, cabeçalhos) e SQL |
| `providers/` | Quem conversa com algo de fora: `auth_api.py` (API de autenticação), `mailer.py` (e-mail, exemplo), `llm.py` (modelo de linguagem). Traduz falhas externas em erros nossos | Regra de negócio e banco |
| `database/` | `connection.py` (pool), `piccolo_app.py` (registro das tabelas), `models/` (tabelas), `repositories/` (consultas), `migrations/` | Regra de negócio |
| `schemas/` | Modelos Pydantic do que entra e sai pela API (`user.py`) | Modelos de tabela (esses ficam em `database/models/`) |
| `utils/` | Funções puras e pequenas (`text.py`), sem banco nem rede | Qualquer coisa que dependa de configuração ou de I/O |
| `errors/` | Uma exceção por situação (`NotFound`, `Conflict`, `Forbidden`...) e o `handlers.py`, que decide o status HTTP de cada uma | Lógica de decisão |
| `docker/` | `Dockerfile` e `Dockerfile.dockerignore` | Segredos |
| `test/` | Testes sem rede e sem banco, com repositórios e providers de mentira | Chamadas reais a serviços externos |

### Como as camadas se falam

```
rota ──▶ serviço ──▶ provider    (API externa: autenticação, e-mail, LLM)
                └──▶ repositório ──▶ modelo ──▶ Postgres
```

Cada camada só conhece a de baixo. No exemplo, `UserService.create` valida os dados, confere e-mail repetido no `UserRepository`, salva e chama o
`MailerProvider`; se o e-mail falhar, o cadastro continua (o usuário já foi salvo).

## Decisões de projeto

- **Camadas separadas (rota, serviço, provider, repositório).** Cada uma muda por um motivo só: trocar a API de e-mail mexe só em `providers/`,
  trocar o banco mexe só em `database/`, e uma regra nova mexe só em `services/`. Também deixa tudo testável com peças de mentira.
- **A rota é fina; a regra fica no serviço.** A rota só converte entrada e erro em HTTP. Assim a mesma regra pode ser reusada (por outra rota,
  por uma tarefa agendada) sem copiar código.
- **O repositório não tem regra de negócio, e o serviço é quem chama provider e repositório.** O repositório só lê e grava. Quem junta
  "confere no banco, salva, avisa por e-mail" é o serviço, num lugar fácil de achar e de testar.
- **Providers traduzem falhas externas em erros nossos.** `LLMProvider` e `AuthAPIProvider` nunca deixam escapar o erro cru da biblioteca:
  viram `LLMUnavailable` ou `AuthUnavailable`, que o `errors/handlers.py` responde como 503 sem expor detalhes (o texto de erro de uma API pode trazer pedaços da chave).
- **Quem não consegue verificar o login, bloqueia.** Se a API de autenticação cai, responde 503, nunca libera. Mais seguro do que deixar passar.
- **Nada de usuários, senhas ou sessões aqui.** O serviço pergunta à API de autenticação quem é o usuário a cada requisição (sem cache), então sair,
  trocar o papel ou desativar alguém vale na hora. Só o cookie de sessão e o `Authorization` são repassados; os outros cookies do navegador nunca saem.
- **Escrita exige o papel `admin`; qualquer usuário logado lê.** Para mudar, troque o `require_role(...)` da rota.
- **Proteção CSRF em toda escrita.** Como o cookie de sessão vai para qualquer origem, `POST`, `PUT`, `PATCH` e `DELETE` conferem de onde vieram.
- **`/docs`, `/redoc` e `/openapi.json` desligados.** Não mostramos o mapa da API; `/health` continua público para os health checks.
- **Erros são exceções nossas, mapeadas em um lugar só (`errors/handlers.py`).** Os serviços levantam `NotFound`, `Conflict` etc. sem saber de HTTP, e o status
  fica em um arquivo só.
- **Segredos só no `.env`, lido por `env_file`.** Nada de senha no `docker-compose.yml` nem no código; o `.env` não vai para o git e o `.env.example` mostra o que preencher.
- **Um banco e um usuário só para este serviço.** Se o serviço for comprometido, o estrago não passa dele.
- **Arquivos do Docker dentro do projeto (`docker/`).** Cada serviço leva o seu Dockerfile junto, e o `Dockerfile.dockerignore` fica ao lado do Dockerfile
  (convenção do BuildKit), mantendo `.env`, testes e docs fora da imagem.
- **Migrações do Piccolo rodam ao subir o contêiner** (`piccolo migrations forwards`), e a porta só é publicada em `127.0.0.1`. Para expor, passe por um gateway.
- **Contêiner sem root.** O `Dockerfile` cria um usuário sem privilégios e roda com ele.
- **Sem `__init__.py`.** As pastas são importadas como pacotes de namespace (`pythonpath = .` no `pytest.ini`), menos arquivo para manter.
- **Testes sem rede e sem banco.** Repositórios e providers de mentira (e o SDK da OpenAI apontado para um servidor falso) conferem a regra e o formato das chamadas.
  Não substituem um teste com o banco e a API reais.
- **Dependências com versão fixa** (`requirements.txt`): o build de hoje é igual ao de amanhã.

## Começar um serviço novo

1. Copie a pasta e troque o nome (título em `main.py`, README, `app_name="template"` em `database/piccolo_app.py` e no `CMD` do `docker/Dockerfile`).
2. Troque `users` pelo seu recurso: `database/models/`, `database/repositories/`, `services/`, `routes/`, `schemas/` e os testes.
3. Gere a migração: `piccolo migrations new <app_name> --auto` (apague a migração do exemplo antes, se ainda não foi aplicada).
4. Variáveis novas vão em `configs/config.py` e no `.env.example`.
5. No compose da plataforma, use um banco e um usuário só do serviço e `env_file` apontando para o `.env` dele.
