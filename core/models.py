from dataclasses import dataclass
from datetime import date
from typing import List, Dict, Union

@dataclass
class Culto:
    """Representa um culto específico com data, dia da semana e período."""
    dia: str          # Ex: "Domingo", "Terça"
    periodo: str      # Ex: "Manhã", "Noite"
    data: date        # Data exata do culto

@dataclass
class SemanaEscala:
    """Representa a escala completa de uma determinada semana."""
    numero: int
    data_inicio: date
    data_fim: date
    dupla: List[str]
    # Mapeia o identificador do culto (Ex: "Domingo - Manhã") para a escala (uma pessoa ou dupla)
    escalacao: Dict[str, Union[str, List[str]]]
