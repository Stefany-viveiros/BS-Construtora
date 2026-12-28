# BS Construtora

Aplicação web institucional da BS Construtora, com formulário público de orçamento, API FastAPI e painel administrativo inicial.

> **Status:** site institucional, captação de orçamentos, autenticação administrativa e primeira versão do painel de solicitações implementados na branch de desenvolvimento. Gestão completa de clientes/obras, notificações e deploy ainda não estão concluídos. O sistema precisa de configuração e validação local antes de produção.

## Visão geral

- **Frontend:** React, Vite e Lucide React.
- **Backend:** Python, FastAPI, Pydantic e SQLAlchemy.
- **Banco local padrão:** SQLite.
- **Autenticação administrativa:** JWT e hash de senha Argon2 via `pwdlib`.\n- **Painel administrativo inicial:** login em `/admin`, consulta paginada e busca de solicitações; o token é mantido em `sessionStorage` durante a sessão da aba.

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
│   ├── src/\n│   │   ├── AdminApp.jsx\n│   │   └── admin.css
│   ├── .env.example
│   └── package.json
├── package.json
└── README.md
```

## Pré-requisitos

- Git
- Node.js 22 ou compatível com a versão do Vite instalada
- Python 3.12 ou superior
- npm

## Configurar o frontend

No terminal, na raiz do repositório:

```bash
npm ci
```

Crie `frontend/.env` usando `frontend/.env.example` como referência:

```env
VITE_API_URL=http://localhost:8000
VITE_WHATSAPP_NUMBER=
```

O número do WhatsApp deve ser informado com DDI e DDD, somente dígitos. Se ficar vazio, o atalho de WhatsApp não será exibido. Não use número de exemplo em produção.

Inicie o frontend:

```bash
npm run dev
```

O Vite normalmente disponibiliza o site em `http://localhost:5173`.\n\nCom a API em execução e as credenciais administrativas configuradas, o painel inicial pode ser acessado em `http://localhost:5173/admin`.

Gere o build:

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

Crie `backend/.env` a partir de `backend/.env.example`. Configure valores exclusivos para seu ambiente:

- `SECRET_KEY`: chave aleatória forte para assinatura JWT.
- `ADMIN_USERNAME`: usuário administrativo.
- `ADMIN_PASSWORD_HASH`: hash Argon2 da senha administrativa, nunca a senha em texto puro.
- `DATABASE_URL`: URL do banco. O padrão local usa SQLite.
- `FRONTEND_URL`: origem permitida pelo CORS.

Para gerar uma chave e um hash localmente:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from pwdlib import PasswordHash; print(PasswordHash.recommended().hash('TROQUE_PELA_SUA_SENHA'))"
```

Copie os resultados para o arquivo `.env`. Não compartilhe nem faça commit desse arquivo.

Inicie a API a partir da pasta `backend`:

```bash
uvicorn main:app --reload
```

- Health check: `http://localhost:8000/api/health`
- Documentação interativa: `http://localhost:8000/docs`

## Endpoints atuais

| Método | Endpoint | Acesso | Finalidade |
|---|---|---|---|
| GET | `/api/health` | Público | Verificar disponibilidade da API |
| GET | `/api/servicos` | Público | Listar serviços |
| POST | `/api/auth/login` | Público | Autenticação administrativa |
| POST | `/api/orcamentos` | Público | Receber solicitação de orçamento |
| GET | `/api/orcamentos` | Administrador | Listar e filtrar solicitações |
| GET | `/api/orcamentos/{id}` | Administrador | Consultar solicitação |
| PUT | `/api/orcamentos/{id}` | Administrador | Atualizar solicitação |
| DELETE | `/api/orcamentos/{id}` | Administrador | Excluir solicitação |

As rotas de consulta, atualização e exclusão de orçamentos exigem token Bearer de administrador. A criação de orçamento é pública para permitir captação de novos contatos.

## Testes e qualidade

Com o ambiente virtual ativo e a partir da pasta `backend`:

```bash
pytest -q tests
```

Na raiz do repositório, valide o build:

```bash
npm ci
npm run build
```

O workflow do GitHub Actions executa o build do frontend e os testes do backend em pushes para `main`/branches `feat/**` e em pull requests para `main`.

## Cuidados antes de produção

- Configure secrets e variáveis de ambiente no provedor de hospedagem; não publique arquivos `.env`.
- Use HTTPS e uma chave JWT forte e exclusiva.
- Configure `FRONTEND_URL` com a origem real do site.
- Configure um banco gerenciado e persistente; SQLite local não é recomendado para múltiplas instâncias de produção.
- Adicione limitação de requisições e proteção anti-spam ao endpoint público de orçamento.
- Configure backups, logs, monitoramento e política de retenção dos dados pessoais.
- Revise as imagens do site: imagens de banco de imagens devem ser identificadas como ilustrativas, não como obras executadas pela empresa.
- Publique apenas métricas, depoimentos, contatos e informações comerciais verificadas e autorizadas.
- Faça revisão de segurança e testes no ambiente de homologação antes de liberar o sistema.

## Roadmap

### Captação e atendimento
- [x] Formulário público integrado à API.
- [x] Persistência inicial de solicitações.
- [x] Proteção das rotas administrativas de orçamento.
- [x] Validação de cidade personalizada.
- [ ] Notificações de novas solicitações.
- [ ] Status e histórico de atendimento.

### Administração
- [ ] Tela de login integrada ao endpoint JWT.
- [ ] Dashboard com indicadores reais.
- [ ] Gestão de clientes e orçamentos.
- [ ] Permissões e auditoria de ações.

### Obras e clientes
- [ ] Cadastro e gestão de obras.
- [ ] Etapas, cronograma e atualização de progresso.
- [ ] Upload seguro de fotos e documentos.
- [ ] Área autenticada do cliente.
- [ ] Contratos, pagamentos e pós-venda.

### Entrega
- [x] Pipeline inicial de CI.
- [ ] Testes de integração e cobertura dos fluxos críticos.
- [ ] Deploy de homologação e produção.
- [ ] Documentação operacional e política de privacidade/LGPD.

## Desenvolvimento

Projeto desenvolvido por **Stefany Viveiros**.
