from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models import AuditoriaOrcamento, HistoricoOrcamento, Orcamento
from schemas import (
    AuditoriaOrcamentoResponse,
    HistoricoOrcamentoResponse,
    OrcamentoCreate,
    OrcamentoCreateResponse,
    OrcamentoListResponse,
    OrcamentoResponse,
    OrcamentoStatusUpdate,
    StatusOrcamento,
)
from security import get_current_admin


router = APIRouter(prefix="/api/orcamentos", tags=["Orçamentos"])


@router.post("", response_model=OrcamentoCreateResponse, status_code=status.HTTP_201_CREATED)
def criar_orcamento(dados: OrcamentoCreate, db: Session = Depends(get_db)):
    novo_orcamento = Orcamento(**dados.model_dump(), status=StatusOrcamento.RECEBIDO.value)
    try:
        db.add(novo_orcamento)
        db.flush()
        db.add(HistoricoOrcamento(
            orcamento_id=novo_orcamento.id,
            status_anterior=None,
            status_novo=StatusOrcamento.RECEBIDO.value,
            observacao="Solicitação recebida pelo formulário do site.",
            alterado_por="sistema",
        ))
        db.commit()
        return {"message": "Orçamento enviado com sucesso.", "id": novo_orcamento.id}
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível salvar o orçamento.",
        )


@router.get("", response_model=OrcamentoListResponse)
def listar_orcamentos(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    busca: str | None = Query(None, max_length=150, description="Busca pelo nome do cliente"),
    tipo: str | None = Query(None, max_length=100, description="Filtro pelo tipo de projeto"),
    cidade: str | None = Query(None, max_length=100, description="Filtro pela cidade da obra"),
    status_orcamento: StatusOrcamento | None = Query(None, alias="status"),
    data_inicio: date | None = Query(None, description="Data inicial de recebimento (YYYY-MM-DD)"),
    data_fim: date | None = Query(None, description="Data final de recebimento (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    admin: str = Depends(get_current_admin),
):
    try:
        query = db.query(Orcamento)
        if busca:
            query = query.filter(Orcamento.nome.ilike(f"%{busca.strip()}%"))
        if tipo:
            query = query.filter(Orcamento.tipo == tipo)
        if cidade:
            query = query.filter(Orcamento.cidade.ilike(cidade.strip()))
        if status_orcamento:
            query = query.filter(Orcamento.status == status_orcamento.value)
        if data_inicio and data_fim and data_inicio > data_fim:
            raise HTTPException(status_code=422, detail="A data inicial não pode ser posterior à data final.")
        if data_inicio:
            query = query.filter(Orcamento.created_at >= datetime.combine(data_inicio, time.min))
        if data_fim:
            query = query.filter(Orcamento.created_at < datetime.combine(data_fim + timedelta(days=1), time.min))
        total = query.count()
        itens = (
            query.order_by(Orcamento.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return {"total": total, "items": itens}
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Não foi possível consultar os orçamentos.",
        )


@router.get("/{orcamento_id}/historico", response_model=list[HistoricoOrcamentoResponse])
def listar_historico(
    orcamento_id: int,
    db: Session = Depends(get_db),
    admin: str = Depends(get_current_admin),
):
    orcamento = db.query(Orcamento).filter(Orcamento.id == orcamento_id).first()
    if not orcamento:
        raise HTTPException(status_code=404, detail="Orçamento não encontrado.")
    return (
        db.query(HistoricoOrcamento)
        .filter(HistoricoOrcamento.orcamento_id == orcamento_id)
        .order_by(HistoricoOrcamento.created_at.desc(), HistoricoOrcamento.id.desc())
        .all()
    )


@router.patch("/{orcamento_id}/status", response_model=OrcamentoResponse)
def atualizar_status(
    orcamento_id: int,
    dados: OrcamentoStatusUpdate,
    db: Session = Depends(get_db),
    admin: str = Depends(get_current_admin),
):
    try:
        orcamento = db.query(Orcamento).filter(Orcamento.id == orcamento_id).first()
        if not orcamento:
            raise HTTPException(status_code=404, detail="Orçamento não encontrado.")
        novo_status = dados.status.value
        status_anterior = orcamento.status
        if status_anterior != novo_status:
            orcamento.status = novo_status
            orcamento.updated_at = datetime.utcnow()
            db.add(HistoricoOrcamento(
                orcamento_id=orcamento.id,
                status_anterior=status_anterior,
                status_novo=novo_status,
                observacao=dados.observacao,
                alterado_por=admin,
            ))
            db.commit()
            db.refresh(orcamento)
        return orcamento
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Não foi possível atualizar o status do orçamento.",
        )


@router.get("/auditoria", response_model=list[AuditoriaOrcamentoResponse])
def listar_auditoria(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: str = Depends(get_current_admin),
):
    """List minimal audit events, including events for deleted budget records."""
    try:
        return (
            db.query(AuditoriaOrcamento)
            .order_by(AuditoriaOrcamento.created_at.desc(), AuditoriaOrcamento.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Não foi possível consultar a auditoria.",
        )


@router.get("/{orcamento_id}", response_model=OrcamentoResponse)
def buscar_orcamento(
    orcamento_id: int,
    db: Session = Depends(get_db),
    admin: str = Depends(get_current_admin),
):
    orcamento = db.query(Orcamento).filter(Orcamento.id == orcamento_id).first()
    if not orcamento:
        raise HTTPException(status_code=404, detail="Orçamento não encontrado.")
    return orcamento


@router.put("/{orcamento_id}", response_model=OrcamentoResponse)
def atualizar_orcamento(
    orcamento_id: int,
    dados: OrcamentoCreate,
    db: Session = Depends(get_db),
    admin: str = Depends(get_current_admin),
):
    try:
        orcamento = db.query(Orcamento).filter(Orcamento.id == orcamento_id).first()
        if not orcamento:
            raise HTTPException(status_code=404, detail="Orçamento não encontrado.")
        for campo, valor in dados.model_dump().items():
            setattr(orcamento, campo, valor)
        orcamento.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(orcamento)
        return orcamento
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Não foi possível atualizar o orçamento.")


@router.delete("/{orcamento_id}")
def excluir_orcamento(
    orcamento_id: int,
    db: Session = Depends(get_db),
    admin: str = Depends(get_current_admin),
):
    try:
        orcamento = db.query(Orcamento).filter(Orcamento.id == orcamento_id).first()
        if not orcamento:
            raise HTTPException(status_code=404, detail="Orçamento não encontrado.")
        # Keep a minimal independent audit event without retaining client PII.
        db.add(AuditoriaOrcamento(
            orcamento_id=orcamento_id,
            acao="exclusao",
            descricao="Solicitação excluída pelo painel administrativo.",
            alterado_por=admin,
        ))
        # Remove status history tied to the deleted budget. The independent
        # audit event above survives and records who performed the deletion.
        db.query(HistoricoOrcamento).filter(
            HistoricoOrcamento.orcamento_id == orcamento_id
        ).delete(synchronize_session=False)
        db.delete(orcamento)
        db.commit()
        return {"message": "Orçamento excluído com sucesso."}
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Não foi possível excluir o orçamento.")
