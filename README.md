# OCULTALO

**Detección, enmascaramiento y auditoría de Información Personal Identificable (PII) en memoria, para aplicaciones Python.**

OCULTALO es una **librería Python 3.11+** que sanitiza textos y estructuras anidadas (`dict`/`list`) antes de que lleguen a logs, exportaciones, soporte o modelos analíticos. No es un servicio HTTP ni una base de datos: se importa dentro del proceso de la aplicación y no realiza llamadas de red.

- **Distribución:** `ocultalo`
- **Importación:** `pii_anonymizer` (se mantiene por compatibilidad con la serie 1.x)
- **Versión actual:** `1.2.0`
- **PyPI:** <https://pypi.org/project/ocultalo/>
- **Dependencias de ejecución:** ninguna; solo biblioteca estándar
- **Documentación navegable:** <https://danielromo2001.github.io/ocultalo/>

> **Importante:** el proyecto `pii-anonymizer` de PyPI es otro producto. Para instalar OCULTALO use `pip install ocultalo`. El nombre de importación sigue siendo `pii_anonymizer` para no romper el código existente.

---

## 1. ¿Qué resuelve?

Las aplicaciones suelen registrar o exportar datos personales sin un control uniforme: correos en una línea de log, tarjetas en una respuesta de soporte, contraseñas en una traza de error o documentos de identidad en un archivo de analítica. OCULTALO concentra esa responsabilidad en un componente pequeño, testeable y extensible.

Ofrece cuatro operaciones estables:

| Operación | Entrada | Salida | Uso típico |
| --- | --- | --- | --- |
| `anonymize_map(data)` | Diccionario anidado | Copia sanitizada sin mutar la entrada | Exportaciones, respuestas, eventos |
| `anonymize_text(raw_text)` | Texto plano | Texto con PII enmascarada | Logs, trazas, mensajes |
| `register_rule(rule)` | `AnonymizationRule` | Regla registrada o reemplazada | Políticas propias del dominio |
| `audit_compliance(data)` | Diccionario anidado | `ComplianceReport` con conteos | Auditoría y evidencias |

## 2. ¿Librería o API HTTP?

OCULTALO se consume como **librería**. La palabra “API” se usa en el sentido de **API de programación**: el conjunto de clases y métodos públicos que la aplicación importa. No hay servidor, endpoints, autenticación, base de datos ni cola.

| Pregunta | Respuesta |
| --- | --- |
| ¿Se ejecuta como servicio? | No. Se ejecuta dentro del proceso Python del cliente. |
| ¿Expone endpoints HTTP? | No. |
| ¿Cómo se consume? | `from pii_anonymizer.api import AnonymizerBuilder`. |
| ¿Dónde viven las reglas? | En memoria, dentro de la instancia construida. |
| ¿Depende de red o base de datos? | No. |
| ¿Se puede usar en Flask, FastAPI, Django, CLI, jobs o Lambda? | Sí, dentro del proceso de cada aplicación. |
| ¿Requiere cerrar recursos? | No. No hay conexiones ni archivos abiertos. |

El flujo real es:

1. Instalar la distribución `ocultalo`.
2. Importar la API pública desde `pii_anonymizer.api`.
3. Construir una instancia con `AnonymizerBuilder` en el *composition root* de la aplicación.
4. Inyectar el objeto `PiiAnonymizer` en los servicios que lo necesiten.
5. Llamar a `anonymize_map`, `anonymize_text`, `register_rule` o `audit_compliance`.
6. Extender con reglas, estrategias o detectores propios si el dominio lo requiere.

## 3. Instalación

### Desde PyPI

La distribución está publicada en <https://pypi.org/project/ocultalo/>:

```bash
pip install ocultalo
```

Compruebe que la instalación quedó disponible antes de ejecutar el resto de la guía:

```bash
python -c "import pii_anonymizer; print(pii_anonymizer.__version__)"
```

Debe imprimir la versión publicada (`1.2.0`). Si `pip` indica que no encuentra `ocultalo`, revise que está usando Python 3.11 o superior y que no escribió `pip install pii-anonymizer`: ese es el nombre de otro producto de PyPI.

Si necesita el código fuente o quiere contribuir, use la instalación desde el repositorio.

### Desde el repositorio

