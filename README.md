
# Instinct of the Lamb

Compilador, intérprete y simulador del lenguaje **Instinct**, con temática de cultos.

## Instalación

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e ".[dev]"
# opcional: UI
uv pip install -e ".[ui]"
```

## Comandos

```bash
pytest                                  # todos los tests
pytest -m "not ui"                      # solo core (sin PySide6)
pytest -m "not slow"                    # sin tests lentos
ruff check . && ruff format --check .   # lint + formato
mypy src tests                          # tipado
```

## Estructura

```
src/iotl/
├── core/          # compilador + mundo (Python puro, CERO PySide6)
├── extensions/    # extensiones del tema (cults)
├── ui/            # interfaz PySide6
└── cli.py         # simulación desde terminal
```
