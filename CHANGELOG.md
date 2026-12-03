# Changelog

Todos los cambios relevantes de este proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto se adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## 1.2.0 - 2026-12-03

### Added

- `TextProcessingSession` y `TextSanitizer`: la detección y el reemplazo se
  separan en dos fases; la política de solapamientos fusiona intervalos y
  enmascara la región completa, sin dejar fragmentos de PII visibles.
- `RuleIndex`: normalización y precedencia de reglas centralizadas en un único
  componente de aplicación.
- Contextos de recorrido diferenciados para enmascaramiento y auditoría; la
  auditoría inspecciona sin invocar `MaskingStrategy.mask`.
- `NodeRegistry` y nodos compuestos ampliados: `dict`, `list`, `tuple`, `set`,
  `Decimal` y `UUID`; las reglas de campo se heredan en contenedores anidados.
- Sanitización de claves textuales de diccionarios con los detectores
  registrados; una colisión de claves lanza `KeyCollisionError`.
- Límite configurable de profundidad y detección de ciclos en estructuras
  recursivas.
- Excepciones de dominio `InvalidTextMatchError`, `UnsupportedValueError`,
  `RecursiveStructureError` y `KeyCollisionError`.
- Workflow `.github/workflows/ci.yml` con matriz Python 3.11–3.14, `ruff`,
  `mypy` y cobertura con umbral mínimo.
- Configuración de `ruff` y `mypy` en `pyproject.toml` y dependencias de
  desarrollo asociadas.

### Changed

- `AnonymizationRule` valida y normaliza `field_names` a una tupla inmutable y
  expone `normalized_field_names`.
- `ComplianceReport` y `TextMatch` validan sus invariantes en construcción.
- Los campos sensibles con tipos no soportados fallan cerrado en lugar de
  devolverse sin transformar.
- La resolución de reglas ya no vive en el repositorio ni en el puerto
  `RuleRepository`: `find_by_field` y `get_detector_rules` se eliminan.
- `DetectorChain` solo detecta; el reemplazo y la política de solapamientos
  pasan a `TextSanitizer`.
- La versión de `pyproject.toml`, el README y el CHANGELOG se alinean en
  `1.2.0`.

### Security

- Los solapamientos entre coincidencias se fusionan antes de reemplazar: no
  quedan caracteres sensibles entre dos intervalos parcialmente solapados.
- Si un clúster mezcla reglas o categorías, se aplica una máscara total a la
  región y el reporte registra todas las firmas implicadas; la estrategia de
  una detección no puede conservar PII de otra.
- Un detector que devuelve un rango fuera del texto o un objeto distinto de
  `TextMatch` provoca `InvalidTextMatchError`; no se ignora la detección.
- `FrozenDict` bloquea también la asignación aumentada (`|=`) y sus copias
  devuelven la misma instancia inmutable.
- Las claves de diccionario también se consideran superficie de exposición.
- La auditoría no ejecuta estrategias de enmascaramiento, por lo que no puede
  alterar el payload ni depender de efectos secundarios.
- Las estructuras cíclicas y excesivamente profundas se rechazan de forma
  explícita en lugar de provocar recursión ilimitada.

## 1.1.0 - 2026-11-30

### Changed

- El producto se renombra a **OCULTALO** y la distribución Python pasa de
  `pii-anonymizer` a `ocultalo`.
- El paquete de importación **no cambia**: la API pública sigue disponible en
  `pii_anonymizer.api` y `pii_anonymizer` para no romper la serie 1.x.