```bash
git clone https://github.com/danielromo2001/ocultalo.git
cd ocultalo

python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

pip install -e .
```

Para desarrollo y pruebas:

```bash
pip install -e ".[dev]"
python -m pytest
```

Para construir el sitio de documentación:

```bash
pip install -e ".[docs]"
mkdocs serve
```

### Nombre de distribución vs. nombre de importación

| Concepto | Valor | Motivo |
| --- | --- | --- |
| Distribución (PyPI/pip) | `ocultalo` | Marca del producto y nombre del paquete en PyPI. |
| Paquete de importación | `pii_anonymizer` | Estabilidad de la API pública de la serie 1.x. |
| Módulo de entrada | `pii_anonymizer.api` | Única frontera permitida para consumidores y extensiones. |

El código existente que use `from pii_anonymizer.api import ...` sigue funcionando sin cambios. Solo cambia el comando de instalación.

## 4. Quickstart

```python
from pii_anonymizer.api import AnonymizerBuilder

anonymizer = AnonymizerBuilder().with_default_rules().build()

payload = {
    "customer": {
        "email": "ana.lopez@example.com",
        "password": "ClaveSuperSecreta2026",
        "card_number": "4111 1111 1111 1111",
    },
    "notes": "Escribir a soporte@example.com",
}

# 1) Estructura anidada: retorna una copia, no muta payload
sanitized = anonymizer.anonymize_map(payload)
print(sanitized)

# 2) Texto plano: ideal para líneas de log
log_line = "INFO pago de ana.lopez@example.com con 4111 1111 1111 1111"
print(anonymizer.anonymize_text(log_line))

# 3) Auditoría: conteos y metadatos, sin valores PII
report = anonymizer.audit_compliance(payload)
print(report.total_fields_scanned)
print(report.detected_categories)
```

Salida orientativa:

```text
{'customer': {'email': 'an*****ez@example.com', 'password': 'hash:...', 'card_number': '***************1111'}, 'notes': 'Escribir a so***te@example.com'}
INFO pago de an*****ez@example.com con ***************1111
4
{'EMAIL': 2, 'password': 1, 'CREDIT_CARD': 1}
```

El *hash* de contraseñas usa un *salt* aleatorio distinto en cada valor enmascarado. Para pruebas deterministas, inyecte un `SaltProvider` fijo con `with_salt_provider(...)`.

## 5. Integración en cualquier aplicación Python

### 5.1 Construir una vez y reutilizar

`build()` crea un repositorio de reglas y un recorredor nuevos. Si construye una instancia por petición, las reglas registradas se pierden. Construya la instancia una vez, en el arranque o en el *composition root*, y reutilícela.

```python
# infrastructure.py
from pii_anonymizer.api import AnonymizerBuilder, PiiAnonymizer


def create_anonymizer() -> PiiAnonymizer:
    return AnonymizerBuilder().with_default_rules().build()
```

```python
# service.py
from typing import Any

from pii_anonymizer.api import PiiAnonymizer


class CustomerExportService:
    def __init__(self, anonymizer: PiiAnonymizer) -> None:
        self._anonymizer = anonymizer

    def export(self, customer: dict[str, Any]) -> dict[str, Any]:
        return self._anonymizer.anonymize_map(customer)

    def log(self, message: str) -> str:
        return self._anonymizer.anonymize_text(message)
```

```python
# app.py
from infrastructure import create_anonymizer
from service import CustomerExportService

anonymizer = create_anonymizer()
service = CustomerExportService(anonymizer)

print(service.export({"email": "ana@example.com", "name": "Ana"}))
```

### 5.2 Dónde colocarla en una app web

- **Flask:** construya en `create_app()` y guarde la instancia en `app.extensions["ocultalo"]` o en un módulo de composición.
- **FastAPI:** construya en el *startup* o en una dependencia de aplicación y guárdela en `app.state`.
- **Django:** construya en `AppConfig.ready()` o en un servicio de composición; no la construya en cada vista.
- **CLI o job:** construya al inicio del proceso y procese lotes; no hay estado global obligatorio.
- **Lambda/serverless:** construya fuera del *handler* para reutilizarla entre invocaciones del mismo entorno.

### 5.3 Concurrencia

