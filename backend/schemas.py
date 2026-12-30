from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class TipoProjeto(str, Enum):
    RESIDENCIAL = "Residencial"
    COMERCIAL = "Comercial"
    CLINICAS_SAUDE = "Clínicas e Saúde"
    REFORMAS = "Reformas"
    GERENCIAMENTO = "Gerenciamento de Obras"
    PROJETOS_CONSULTORIA = "Projetos e Consultoria"


class StatusOrcamento(str, Enum):
    RECEBIDO = "Recebido"
    EM_ANALISE = "Em análise"
    EM_NEGOCIACAO = "Em negociação"
    APROVADO = "Aprovado"
    CONCLUIDO = "Concluído"
    CANCELADO = "Cancelado"


class OrcamentoCreate(BaseModel):
    nome: str = Field(..., min_length=3, max_length=150, description="Nome completo do cliente")
    telefone: str = Field(..., min_length=10, max_length=15, description="Telefone para contato")
    email: EmailStr | None = Field(default=None, max_length=150, description="E-mail do cliente")
    tipo: TipoProjeto
    cidade: str | None = Field(default=None, min_length=2, max_length=100)
    descricao: str | None = Field(default=None, max_length=1000)

    @field_validator("nome")
    @classmethod
    def normalizar_nome(cls, valor: str) -> str:
        nome = valor.strip()
        if len(nome) < 3:
            raise ValueError("Informe um nome com pelo menos 3 caracteres.")
        return nome

    @field_validator("telefone")
    @classmethod
    def validar_telefone(cls, valor: str) -> str:
        numeros = "".join(caractere for caractere in valor if caractere.isdigit())
        if len(numeros) not in (10, 11):
            raise ValueError("O telefone deve conter 10 ou 11 dígitos.")
        return numeros

    @field_validator("descricao")
    @classmethod
    def normalizar_descricao(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        descricao = valor.strip()
        return descricao or None

    @field_validator("cidade")
    @classmethod
    def normalizar_cidade(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        cidade = valor.strip()
        if not cidade:
            raise ValueError("Informe a cidade da obra.")
        return cidade


class OrcamentoResponse(OrcamentoCreate):
    id: int
    status: StatusOrcamento
    created_at: datetime
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)


class OrcamentoListResponse(BaseModel):
    total: int
    items: list[OrcamentoResponse]


class OrcamentoCreateResponse(BaseModel):
    message: str
    id: int


class OrcamentoStatusUpdate(BaseModel):
    status: StatusOrcamento
    observacao: str | None = Field(default=None, max_length=500)

    @field_validator("observacao")
    @classmethod
    def normalizar_observacao(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        texto = valor.strip()
        return texto or None


class HistoricoOrcamentoResponse(BaseModel):
    id: int
    orcamento_id: int
    status_anterior: StatusOrcamento | None
    status_novo: StatusOrcamento
    observacao: str | None
    alterado_por: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AuditoriaOrcamentoResponse(BaseModel):
    id: int
    orcamento_id: int
    acao: str
    descricao: str
    alterado_por: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
