import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Building2, ClipboardList, LogOut, RefreshCw, Search, ShieldCheck, X, Eye, ChevronLeft } from 'lucide-react';
import './admin.css';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const TOKEN_KEY = 'bs_admin_access_token';
const PAGE_SIZE = 10;

async function readResponse(response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = typeof data?.detail === 'string'
      ? data.detail
      : Array.isArray(data?.detail)
        ? data.detail.map((item) => item.msg).filter(Boolean).join(' ')
        : 'Não foi possível concluir a operação.';
    throw Object.assign(new Error(message), { status: response.status });
  }
  return data;
}

function formatDate(value) {
  if (!value) return 'Não informado';
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? 'Não informado'
    : date.toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
}

function AdminApp() {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY) || '');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [budgets, setBudgets] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [appliedSearch, setAppliedSearch] = useState('');
  const [filterType, setFilterType] = useState('');
  const [filterCity, setFilterCity] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [filterStartDate, setFilterStartDate] = useState('');
  const [filterEndDate, setFilterEndDate] = useState('');
  const [appliedType, setAppliedType] = useState('');
  const [appliedCity, setAppliedCity] = useState('');
  const [appliedStatus, setAppliedStatus] = useState('');
  const [appliedStartDate, setAppliedStartDate] = useState('');
  const [appliedEndDate, setAppliedEndDate] = useState('');
  const [page, setPage] = useState(1);
  const [selectedBudget, setSelectedBudget] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState('');
  const [budgetHistory, setBudgetHistory] = useState([]);
  const [selectedStatus, setSelectedStatus] = useState('Recebido');
  const [statusNote, setStatusNote] = useState('');
  const [statusSaving, setStatusSaving] = useState(false);
  const [editingBudget, setEditingBudget] = useState(false);
  const [editForm, setEditForm] = useState({ nome: '', telefone: '', email: '', tipo: 'Residencial', cidade: '', descricao: '' });
  const [editSaving, setEditSaving] = useState(false);
  const [deletingBudget, setDeletingBudget] = useState(false);
  const dialogRef = useRef(null);
  const dialogOpenerRef = useRef(null);
  const detailRequestIdRef = useRef(0);
  const listRequestIdRef = useRef(0);
  const isDialogOpen = Boolean(detailLoading || selectedBudget || detailError);

  function closeBudgetDetails() {
    detailRequestIdRef.current += 1;
    setSelectedBudget(null);
    setBudgetHistory([]);
    setDetailLoading(false);
    setDetailError('');
    setEditingBudget(false);
  }

  const logout = useCallback(() => {
    detailRequestIdRef.current += 1;
    listRequestIdRef.current += 1;
    sessionStorage.removeItem(TOKEN_KEY);
    setToken('');
    setBudgets([]);
    setTotal(0);
    setSelectedBudget(null);
    setBudgetHistory([]);
    setDetailLoading(false);
    setDetailError('');
    setEditingBudget(false);
    setPassword('');
    setAppliedSearch('');
    setSearch('');
    setFilterType('');
    setFilterCity('');
    setFilterStatus('');
    setFilterStartDate('');
    setFilterEndDate('');
    setAppliedType('');
    setAppliedCity('');
    setAppliedStatus('');
    setAppliedStartDate('');
    setAppliedEndDate('');
    setPage(1);
    setError('');
  }, []);

  const loadBudgets = useCallback(async () => {
    if (!token) return;
    const requestId = ++listRequestIdRef.current;
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams({ page: String(page), limit: String(PAGE_SIZE) });
      if (appliedSearch) params.set('busca', appliedSearch);
      if (appliedType) params.set('tipo', appliedType);
      if (appliedCity) params.set('cidade', appliedCity);
      if (appliedStatus) params.set('status', appliedStatus);
      if (appliedStartDate) params.set('data_inicio', appliedStartDate);
      if (appliedEndDate) params.set('data_fim', appliedEndDate);
      const response = await fetch(`${API_URL}/api/orcamentos?${params}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await readResponse(response);
      if (requestId !== listRequestIdRef.current) return;
      setBudgets(Array.isArray(data.items) ? data.items : []);
      setTotal(Number.isFinite(data.total) ? data.total : 0);
    } catch (err) {
      if (requestId !== listRequestIdRef.current) return;
      if (err.status === 401) {
        logout();
        setError('Sua sessão expirou. Entre novamente.');
      } else {
        setError(err.message || 'Falha de comunicação com a API.');
      }
    } finally {
      if (requestId === listRequestIdRef.current) setLoading(false);
    }
  }, [token, page, appliedSearch, appliedType, appliedCity, appliedStatus, appliedStartDate, appliedEndDate, logout]);

  useEffect(() => {
    if (token) loadBudgets();
  }, [token, page, appliedSearch, appliedType, appliedCity, appliedStatus, appliedStartDate, appliedEndDate, loadBudgets]);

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
      const data = await readResponse(response);
      if (!data.access_token) throw new Error('A API não retornou um token de acesso válido.');
      sessionStorage.setItem(TOKEN_KEY, data.access_token);
      setToken(data.access_token);
      setPassword('');
      setPage(1);
      setAppliedSearch('');
    } catch (err) {
      setError(err.message || 'Não foi possível entrar. Verifique a API.');
    } finally {
      setLoading(false);
    }
  }

  function handleSearch(event) {
    event.preventDefault();
    setPage(1);
    setAppliedSearch(search.trim());
    setAppliedType(filterType);
    setAppliedCity(filterCity.trim());
    setAppliedStatus(filterStatus);
    setAppliedStartDate(filterStartDate);
    setAppliedEndDate(filterEndDate);
  }

  async function openBudgetDetails(id) {
    const requestId = ++detailRequestIdRef.current;
    dialogOpenerRef.current = document.activeElement;
    setSelectedBudget(null);
    setBudgetHistory([]);
    setStatusNote('');
    setDetailError('');
    setDetailLoading(true);
    try {
      const response = await fetch(`${API_URL}/api/orcamentos/${id}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await readResponse(response);
      if (requestId !== detailRequestIdRef.current) return;
      setSelectedBudget(data);
      setEditForm({ nome: data.nome || '', telefone: data.telefone || '', email: data.email || '', tipo: data.tipo || 'Residencial', cidade: data.cidade || '', descricao: data.descricao || '' });
      setEditingBudget(false);
      setSelectedStatus(data.status || 'Recebido');
      const historyResponse = await fetch(`${API_URL}/api/orcamentos/${id}/historico`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const historyData = await readResponse(historyResponse);
      if (requestId !== detailRequestIdRef.current) return;
      setBudgetHistory(Array.isArray(historyData) ? historyData : []);
    } catch (err) {
      if (requestId !== detailRequestIdRef.current) return;
      if (err.status === 401) {
        logout();
        setError('Sua sessão expirou. Entre novamente.');
      } else {
        setDetailError(err.message || 'Não foi possível carregar os detalhes.');
      }
    } finally {
      if (requestId === detailRequestIdRef.current) setDetailLoading(false);
    }
  }

  async function deleteBudget() {
    if (!selectedBudget || deletingBudget) return;
    const confirmed = window.confirm(`Deseja realmente excluir a solicitação de ${selectedBudget.nome}? Esta ação não pode ser desfeita.`);
    if (!confirmed) return;
    setDeletingBudget(true);
    setDetailError('');
    try {
      const response = await fetch(`${API_URL}/api/orcamentos/${selectedBudget.id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      await readResponse(response);
      closeBudgetDetails();
      await loadBudgets();
    } catch (err) {
      if (err.status === 401) {
        logout();
        setError('Sua sessão expirou. Entre novamente.');
      } else {
        setDetailError(err.message || 'Não foi possível excluir a solicitação.');
      }
    } finally {
      setDeletingBudget(false);
    }
  }

  async function saveBudgetDetails() {
    if (!selectedBudget || editSaving) return;
    setEditSaving(true);
    setDetailError('');
    try {
      const response = await fetch(`${API_URL}/api/orcamentos/${selectedBudget.id}`, {
        method: 'PUT',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...editForm,
          nome: editForm.nome.trim(),
          telefone: editForm.telefone.trim(),
          email: editForm.email.trim() || null,
          cidade: editForm.cidade.trim() || null,
          descricao: editForm.descricao.trim() || null,
        }),
      });
      const updated = await readResponse(response);
      setSelectedBudget(updated);
      setEditForm({ nome: updated.nome || '', telefone: updated.telefone || '', email: updated.email || '', tipo: updated.tipo || 'Residencial', cidade: updated.cidade || '', descricao: updated.descricao || '' });
      setEditingBudget(false);
      await loadBudgets();
    } catch (err) {
      if (err.status === 401) {
        logout();
        setError('Sua sessão expirou. Entre novamente.');
      } else {
        setDetailError(err.message || 'Não foi possível salvar os dados do orçamento.');
      }
    } finally {
      setEditSaving(false);
    }
  }

  async function saveBudgetStatus() {
    if (!selectedBudget || statusSaving) return;
    setStatusSaving(true);
    setDetailError('');
    try {
      const response = await fetch(`${API_URL}/api/orcamentos/${selectedBudget.id}/status`, {
        method: 'PATCH',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ status: selectedStatus, observacao: statusNote.trim() || null }),
      });
      const updated = await readResponse(response);
      setSelectedBudget(updated);
      setStatusNote('');
      const historyResponse = await fetch(`${API_URL}/api/orcamentos/${updated.id}/historico`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const historyData = await readResponse(historyResponse);
      setBudgetHistory(Array.isArray(historyData) ? historyData : []);
      await loadBudgets();
    } catch (err) {
      if (err.status === 401) {
        logout();
        setError('Sua sessão expirou. Entre novamente.');
      } else {
        setDetailError(err.message || 'Não foi possível atualizar o status.');
      }
    } finally {
      setStatusSaving(false);
    }
  }

  useEffect(() => {
    if (!isDialogOpen) return undefined;
    return () => {
      if (dialogOpenerRef.current?.isConnected) dialogOpenerRef.current.focus();
    };
  }, [isDialogOpen]);

  useEffect(() => {
    if (!isDialogOpen) return undefined;

    const dialog = dialogRef.current;
    if (!dialog) return undefined;

    const getFocusableElements = () => Array.from(
      dialog.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )
    ).filter((element) => element.getAttribute('aria-hidden') !== 'true');

    dialog.focus();

    const handleDialogKeyDown = (event) => {
      if (event.key === 'Escape' && !deletingBudget && !editSaving && !statusSaving) {
        closeBudgetDetails();
        return;
      }

      if (event.key !== 'Tab') return;
      const focusable = getFocusableElements();
      if (focusable.length === 0) {
        event.preventDefault();
        dialog.focus();
        return;
      }

      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    window.addEventListener('keydown', handleDialogKeyDown);
    return () => window.removeEventListener('keydown', handleDialogKeyDown);
  }, [isDialogOpen, deletingBudget, editSaving, statusSaving]);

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
          <article className="admin-stat-card"><span><ClipboardList size={19} /></span><small>SOLICITAÇÕES ENCONTRADAS</small><strong>{total}</strong></article>
          <article className="admin-stat-card"><span><ShieldCheck size={19} /></span><small>ACESSO</small><strong>Protegido</strong></article>
          <article className="admin-stat-card"><span><Building2 size={19} /></span><small>EMPRESA</small><strong>BS Construtora</strong></article>
        </div>
        <section className="admin-panel">
          <div className="admin-panel-heading">
            <div><h2>Solicitações de orçamento</h2><p>Dados enviados pelo formulário público.</p></div>
            <form className="admin-search" onSubmit={handleSearch}><Search size={17} /><input aria-label="Buscar cliente" placeholder="Buscar por nome..." value={search} onChange={(e) => setSearch(e.target.value)} /><select aria-label="Filtrar por tipo de projeto" value={filterType} onChange={(e) => setFilterType(e.target.value)}><option value="">Todos os projetos</option><option value="Residencial">Residencial</option><option value="Comercial">Comercial</option><option value="Clínicas e Saúde">Clínicas e Saúde</option><option value="Reformas">Reformas</option><option value="Gerenciamento de Obras">Gerenciamento de Obras</option><option value="Projetos e Consultoria">Projetos e Consultoria</option></select><input aria-label="Filtrar por cidade" placeholder="Cidade..." value={filterCity} onChange={(e) => setFilterCity(e.target.value)} /><select aria-label="Filtrar por status" value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)}><option value="">Todos os status</option><option>Recebido</option><option>Em análise</option><option>Em negociação</option><option>Aprovado</option><option>Concluído</option><option>Cancelado</option></select><label className="admin-date-filter">De<input aria-label="Data inicial" type="date" value={filterStartDate} max={filterEndDate || undefined} onChange={(e) => setFilterStartDate(e.target.value)} /></label><label className="admin-date-filter">Até<input aria-label="Data final" type="date" value={filterEndDate} min={filterStartDate || undefined} onChange={(e) => setFilterEndDate(e.target.value)} /></label><button type="submit">Filtrar</button></form>
          </div>
          {error && <p className="admin-alert" role="alert">{error}</p>}
          {loading ? <p className="admin-empty" role="status">Carregando solicitações...</p> : budgets.length === 0 ? <p className="admin-empty">{appliedSearch || appliedType || appliedCity || appliedStatus || appliedStartDate || appliedEndDate ? 'Nenhuma solicitação corresponde aos filtros.' : 'Nenhuma solicitação encontrada.'}</p> : (
            <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Cliente</th><th>Projeto</th><th>Cidade</th><th>Contato</th><th>Status</th><th>Recebido em</th><th>Ação</th></tr></thead><tbody>
              {budgets.map((item) => <tr key={item.id}><td><strong>{item.nome}</strong><small>{item.email || 'E-mail não informado'}</small></td><td>{item.tipo}</td><td>{item.cidade || '—'}</td><td>{item.telefone}</td><td><span className="admin-status-pill">{item.status || 'Recebido'}</span></td><td>{formatDate(item.created_at)}</td><td><button className="admin-detail-button" onClick={() => openBudgetDetails(item.id)} aria-label={`Ver solicitação de ${item.nome}`}><Eye size={15} /> Detalhes</button></td></tr>)}
            </tbody></table></div>
          )}
          <div className="admin-pagination"><span>{total} solicitação(ões)</span><div><button disabled={page <= 1 || loading} onClick={() => setPage((value) => value - 1)}>Anterior</button><span>Página {page}</span><button disabled={page * PAGE_SIZE >= total || loading} onClick={() => setPage((value) => value + 1)}>Próxima</button></div></div>
        </section>
        <p className="admin-security-note">A sessão fica armazenada apenas nesta aba do navegador e termina ao sair ou fechar a sessão.</p>
      </section>

      {(detailLoading || selectedBudget || detailError) && (
        <div className="admin-modal-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget) {
            closeBudgetDetails();
          }
        }}>
          <section ref={dialogRef} className="admin-detail-modal" role="dialog" aria-modal="true" aria-labelledby="admin-detail-title" tabIndex="-1">
            <div className="admin-detail-heading">
              <div><span className="admin-eyebrow">SOLICITAÇÃO RECEBIDA</span><h2 id="admin-detail-title">Detalhes do orçamento</h2></div>
              <button className="admin-modal-close" onClick={closeBudgetDetails} aria-label="Fechar detalhes"><X size={20} /></button>
            </div>
            {detailLoading && <p className="admin-empty" role="status">Carregando detalhes...</p>}
            {detailError && <p className="admin-alert" role="alert">{detailError}</p>}
            {selectedBudget && (
              <div className="admin-detail-content">
                <div className="admin-detail-actions">
                  <button className="admin-detail-delete" onClick={deleteBudget} disabled={deletingBudget || editingBudget}>{deletingBudget ? 'Excluindo...' : 'Excluir solicitação'}</button>
                  <button className="admin-detail-edit" onClick={() => setEditingBudget((value) => !value)} disabled={deletingBudget}>{editingBudget ? 'Cancelar edição' : 'Editar dados'}</button>
                </div>
                {editingBudget ? (
                  <div className="admin-edit-form">
                    <label>Nome do cliente<input value={editForm.nome} maxLength={150} onChange={(event) => setEditForm((current) => ({ ...current, nome: event.target.value }))} /></label>
                    <label>Telefone<input value={editForm.telefone} maxLength={15} onChange={(event) => setEditForm((current) => ({ ...current, telefone: event.target.value }))} /></label>
                    <label>E-mail<input type="email" value={editForm.email} maxLength={150} onChange={(event) => setEditForm((current) => ({ ...current, email: event.target.value }))} /></label>
                    <label>Tipo de projeto<select value={editForm.tipo} onChange={(event) => setEditForm((current) => ({ ...current, tipo: event.target.value }))}><option>Residencial</option><option>Comercial</option><option>Clínicas e Saúde</option><option>Reformas</option><option>Gerenciamento de Obras</option><option>Projetos e Consultoria</option></select></label>
                    <label>Cidade<input value={editForm.cidade} maxLength={100} onChange={(event) => setEditForm((current) => ({ ...current, cidade: event.target.value }))} /></label>
                    <label className="admin-edit-description">Descrição<textarea rows="4" maxLength={1000} value={editForm.descricao} onChange={(event) => setEditForm((current) => ({ ...current, descricao: event.target.value }))} /></label>
                    <button className="admin-status-save" onClick={saveBudgetDetails} disabled={editSaving}>{editSaving ? 'Salvando...' : 'Salvar alterações'}</button>
                  </div>
                ) : (
                <>
                <div className="admin-detail-grid">
                  <div><small>CLIENTE</small><strong>{selectedBudget.nome}</strong></div>
                  <div><small>TIPO DE PROJETO</small><strong>{selectedBudget.tipo}</strong></div>
                  <div><small>TELEFONE</small><strong>{selectedBudget.telefone}</strong></div>
                  <div><small>E-MAIL</small><strong>{selectedBudget.email || 'Não informado'}</strong></div>
                  <div><small>CIDADE DA OBRA</small><strong>{selectedBudget.cidade || 'Não informada'}</strong></div>
                  <div><small>RECEBIDO EM</small><strong>{formatDate(selectedBudget.created_at)}</strong></div>
                  <div><small>ÚLTIMA ATUALIZAÇÃO</small><strong>{formatDate(selectedBudget.updated_at)}</strong></div>
                </div>
                <div className="admin-status-editor">
                  <div><small>STATUS DO ATENDIMENTO</small><strong>{selectedBudget.status || 'Recebido'}</strong></div>
                  <label>Atualizar status
                    <select value={selectedStatus} onChange={(event) => setSelectedStatus(event.target.value)}>
                      <option>Recebido</option><option>Em análise</option><option>Em negociação</option><option>Aprovado</option><option>Concluído</option><option>Cancelado</option>
                    </select>
                  </label>
                  <label>Observação (opcional)
                    <textarea rows="2" maxLength="500" value={statusNote} onChange={(event) => setStatusNote(event.target.value)} placeholder="Registre o motivo ou próximo passo..." />
                  </label>
                  <button className="admin-status-save" onClick={saveBudgetStatus} disabled={statusSaving || selectedStatus === selectedBudget.status}>
                    {statusSaving ? 'Salvando...' : 'Salvar status'}
                  </button>
                </div>
                <div className="admin-detail-description"><small>DESCRIÇÃO DA SOLICITAÇÃO</small><p>{selectedBudget.descricao || 'Nenhuma descrição informada.'}</p></div>
                <section className="admin-history"><h3>Histórico de atendimento</h3>
                  {budgetHistory.length === 0 ? <p>Nenhuma alteração registrada.</p> : <ol>{budgetHistory.map((entry) => <li key={entry.id}><strong>{entry.status_novo}</strong><span>{formatDate(entry.created_at)} · {entry.alterado_por}</span>{entry.observacao && <p>{entry.observacao}</p>}</li>)}</ol>}
                </section>
                </>
                )}
                <button className="admin-detail-back" onClick={closeBudgetDetails}><ChevronLeft size={16} /> Voltar à listagem</button>
              </div>
            )}
          </section>
        </div>
      )}
    </main>
  );
}

export default AdminApp;