La instancia está pensada para **lecturas concurrentes**: `anonymize_map`, `anonymize_text` y `audit_compliance` no comparten estado mutable por llamada. `register_rule` modifica el repositorio en memoria; registre las reglas antes de exponer la instancia o sincronice los cambios en caliente con un mecanismo externo.

### 5.4 Formatos soportados

- `dict`, `list`, `tuple` y `set` anidados se recorren y se copian preservando el tipo de contenedor.
- Los valores escalares `str`, `int`, `float`, `Decimal` y `UUID` pueden enmascararse cuando su campo coincide con una regla.
- `None` y `bool` se preservan.
- Las reglas de campo se heredan en contenedores anidados: si `customer` coincide con una regla y contiene un `dict`, la regla se aplica a las hojas descendientes.
- Las claves textuales de los diccionarios se sanitizan con los detectores activos. Si dos claves colisionan tras la sanitización, se lanza `KeyCollisionError`.
- Un campo sensible con un tipo no soportado lanza `UnsupportedValueError`. La librería falla cerrada y nunca devuelve sin transformar un valor que debería enmascarar.
- Los ciclos y el anidamiento superior a 100 niveles lanzan `RecursiveStructureError`.
- Otros objetos se tratan como escalares; conviértalos a un contenedor soportado si necesitan inspección.

## 6. API pública

La superficie pública se declara con `__all__` en `pii_anonymizer/api/__init__.py` y se reexporta desde `pii_anonymizer/__init__.py`.

| Símbolo | Tipo | Propósito |
| --- | --- | --- |
| `AnonymizerBuilder` | Builder / Composition Root | Ensambla la fachada, las reglas y los adaptadores. |
| `PiiAnonymizer` | Puerto primario | Contrato con las cuatro operaciones. |
| `AnonymizationRule` | Objeto de valor | Regla por campo y/o detector. |
| `MaskingStrategy` | Puerto Strategy | Transforma un valor sensible. |
| `SensitivePatternDetector` | Puerto Strategy/Chain | Detecta PII dentro de un texto. |
| `SaltProvider` | Puerto | Provee el *salt* del hash. |
| `TextMatch` | Objeto de valor | Coincidencia detectada en un texto. |
| `ComplianceReport` | Objeto de valor | Reporte agregado de auditoría. |
| `AnonymizerError` | Excepción base | Captura errores controlados del componente. |
| `InvalidRuleError` | Excepción | Regla inválida. |
| `InvalidTextMatchError` | Excepción | Coincidencia con rangos o categoría inválidos. |
| `UnsupportedValueError` | Excepción | Campo sensible con un tipo no soportado. |
| `RecursiveStructureError` | Excepción | Ciclo de contenedores o profundidad excesiva. |
| `KeyCollisionError` | Excepción | Dos claves colisionan tras sanitizarse. |

### Reglas por defecto

`with_default_rules()` registra cinco reglas:

| `rule_id` | Campos reconocidos (sin distinguir mayúsculas) | Estrategia | Detector |
| --- | --- | --- | --- |
| `email` | `email`, `e_mail`, `correo`, `correo_electronico` | Parcial con dominio visible | `EmailDetector` |
| `credit_card` | `credit_card`, `card_number`, `numero_tarjeta` | Parcial con últimos 4 | `CreditCardDetector` |
| `password` | `password`, `passwd`, `contrasena`, `contraseña` | Hash salado | — |
| `token` | `token`, `access_token`, `refresh_token`, `api_key` | Hash salado | — |
| `document_id` | `document_id`, `documento`, `cedula`, `cédula`, `dni`, `nit` | Hash salado | — |

La comparación de nombres de campo es *case-insensitive*, pero no normaliza acentos ni alias arbitrarios. Registre las variantes que su dominio necesite.

### Registrar una regla propia

```python
from pii_anonymizer.api import AnonymizationRule, AnonymizerBuilder

anonymizer = AnonymizerBuilder().with_default_rules().build()

anonymizer.register_rule(
    AnonymizationRule(
        rule_id="employee_code",
        strategy=AnonymizerBuilder.partial_mask_strategy(1, 1),
        field_names=("employee_code", "codigo_empleado"),
    )
)

print(anonymizer.anonymize_map({"employee_code": "EMP-2026"}))
```

### Extender con una estrategia y un detector

