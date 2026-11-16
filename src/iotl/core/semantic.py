"""Chequeo semántico de una especie Instinct.

Valida que el AST esté bien formado *sin ejecutarlo*:
- La etiqueta 'start' existe (ya lo valida ProgramParser, pero lo revalidamos).
- No hay etiquetas duplicadas.
- Todas las referencias en 'goto' e 'if goto' apuntan a etiquetas existentes.
- No se asigna a percepciones ni constantes.

Las validaciones de acciones/funciones desconocidas y aridad ya las hace
el parser. Aquí solo se cubren las que requieren contexto global.
"""

from __future__ import annotations

from iotl.core.ast.instructions.actions import Action
from iotl.core.ast.instructions.assignment import Assign
from iotl.core.ast.instructions.control import Goto, IfGoto, Label
from iotl.core.ast.species import Species
from iotl.core.catalogs import Catalogs
from iotl.core.errors import SemanticError


def check_semantics(species: Species, catalogs: Catalogs) -> list[SemanticError]:
    """Devuelve la lista de errores semánticos de una especie.

    Lista vacía = sin errores. El chequeo NO se detiene en el primer error;
    acumula todos para reportarlos juntos.
    """
    errors: list[SemanticError] = []

    # 1. Recoger etiquetas declaradas (con detección de duplicadas)
    declared_labels: dict[str, int] = {}
    for idx, instr in enumerate(species.body.instructions):
        if isinstance(instr, Label):
            if instr.name in declared_labels:
                errors.append(
                    SemanticError(
                        f"Etiqueta duplicada: '{instr.name}' "
                        f"(ya declarada en la instrucción {declared_labels[instr.name]})",
                        instr.line,
                        instr.column,
                    )
                )
            else:
                declared_labels[instr.name] = idx

    # 2. Verificar que 'start' existe
    if "start" not in declared_labels:
        errors.append(
            SemanticError(
                "Falta la etiqueta obligatoria 'start'",
                1,
                1,
            )
        )

    # 3. Verificar referencias en Goto e IfGoto
    for instr in species.body.instructions:
        if isinstance(instr, Goto) and instr.target_name not in declared_labels:
            errors.append(
                SemanticError(
                    f"Etiqueta inexistente en 'goto': '{instr.target_name}'",
                    instr.line,
                    instr.column,
                )
            )
        elif isinstance(instr, IfGoto) and instr.target_name not in declared_labels:
            errors.append(
                SemanticError(
                    f"Etiqueta inexistente en 'if goto': '{instr.target_name}'",
                    instr.line,
                    instr.column,
                )
            )

    # 4. Verificar que no se asigna a percepciones ni constantes
    for instr in species.body.instructions:
        if isinstance(instr, Assign):
            if instr.name in catalogs.perceptions:
                errors.append(
                    SemanticError(
                        f"No se puede asignar a la percepción '{instr.name}' (es de solo lectura)",
                        instr.line,
                        instr.column,
                    )
                )
            elif instr.name in catalogs.constants:
                errors.append(
                    SemanticError(
                        f"No se puede asignar a la constante '{instr.name}'",
                        instr.line,
                        instr.column,
                    )
                )

    # 5. Verificar que las acciones están registradas
    for instr in species.body.instructions:
        if isinstance(instr, Action) and instr.NAME not in catalogs.actions:
            errors.append(
                SemanticError(
                    f"Acción no registrada: '{instr.NAME}'",
                    instr.line,
                    instr.column,
                )
            )

    return errors
