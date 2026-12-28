# BS Construtora

Aplicação web institucional da BS Construtora, com formulário público de solicitação de orçamento, API FastAPI e painel administrativo protegido.

> **Status:** site institucional, captação de solicitações, autenticação JWT e painel administrativo inicial estão implementados na branch de desenvolvimento. O painel oferece listagem paginada, busca por nome e visualização detalhada. Gestão de status/histórico, clientes, obras e deploy ainda estão pendentes. Não utilizar em produção antes das configurações e validações descritas neste documento.

## Visão geral

- **Frontend:** React, Vite e Lucide React.
- **Backend:** Python, FastAPI, Pydantic e SQLAlchemy.
- **Banco local padrão:** SQLite.
- **Autenticação administrativa:** JWT com hash de senha Argon2 via `pwdlib`.
- **Painel administrativo:** `/admin`, com listagem paginada, busca e detalhes de solicitações. O token é mantido em `sessionStorage` durante a sessão da aba.
- **Imagens do site:** referências visuais ilustrativas; não devem ser interpretadas como comprovação de obras executadas pela empresa.

## Estrutura

```text
BS-Construtora/
├── .github/workflows/ci.yml
├── backend/
│   ├── routes/
│   │   ├── auth.py
│   │   └── orcamentos.py
│   ├── tests/
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── security.py
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── public/images/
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

## Pré-requisitos

- Git
- Node.js 22 ou versão compatível com o Vite instalado
- npm
- Python 3.12 ou superior

## Configurar o frontend

Na raiz do repositório:

```bash
npm ci
```

Crie `frontend/.env` com base em `frontend/.env.example`:

```env
VITE_API_URL=http://localhost:8000
VITE_WHATSAPP_NUMBER=
```

O número do WhatsApp deve ser o contato real da empresa, com DDI e DDD, somente dígitos. Se permanecer vazio, o atalho não será exibido. Não utilize números fictícios.

Inicie o frontend:

```bash
npm run dev
```

O Vite normalmente disponibiliza o site em `http://localhost:5173`. Com a API e as credenciais administrativas configuradas, o painel pode ser acessado em `http://localhost:5173/admin`.

Build de produção:

```bash
npm run build
```

## Configurar o backend

Abra outro terminal:

```bash
cd backend
python -m venv .venv
```

Ative o ambiente virtual:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**Git Bash**
```bash
source .venv/Scripts/activate
```

Instale as dependências:

```bash
pip install -r requirements-dev.txt
```

Crie `backend/.env` com base em `backend/.env.example`. Configure:

- `SECRET_KEY`: chave aleatória forte e exclusiva para o ambiente.
- `ADMIN_USERNAME`: usuário administrativo.
- `ADMIN_PASSWORD_HASH`: hash Argon2 da senha, nunca a senha em texto puro.
- `DATABASE_URL`: URL do banco; o padrão local utiliza SQLite.
- `FRONTEND_URL`: origem autorizada pelo CORS.

Para gerar chave e hash localmente:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from pwdlib import PasswordHash; print(PasswordHash.recommended().hash('TROQUE_PELA_SUA_SENHA'))"
```

Copie os resultados para o arquivo `.env`. Não compartilhe nem faça commit desse arquivo.

Inicie a API a partir de `backend/`:

```bash
uvicorn main:app --reload
```

- Health check: `http://localhost:8000/api/health`
- Documentação OpenAPI: `http://localhost:8000/docs`

## Endpoints atuais

| Método | Endpoint | Acesso | Finalidade |
|---|---|---|---|
| GET | `/api/health` | Público | Verificar disponibilidade da API |
| GET | `/api/servicos` | Público | Listar serviços |
| POST | `/api/auth/login` | Público | Autenticação administrativa |
| POST | `/api/orcamentos` | Público | Receber solicitação de orçamento |
| GET | `/api/orcamentos` | Administrador | Listar, pesquisar, filtrar e paginar solicitações |
| GET | `/api/orcamentos/{id}` | Administrador | Consultar detalhes de uma solicitação |
| PUT | `/api/orcamentos/{id}` | Administrador | Atualizar dados de uma solicitação |
| DELETE | `/api/orcamentos/{id}` | Administrador | Excluir solicitação |

As rotas administrativas exigem token Bearer válido. O cadastro público permanece aberto para permitir a captação de solicitações pelo site.

## Testes e qualidade

Backend (com o ambiente virtual ativo, dentro de `backend/`):

```bash
pytest -q tests
```

Frontend (na raiz):

```bash
npm ci
npm run build
```

O GitHub Actions executa build do frontend e testes do backend em pushes para `main` e branches `feat/**`, além de pull requests direcionados à `main`.

## Cuidados antes de produção

- Configure secrets e variáveis de ambiente no provedor; não publique arquivos `.env`.
- Utilize HTTPS e chave JWT forte e exclusiva.
- Configure `FRONTEND_URL` com a origem real do site.
- Utilize banco persistente gerenciado para produção; SQLite local não é recomendado para múltiplas instâncias.
- Implemente rate limiting e proteção anti-spam no endpoint público.
- Configure backups, logs, monitoramento e política de retenção de dados pessoais.
- Publique somente imagens, métricas, depoimentos, contatos e informações comerciais verificadas e autorizadas.
- Faça revisão de segurança e testes em homologação antes de liberar o sistema.

## Roadmap

### Captação e administração
- [x] Formulário público integrado à API.
- [x] Persistência inicial de solicitações.
- [x] Proteção das rotas administrativas de orçamento.
- [x] Validação de cidade personalizada.
- [x] Login administrativo integrado ao JWT.
- [x] Listagem paginada e busca por nome.
- [x] Visualização detalhada de solicitações.
- [x] Edição de status e histórico de atendimento, com registro do responsável e observação.
- [x] Filtros administrativos por cidade e tipo de projeto.
- [x] Filtro por situação/status.
- [ ] Filtros por data.
- [ ] Notificações de novas solicitações.
- [ ] Exclusão com confirmação e trilha de auditoria.

### Clientes e obras
- [ ] Cadastro e gestão de clientes.
- [ ] Associação de clientes a solicitações.
- [ ] Cadastro e gestão de obras.
- [ ] Etapas, cronograma e atualização de progresso.
- [ ] Área autenticada do cliente.

### Entrega e operação
- [x] Pipeline inicial de CI.
- [x] Testes automatizados para autenticação, listagem, filtros, detalhes e operações CRUD de orçamento.
- [ ] Testes de integração ponta a ponta e cobertura dos fluxos críticos.
- [ ] Migrações de banco de dados.
- [ ] Deploy de homologação e produção.
- [ ] Backups, monitoramento e documentação operacional.
- [ ] Política de privacidade e adequação à LGPD.

## Desenvolvimento

Projeto desenvolvido por **Stefany Viveiros**.
