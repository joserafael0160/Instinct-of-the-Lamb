"""Estado de ejecución de una criatura (independiente del mundo)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CreatureState:
    """Estado mutable de una criatura durante la simulación.

    Persiste entre turnos. El intérprete lo usa para retomar la ejecución
    desde donde se quedó, contar turnos dormidos y almacenar variables propias.
    """

    pc: int = 0
    """Program counter: índice de la próxima instrucción a ejecutar."""

    sleep_counter: int = 0
    """Turnos restantes dormidos tras un wait(n) previo."""

    variables: dict[str, int | str] = field(default_factory=dict)
    """Variables propias. Persisten entre turnos."""
