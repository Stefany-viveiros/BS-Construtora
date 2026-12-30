# BS Construtora

Aplicação web institucional para apresentação de serviços e recebimento de solicitações de orçamento, acompanhada de uma API REST e de um painel administrativo para gestão inicial dos atendimentos.

[![CI](https://github.com/Stefany-viveiros/BS-Construtora/actions/workflows/ci.yml/badge.svg)](https://github.com/Stefany-viveiros/BS-Construtora/actions/workflows/ci.yml)
![React](https://img.shields.io/badge/React-Frontend-149eca)
![Python](https://img.shields.io/badge/Python-Backend-3776ab)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)
![License](https://img.shields.io/badge/License-A definir-lightgrey)

> **Status do projeto:** em desenvolvimento. O fluxo de solicitação de orçamento, a API, a autenticação administrativa e os recursos iniciais de acompanhamento estão implementados na branch de desenvolvimento. Deploy e preparação completa para produção ainda não fazem parte da entrega concluída.

## Sobre o projeto

O BS Construtora reúne a presença institucional da empresa e um fluxo digital para centralizar solicitações de orçamento. O visitante pode conhecer os serviços e enviar os dados iniciais do projeto. A equipe administrativa pode acessar as solicitações em uma área restrita, consultar detalhes, atualizar o andamento e acompanhar o histórico de status.

O projeto está organizado em duas aplicações integradas:

- **Frontend:** interface web desenvolvida com React e Vite.
- **Backend:** API REST desenvolvida com FastAPI, responsável pela validação, persistência e autenticação.

## Funcionalidades

### Site institucional
- Apresentação de serviços e informações institucionais.
- Formulário para envio de solicitações de orçamento.
- Integração com a API para registrar os dados enviados.
- Atalho de contato por WhatsApp configurável por variável de ambiente.

### Painel administrativo
- Autenticação administrativa com token JWT.
- Limitação temporária de tentativas no formulário público e no login administrativo.
- Listagem paginada de solicitações.
- Busca por nome e filtros por tipo de projeto, cidade e status.
- Consulta detalhada e edição dos dados de cada solicitação.
- Atualização do status do atendimento.
- Histórico de alterações de status com data, responsável e observação.
- Registro independente e mínimo de exclusões administrativas, sem copiar dados pessoais do cliente.

### Fluxo de atendimento

Os status disponíveis para uma solicitação são:

| Status | Descrição |
|---|---|
| Recebido | Solicitação registrada pelo site. |
| Em análise | Informações em avaliação pela equipe. |
| Em negociação | Atendimento em fase de alinhamento com o cliente. |
| Aprovado | Proposta aprovada. |
| Concluído | Atendimento finalizado. |
| Cancelado | Solicitação encerrada sem continuidade. |

Cada mudança de status gera um registro no histórico. A criação de uma solicitação também registra o recebimento inicial pelo sistema.

## Tecnologias

| Camada | Tecnologias |
|---|---|
| Interface | React, Vite, JavaScript e CSS |
| Ícones | Lucide React |
| API | Python e FastAPI |
| Validação de dados | Pydantic |
| Persistência | SQLAlchemy e SQLite (ambiente local padrão) |
| Autenticação | JWT e hash de senha Argon2 |
| Qualidade | Pytest e GitHub Actions |

## Arquitetura e estrutura

O frontend consome a API por HTTP. A API valida os dados recebidos, aplica as regras de acesso e persiste as informações no banco de dados.

```text
BS-Construtora/
├── .github/
│   └── workflows/
│       └── ci.yml
├── backend/
│   ├── routes/
│   │   ├── auth.py
│   │   └── orcamentos.py
│   ├── tests/
│   ├── database.py
│   ├── database_migrations.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── security.py
│   └── requirements*.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── AdminApp.jsx
│   │   ├── admin.css
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── .env.example
│   └── package.json
├── package.json
└── README.md
```

## Executar localmente

### Requisitos

- Git
- Node.js 22
- npm
- Python 3.12 ou superior

### 1. Obter o código e instalar dependências do frontend

```bash
git clone https://github.com/Stefany-viveiros/BS-Construtora.git
cd BS-Construtora
npm ci
```

Crie o arquivo `frontend/.env` usando `frontend/.env.example` como referência:

```env
VITE_API_URL=http://localhost:8000
VITE_WHATSAPP_NUMBER=
```

`VITE_WHATSAPP_NUMBER` é opcional. Quando configurado, informe o número real com DDI e DDD, somente dígitos.

### 2. Configurar o backend

Em outro terminal, na raiz do repositório:

```bash
cd backend
python -m venv .venv
```

Ative o ambiente virtual.

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**Linux, macOS ou Git Bash**
```bash
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements-dev.txt
```

Crie `backend/.env` com base em `backend/.env.example`:

```env
APP_ENV=development
PORT=8000
FRONTEND_URL=http://localhost:5173
# FRONTEND_URLS=https://seu-dominio.com,https://www.seu-dominio.com
DATABASE_URL=sqlite:///./data/construtora.db
SECRET_KEY=SUBSTITUA_POR_UMA_CHAVE_ALEATORIA_FORTE
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=SUBSTITUA_PELO_HASH_ARGON2_DA_SENHA
```

Gere uma chave secreta e um hash Argon2 para uso local:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from pwdlib import PasswordHash; print(PasswordHash.recommended().hash('SUA_SENHA'))"
```

Substitua os valores de exemplo no arquivo `.env`. Não utilize a senha em texto puro em `ADMIN_PASSWORD_HASH`.

Inicie a API a partir da pasta `backend/`:

```bash
uvicorn main:app --reload
```

### 3. Iniciar o frontend

Na raiz do repositório:

```bash
npm run dev
```

Endereços locais padrão:

- Site: http://localhost:5173
- Painel administrativo: http://localhost:5173/admin
- API: http://localhost:8000
- Documentação interativa da API: http://localhost:8000/docs
- Verificação de saúde: http://localhost:8000/api/health

O frontend e o backend devem estar em execução simultaneamente.

## API

A documentação OpenAPI também fica disponível em `/docs` quando a API está ativa.

| Método | Endpoint | Acesso | Descrição |
|---|---|---|---|
| GET | `/api/health` | Público | Verifica a disponibilidade da API. |
| GET | `/api/servicos` | Público | Retorna a lista de serviços. |
| POST | `/api/auth/login` | Público | Autentica o administrador e retorna um token. |
| POST | `/api/orcamentos` | Público | Registra uma solicitação de orçamento. |
| GET | `/api/orcamentos` | Administrador | Lista solicitações com paginação e filtros. |
| GET | `/api/orcamentos/{id}` | Administrador | Consulta os dados de uma solicitação. |
| PUT | `/api/orcamentos/{id}` | Administrador | Atualiza os dados de uma solicitação. |
| PATCH | `/api/orcamentos/{id}/status` | Administrador | Atualiza o status e registra a alteração. |
| GET | `/api/orcamentos/{id}/historico` | Administrador | Consulta o histórico de atendimento. |
| GET | `/api/orcamentos/auditoria` | Administrador | Consulta eventos mínimos de auditoria, inclusive exclusões. |
| DELETE | `/api/orcamentos/{id}` | Administrador | Exclui uma solicitação. |

A listagem administrativa aceita os parâmetros `page`, `limit`, `busca`, `tipo`, `cidade`, `status`, `data_inicio` e `data_fim` (datas no formato `YYYY-MM-DD`). As rotas administrativas exigem o cabeçalho `Authorization: Bearer <token>`.

## Testes e integração contínua

Execute os testes do backend com o ambiente virtual ativo, dentro da pasta `backend/`:

```bash
pytest -q tests
```

Execute a compilação do frontend na raiz:

```bash
npm run build
```

O GitHub Actions executa automaticamente:

- Instalação das dependências e build do frontend.
- Instalação das dependências de desenvolvimento e testes do backend.

O workflow é acionado em pushes para `main` e branches `feat/**`, além de pull requests direcionados à `main`.

## Segurança e configuração

- Segredos devem existir somente em variáveis de ambiente ou no gerenciador de secrets do ambiente de execução.
- Não versione arquivos `.env`, senhas, tokens ou chaves privadas.
- Configure `FRONTEND_URL` ou `FRONTEND_URLS` (lista separada por vírgulas) somente com as origens autorizadas do frontend, no formato `https://dominio.com`, sem caminhos, credenciais ou curingas. Em produção, a API rejeita origens HTTP e endereços locais.
- Em produção, defina `APP_ENV=production`. A API exige uma `SECRET_KEY` forte (mínimo de 32 bytes) e um `ADMIN_PASSWORD_HASH` Argon2 configurado.
- A API adiciona cabeçalhos básicos de proteção (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` e `Cache-Control: no-store`). Em `APP_ENV=production`, também envia HSTS (`Strict-Transport-Security`) e desativa Swagger, ReDoc e o endpoint OpenAPI públicos. O servidor de hospedagem ainda deve configurar HTTPS e uma política CSP adequada ao frontend.
- Utilize HTTPS e uma chave JWT forte e exclusiva fora do ambiente local.
- O SQLite é a configuração padrão para desenvolvimento. Antes de operar em produção, avalie um banco gerenciado e persistente.
- O limitador atual protege o formulário público (5 envios/minuto por IP) e o login (5 tentativas/15 minutos por IP) em cada processo da API. É uma proteção inicial em memória; em produção com múltiplas instâncias, substitua por um limitador compartilhado (por exemplo, Redis) e configure proxy confiável antes de usar IP encaminhado.
- Antes de disponibilizar publicamente, implemente e valide proteção adicional contra spam, backups, monitoramento e política de retenção de dados.
- Utilize somente imagens, depoimentos, métricas e informações comerciais reais e autorizadas. Imagens ilustrativas não devem ser apresentadas como registros de obras executadas.

## Roadmap

### Em desenvolvimento
- [x] Filtros por intervalo de datas na listagem administrativa.
- [x] Edição dos dados da solicitação pelo painel administrativo.
- [x] Confirmação explícita antes de excluir uma solicitação.
- [ ] Política de retenção e exportação controlada da trilha de auditoria (registro mínimo de exclusões já implementado).
- [ ] Notificações de novas solicitações.
- [ ] Testes de integração ponta a ponta.

### Evolução do produto
- [ ] Cadastro e gestão de clientes.
- [ ] Associação entre clientes, solicitações e obras.
- [ ] Cadastro e acompanhamento de obras.
- [ ] Etapas, cronogramas e progresso das obras.
- [ ] Área autenticada do cliente.

### Operação e publicação
- [ ] Estratégia formal e versionada de migrações de banco.
- [ ] Deploy de homologação e produção.
- [ ] Backups, monitoramento e documentação operacional.
- [ ] Política de privacidade e adequação à LGPD.

## Autoria

Desenvolvido por **Stefany Viveiros Barboza**.

- GitHub: [@Stefany-viveiros](https://github.com/Stefany-viveiros)
- Repositório: [BS-Construtora](https://github.com/Stefany-viveiros/BS-Construtora)
