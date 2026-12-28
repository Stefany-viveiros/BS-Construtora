from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models import HistoricoOrcamento, Orcamento
from schemas import (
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
    busca: str | None = Query(None, description="Busca pelo nome do cliente"),
    tipo: str | None = Query(None, description="Filtro pelo tipo de projeto"),
    cidade: str | None = Query(None, description="Filtro pela cidade da obra"),
    status_orcamento: StatusOrcamento | None = Query(None, alias="status"),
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
        db.delete(orcamento)
        db.commit()
        return {"message": "Orçamento excluído com sucesso."}
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail="Não foi possível excluir o orçamento.")
