from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from database import Base


class Orcamento(Base):
    __tablename__ = "orcamentos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(150), nullable=False)
    telefone = Column(String(30), nullable=False)
    email = Column(String(150), nullable=True)
    tipo = Column(String(100), nullable=False)
    cidade = Column(String(100), nullable=True)
    descricao = Column(Text, nullable=True)
    status = Column(
        String(30),
        nullable=False,
        default="Recebido",
        server_default="Recebido",
        index=True,
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, nullable=True)


class HistoricoOrcamento(Base):
    __tablename__ = "historico_orcamentos"

    id = Column(Integer, primary_key=True, index=True)
    orcamento_id = Column(
        Integer,
        ForeignKey("orcamentos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status_anterior = Column(String(30), nullable=True)
    status_novo = Column(String(30), nullable=False)
    observacao = Column(String(500), nullable=True)
    alterado_por = Column(String(150), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AuditoriaOrcamento(Base):
    """Minimal audit events retained independently from deleted budget records."""

    __tablename__ = "auditoria_orcamentos"

    id = Column(Integer, primary_key=True, index=True)
    orcamento_id = Column(Integer, nullable=False, index=True)
    acao = Column(String(40), nullable=False)
    descricao = Column(String(500), nullable=False)
    alterado_por = Column(String(150), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
