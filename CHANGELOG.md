# Changelog

Todos los cambios relevantes de este proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto se adhiere a [Versionado Semántico](https://semver.org/lang/es/).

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
