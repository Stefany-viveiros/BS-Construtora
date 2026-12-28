import React, { useCallback, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Building2, ClipboardList, LogOut, RefreshCw, Search, ShieldCheck } from 'lucide-react';
import './admin.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const TOKEN_KEY = 'bs_admin_access_token';

function AdminApp() {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY) || '');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [budgets, setBudgets] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);

  const logout = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY);
    setToken('');
    setBudgets([]);
    setTotal(0);
    setPassword('');
  }, []);

  const loadBudgets = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams({ page: String(page), limit: '10' });
      if (search.trim()) params.set('busca', search.trim());
      const response = await fetch(`${API_URL}/api/orcamentos?${params}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.status === 401) {
        logout();
        setError('Sua sessão expirou. Entre novamente.');
        return;
      }
      const data = await response.json();
      if (!response.ok) throw new Error(data?.detail || 'Não foi possível carregar os orçamentos.');
      setBudgets(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message || 'Falha de comunicação com a API.');
    } finally {
      setLoading(false);
    }
  }, [token, page, search, logout]);

  useEffect(() => {
    if (token) loadBudgets();
    // A busca só consulta a API quando o formulário é enviado.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, page]);

  async function handleLogin(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      const body = new URLSearchParams({ username, password });
      const response = await fetch(`${API_URL}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data?.detail || 'Usuário ou senha inválidos.');
      sessionStorage.setItem(TOKEN_KEY, data.access_token);
      setToken(data.access_token);
      setPassword('');
    } catch (err) {
      setError(err.message || 'Não foi possível entrar. Verifique a API.');
    } finally {
      setLoading(false);
    }
  }

  function handleSearch(event) {
    event.preventDefault();
    setPage(1);
    loadBudgets();
  }

  if (!token) {
    return (
      <main className="admin-login-page">
        <form className="admin-login-card" onSubmit={handleLogin}>
          <div className="admin-brand-mark">BS</div>
          <span className="admin-eyebrow">ÁREA RESTRITA</span>
          <h1>Painel administrativo</h1>
          <p>Acesse com as credenciais de administrador da BS Construtora.</p>
          <label>Usuário<input autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} required /></label>
          <label>Senha<input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
          {error && <p className="admin-alert" role="alert">{error}</p>}
          <button className="admin-primary-button" disabled={loading}>{loading ? 'Entrando...' : 'Entrar no painel'}</button>
          <a className="admin-back-link" href="/">Voltar ao site</a>
        </form>
      </main>
    );
  }

  return (
    <main className="admin-page">
      <header className="admin-header">
        <a href="/" className="admin-brand"><span className="admin-brand-mark">BS</span><span><strong>BS Construtora</strong><small>GESTÃO ADMINISTRATIVA</small></span></a>
        <button className="admin-logout" onClick={logout}><LogOut size={17} /> Sair</button>
      </header>
      <section className="admin-content">
        <div className="admin-heading">
          <div><span className="admin-eyebrow">VISÃO GERAL</span><h1>Painel administrativo</h1><p>Acompanhe as solicitações recebidas pelo site.</p></div>
          <button className="admin-refresh" onClick={loadBudgets} disabled={loading}><RefreshCw size={16} /> Atualizar</button>
        </div>
        <div className="admin-stat-grid">
          <article className="admin-stat-card"><span><ClipboardList size={19} /></span><small>ORÇAMENTOS RECEBIDOS</small><strong>{total}</strong></article>
          <article className="admin-stat-card"><span><ShieldCheck size={19} /></span><small>ACESSO</small><strong>Protegido</strong></article>
          <article className="admin-stat-card"><span><Building2 size={19} /></span><small>EMPRESA</small><strong>BS Construtora</strong></article>
        </div>
        <section className="admin-panel">
          <div className="admin-panel-heading"><div><h2>Solicitações de orçamento</h2><p>Dados enviados pelo formulário público.</p></div>
            <form className="admin-search" onSubmit={handleSearch}><Search size={17} /><input aria-label="Buscar cliente" placeholder="Buscar por nome..." value={search} onChange={(e) => setSearch(e.target.value)} /><button>Buscar</button></form>
          </div>
          {error && <p className="admin-alert" role="alert">{error}</p>}
          {loading ? <p className="admin-empty">Carregando solicitações...</p> : budgets.length === 0 ? <p className="admin-empty">Nenhuma solicitação encontrada.</p> : (
            <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Cliente</th><th>Projeto</th><th>Cidade</th><th>Contato</th><th>Recebido em</th></tr></thead><tbody>
              {budgets.map((item) => <tr key={item.id}><td><strong>{item.nome}</strong><small>{item.email || 'E-mail não informado'}</small></td><td>{item.tipo}</td><td>{item.cidade || '—'}</td><td>{item.telefone}</td><td>{item.created_at ? new Date(item.created_at).toLocaleDateString('pt-BR') : '—'}</td></tr>)}
            </tbody></table></div>
          )}
          <div className="admin-pagination"><span>{total} solicitação(ões)</span><div><button disabled={page <= 1 || loading} onClick={() => setPage((value) => value - 1)}>Anterior</button><span>Página {page}</span><button disabled={page * 10 >= total || loading} onClick={() => setPage((value) => value + 1)}>Próxima</button></div></div>
        </section>
        <p className="admin-security-note">A sessão fica armazenada apenas nesta aba do navegador e termina ao sair ou fechar a sessão.</p>
      </section>
    </main>
  );
}

createRoot(document.getElementById('root')).render(<AdminApp />);