```python
from pii_anonymizer.api import (
    AnonymizationRule,
    AnonymizerBuilder,
    MaskingStrategy,
    SensitivePatternDetector,
    TextMatch,
)


class RedactStrategy(MaskingStrategy):
    def mask(self, raw_value: str) -> str:
        return "[REDACTED]"


class PhoneDetector(SensitivePatternDetector):
    @property
    def category(self) -> str:
        return "PHONE"

    def detect(self, text: str) -> list[TextMatch]:
        # Implementación de ejemplo: use una regex o un servicio de detección.
        return []


anonymizer = AnonymizerBuilder().with_default_rules().build()
anonymizer.register_rule(
    AnonymizationRule(
        rule_id="phone",
        strategy=RedactStrategy(),
        field_names=("phone", "telefono", "teléfono"),
        detector=PhoneDetector(),
    )
)
```

Los puertos `MaskingStrategy`, `SensitivePatternDetector` y `SaltProvider` son el mecanismo de extensión. No es necesario importar `pii_anonymizer._internal`.

## 7. Arquitectura y patrones

OCULTALO aplica Arquitectura Limpia con cuatro capas y una frontera pública:

```text
ocultalo/
├── pyproject.toml
├── mkdocs.yml
├── README.md
├── CHANGELOG.md
├── src/
│   └── pii_anonymizer/                  # Import estable
│       ├── __init__.py
│       ├── api/                         # Frontera pública + Composition Root
│       │   ├── __init__.py
│       │   └── builder.py
│       └── _internal/                   # Implementación privada
│           ├── domain/                  # Modelos, excepciones y puertos
│           ├── application/             # Casos de uso, fachada, RuleIndex y procesamiento de texto
│           └── infrastructure/          # Repositorio, Composite, contextos, estrategias y detectores
├── tests/
├── examples/demo_cli.py
└── docs/
```

| Patrón | Implementación | Responsabilidad |
| --- | --- | --- |
| **Builder** | `AnonymizerBuilder` | Construcción fluida y *composition root*. |
| **Facade** | `DefaultPiiAnonymizer` | Punto único que delega en los casos de uso. |
| **Composite** | `DataNode`, `DictNode`, `ListNode`, `TupleNode`, `SetNode`, `ScalarNode`, `NodeRegistry` | Recorrido uniforme y extensible de estructuras anidadas. |
| **Strategy** | `MaskingStrategy`, `PartialMaskStrategy`, `HashMaskStrategy` | Intercambio de algoritmos de enmascaramiento. |
| **Chain of Responsibility** | `DetectorChain`, `_DetectorHandler` | Encadenamiento de detectores; la cadena solo detecta. |
| **Template Method / Session** | `TextProcessingSession`, `TextSanitizer` | Resolución de solapamientos y reemplazo de derecha a izquierda. |
| **Strategy contextual** | `MaskingTraversalContext`, `AuditingTraversalContext` | Enmascarar o solo inspeccionar reutilizando el mismo Composite. |
| **Ports & Adapters** | `PiiAnonymizer`, `RuleRepository`, `StructureTraverser`, `MaskingStrategy`, `SensitivePatternDetector`, `SaltProvider` | Inversión de dependencias y sustitución de infraestructura. |
| **Value Objects** | `AnonymizationRule`, `TextMatch`, `ComplianceReport`, `AppliedMask` | Datos inmutables y validados. |

Regla de dependencias:

```text
domain ← application ← infrastructure
   ↑           ↑               ↑
   └────────── api ────────────┘
```

- `domain` no importa otras capas ni librerías externas.
- `application` solo depende de `domain`.
- `infrastructure` depende de `domain` y `application`.
- `api` conoce todas las capas y es el único *Composition Root*.