- El repositorio del componente se renombra a
  [danielromo2001/ocultalo](https://github.com/danielromo2001/ocultalo).
  GitHub redirige las URL anteriores.
- La aplicación de demostración se mantiene separada en
  [pii-anonymizer-workshop-app](https://github.com/danielromo2001/pii-anonymizer-workshop-app)
  y **no** consume esta librería.
- El README se reescribe como puerta de entrada para cualquier aplicación
  Python: distingue librería de servicio HTTP, explica el flujo de integración,
  la API pública, los límites y la seguridad.

### Added

- Distribución publicada en PyPI: <https://pypi.org/project/ocultalo/>.
- Licencia MIT declarada en `pyproject.toml` (PEP 639) y publicada en `LICENSE`.
- Sitio de documentación con MkDocs Material y despliegue automático en GitHub
  Pages: <https://danielromo2001.github.io/ocultalo/>.
- Portada renovada con tema negro y violeta, tipografías Space Grotesk/Inter/
  JetBrains Mono, ejemplos de entrada y salida, arquitectura, límites y llamada
  a la acción.
- Índice de documentación en `docs/index.md` y configuración `mkdocs.yml`.
- Flujo de trabajo `.github/workflows/docs.yml` para construir y publicar el
  sitio en cada cambio de `main`.
- Flujo de trabajo `.github/workflows/release.yml` para probar, construir y
  publicar en PyPI mediante Trusted Publishing.
- Diagrama de clases UML editable en
  `docs/02-tecnica/diagrama-clases-componente.drawio`, con Builder, Facade,
  Composite, Strategy, Chain of Responsibility y puertos/adaptadores.
- Diagramas Mermaid de clases y secuencia actualizados a OCULTALO 1.1.0.

### Fixed

- La documentación aclara que `pii-anonymizer` ya existe en PyPI como otro
  proyecto; la instalación correcta de esta librería es `pip install ocultalo`.

## 1.0.0 - 2026-11-24

### Added

- Paquete Python instalable `pii-anonymizer` con Python 3.11+ y cero dependencias de ejecución.
- Arquitectura Limpia con capas `domain`, `application`, `infrastructure` y frontera pública `api`.
- Objetos de valor inmutables `AnonymizationRule`, `TextMatch` y `ComplianceReport`.
- Excepciones de dominio `AnonymizerError` e `InvalidRuleError`.
- Puertos de extensión `MaskingStrategy`, `SensitivePatternDetector` y `SaltProvider`.
- Puerto primario `PiiAnonymizer` con las operaciones `anonymize_map`, `anonymize_text`, `register_rule` y `audit_compliance`.
- Casos de uso `AnonymizeMapUseCase`, `AnonymizeTextUseCase`, `RegisterRuleUseCase` y `AuditComplianceUseCase`.
- Fachada `DefaultPiiAnonymizer` como *Facade/Controller*.
- Cadena de detección `DetectorChain` con resolución de solapamientos y reemplazos de derecha a izquierda.
- Recorrido `Composite` con nodos `DataNode`, `DictNode`, `ListNode` y `ScalarNode`, y contexto *stateless* por invocación.
- Estrategias concretas `PartialMaskStrategy`, `HashMaskStrategy` y `RandomSaltProvider`.
- Detectores `EmailDetector` y `CreditCardDetector`.
- Repositorio `InMemoryRuleRepository` con búsqueda de campos *case-insensitive*.
- `AnonymizerBuilder` fluido con reglas por defecto, inyección de `SaltProvider` y fábricas de adaptadores.
- Reglas por defecto para `email`, `credit_card`, `password`, `token` y `document_id`.
- Suite de pruebas con 49 pruebas, dobles `FixedSaltProviderStub` y `SpyMaskingStrategy`, y cobertura del 97,70 %.
- Aplicación de ejemplo `examples/demo_cli.py` con extensión de teléfonos.
- Documentación funcional (problema, requerimientos, uso, extensión) y técnica (ISO/IEC 25010, C4, UML, SOLID/GRASP y cuatro ADR).

### Security

- La auditoría expone únicamente conteos y metadatos; no incluye valores PII en claro.
- Las operaciones sobre `dict` y `list` retornan copias y nunca mutan la entrada.
- El *salt* se obtiene mediante `secrets.token_hex(16)` en el proveedor por defecto.