El diagrama de clases UML y los diagramas de secuencia están en [Diagramas UML](https://danielromo2001.github.io/ocultalo/02-tecnica/diagramas-uml/); el archivo editable es [diagrama-clases-componente.drawio](https://github.com/danielromo2001/ocultalo/blob/main/docs/02-tecnica/diagrama-clases-componente.drawio).

## 8. Seguridad y límites

OCULTALO reduce la exposición de PII en el procesamiento, pero no sustituye una política de privacidad, un sistema de gestión de secretos ni controles perimetrales.

- **Detección por patrones:** los detectores incluidos usan expresiones regulares para correo y tarjeta. No son modelos de lenguaje ni NER; pueden producir falsos positivos y falsos negativos. Para dominios regulados, valide y amplíe los detectores.
- **Solapamientos:** si dos coincidencias se solapan o se tocan, se fusionan en una única región. Si pertenecen a la misma regla y categoría, se aplica la estrategia de la coincidencia representativa; si mezclan reglas o categorías, se aplica una máscara total (`*`) a toda la región para no conservar fragmentos de la otra detección. Es una política conservadora: puede enmascarar más texto del estrictamente detectado, pero no deja PII enterrada en el valor visible de otra máscara.
- **Rangos de detector:** un detector debe devolver `TextMatch` con `0 <= start < end <= len(texto)`. Un rango fuera del texto o un objeto distinto de `TextMatch` lanza `InvalidTextMatchError`; no se ignora silenciosamente.
- **Claves de diccionario:** las claves textuales también se sanitizan con los detectores activos. Una colisión de claves lanza `KeyCollisionError` para evitar sobrescrituras silenciosas.
- **Fallo cerrado:** un campo sensible con un tipo no soportado lanza `UnsupportedValueError`; los ciclos y la profundidad excesiva lanzan `RecursiveStructureError`. Prefiera el error a una salida silenciosamente insegura.
- **Máscaras parciales:** conservan extremos para mantener legibilidad operativa. No use una máscara parcial como único control para datos de altísima sensibilidad.
- **Hash irreversible, no cifrado:** `HashMaskStrategy` aplica SHA-256 con *salt*. Un espacio de valores pequeño puede atacarse por fuerza bruta si el *salt* se filtra. Proteja el `SaltProvider`.
- **Salt aleatorio por valor:** el proveedor por defecto genera un *salt* nuevo en cada llamada, por lo que el mismo valor produce hashes distintos. Si necesita correlación determinista, inyecte un proveedor fijo y asuma el trade-off de seguridad.
- **Auditoría sin PII:** `ComplianceReport` contiene conteos, categorías e identificadores de reglas; no incluye valores originales ni la copia sanitizada. La auditoría no ejecuta estrategias de enmascaramiento. Aun así, no registre el payload original junto al reporte.
- **Tipos:** al enmascarar un campo numérico con una regla, el resultado es un `str` (por ejemplo, el hash de un documento de identidad). Si su consumidor espera un número, adapte el contrato.
- **Memoria:** la estructura completa se copia en memoria. Para payloads muy grandes, fragmente la entrada y monitoree el consumo.
- **Sin persistencia:** las reglas viven en la instancia y desaparecen al terminar el proceso. Si necesita reglas compartidas, constrúyalas desde configuración en el arranque.
- **Sin red:** la librería no envía datos a ningún destino; la decisión de qué hacer con la salida es del consumidor.

## 9. Pruebas y calidad

```bash
python -m pytest
python -m pytest --cov=pii_anonymizer --cov-report=term-missing
python examples/demo_cli.py
```

La suite cubre:

- Diccionarios simples, anidados a tres o más niveles, listas, tuplas y conjuntos.
- No mutación de la entrada y manejo de `None`, booleanos y primitivos.
- Herencia de reglas de campo en contenedores anidados.
- Sanitización de claves de diccionario y detección de colisiones.
- Ciclos, profundidad excesiva y tipos no soportados en campos sensibles.
- Múltiples correos y tarjetas en una misma línea de log, incluyendo solapamientos.
- Conteos del reporte, inmutabilidad y ausencia estricta de PII en el mismo.
- Auditoría que no ejecuta estrategias de enmascaramiento.
- Registro dinámico, reemplazo y validación de reglas.
- Extensibilidad con estrategias y detectores definidos solo con la API pública, incluida una cadena de 1.200 detectores.

Estado actual: **78 pruebas aprobadas** y **98,63 % de cobertura** (medición de 1.2.0 con Python 3.14.5). La configuración exige un mínimo de 85 % (`fail_under = 85`). `ruff` y `mypy` se ejecutan en CI sobre Python 3.11–3.14.

## 10. Documentación

### Sitio navegable

<https://danielromo2001.github.io/ocultalo/>

### Índice de documentación

**Funcional**

- [Problema y escenarios](https://danielromo2001.github.io/ocultalo/01-funcional/problema-y-escenarios/)
- [Requerimientos funcionales](https://danielromo2001.github.io/ocultalo/01-funcional/requerimientos-funcionales/)
- [Guía de uso](https://danielromo2001.github.io/ocultalo/01-funcional/guia-de-uso/)
- [Guía de extensión](https://danielromo2001.github.io/ocultalo/01-funcional/guia-de-extension/)

**Técnica**

- [Arquitectura C4](https://danielromo2001.github.io/ocultalo/02-tecnica/arquitectura-c4/)
- [Diagramas UML](https://danielromo2001.github.io/ocultalo/02-tecnica/diagramas-uml/)
  - [Diagrama de clases del componente (Draw.io)](https://github.com/danielromo2001/ocultalo/blob/main/docs/02-tecnica/diagrama-clases-componente.drawio)
  - [Diagrama de clases de la app de taller (repo externo)](https://github.com/danielromo2001/pii-anonymizer-workshop-app/blob/main/docs/diagrama-clases-app-taller.drawio)
- [Calidad ISO/IEC 25010](https://danielromo2001.github.io/ocultalo/02-tecnica/calidad-iso25010/)
- [Matriz SOLID/GRASP](https://danielromo2001.github.io/ocultalo/02-tecnica/matriz-solid-grasp/)
- ADR-001: [Arquitectura Limpia y aislamiento de la API](https://danielromo2001.github.io/ocultalo/02-tecnica/adr/001-arquitectura-limpia-y-aislamiento-api/)
- ADR-002: [Patrón creacional Builder](https://danielromo2001.github.io/ocultalo/02-tecnica/adr/002-patron-creacional-builder/)
- ADR-003: [Patrón estructural Composite](https://danielromo2001.github.io/ocultalo/02-tecnica/adr/003-patron-estructural-composite/)
- ADR-004: [Patrones de comportamiento Strategy y Chain](https://danielromo2001.github.io/ocultalo/02-tecnica/adr/004-patrones-comportamiento-strategy-chain/)
- ADR-005: [Evaluación de migración a Rust](https://danielromo2001.github.io/ocultalo/02-tecnica/adr/005-evaluacion-migracion-rust/)

### Generar el sitio localmente

```bash
pip install -e ".[docs]"
mkdocs serve
```

El sitio se publica automáticamente en GitHub Pages mediante `.github/workflows/docs.yml` al hacer *push* a `main`.

## 11. Compatibilidad y migración

| Versión | Distribución | Importación | Notas |
| --- | --- | --- | --- |
| 1.0.0 | `pii-anonymizer` | `pii_anonymizer` | Versión inicial. |
| 1.1.0 | `ocultalo` | `pii_anonymizer` | Renombrado de marca y distribución; API de importación estable. |
| 1.2.0 | `ocultalo` | `pii_anonymizer` | Unión de solapamientos, contenedores y claves, auditoría pura, fallo cerrado y CI de calidad. |

Para migrar desde 1.0.0:

1. Reemplace `pip install pii-anonymizer` por `pip install ocultalo`.
2. Mantenga los imports `from pii_anonymizer.api import ...`.
3. Actualice las URL del repositorio a <https://github.com/danielromo2001/ocultalo>. GitHub redirige las anteriores.
4. Revise el README y el CHANGELOG por cambios de documentación; no hay cambios incompatibles en la API pública.

## 12. Aplicación de ejemplo: taller mecánico

La app web de demostración vive en un repositorio independiente:

**[danielromo2001/pii-anonymizer-workshop-app](https://github.com/danielromo2001/pii-anonymizer-workshop-app)**

Es un CRUD de clientes, vehículos y órdenes con Flask + SQLite. **No consume esta librería**: se mantiene como un ejemplo de dominio separado, con sus propias instrucciones, pruebas y diagrama de clases. La integración con la API pública se muestra en `examples/demo_cli.py`.

## 13. Licencia

OCULTALO se distribuye bajo la [licencia MIT](LICENSE). Puedes usarlo, modificarlo y redistribuirlo, incluido el uso comercial, siempre que conserves el aviso de copyright y el texto de la licencia. El software se entrega «tal cual», sin garantías.

La licencia cubre el código de este repositorio; no sustituye las obligaciones normativas de privacidad ni las decisiones sobre los datos que decidas anonimizar.
