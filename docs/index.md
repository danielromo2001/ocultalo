---
template: home.html
description: OCULTALO es una librería Python para detectar, enmascarar y auditar PII en memoria, sin servidor ni dependencias de ejecución.
hide:
  - navigation
  - toc
---

## Documentación

### Funcional

- [Problema y escenarios](01-funcional/problema-y-escenarios.md) — por qué existe y qué casos cubre.
- [Requerimientos funcionales](01-funcional/requerimientos-funcionales.md) — casos de uso y criterios verificables.
- [Guía de uso](01-funcional/guia-de-uso.md) — las cuatro operaciones con ejemplos y errores.
- [Guía de extensión](01-funcional/guia-de-extension.md) — estrategias, detectores y *salt* propios.

### Técnica

- [Arquitectura C4](02-tecnica/arquitectura-c4.md) — contexto, contenedores y componentes.
- [Diagramas UML](02-tecnica/diagramas-uml.md) — clases, patrones y secuencias.
- [Calidad ISO/IEC 25010](02-tecnica/calidad-iso25010.md) — evaluación de mantenibilidad y seguridad.
- [Matriz SOLID/GRASP](02-tecnica/matriz-solid-grasp.md) — justificación de decisiones de diseño.

### Decisiones de arquitectura

- [ADR-001: Arquitectura Limpia y aislamiento de la API](02-tecnica/adr/001-arquitectura-limpia-y-aislamiento-api.md)
- [ADR-002: Patrón creacional Builder](02-tecnica/adr/002-patron-creacional-builder.md)
- [ADR-003: Patrón estructural Composite](02-tecnica/adr/003-patron-estructural-composite.md)
- [ADR-004: Patrones de comportamiento Strategy y Chain](02-tecnica/adr/004-patrones-comportamiento-strategy-chain.md)
- [ADR-005: Evaluación de migración a Rust](02-tecnica/adr/005-evaluacion-migracion-rust.md)

## Estado

- Versión documentada: **1.2.0**, publicada en [PyPI](https://pypi.org/project/ocultalo/).
- Distribución **`ocultalo`**; el import **`pii_anonymizer`** se mantiene estable.
- Suite de **78 pruebas** y **98,63 % de cobertura** con Python 3.14.5.
- CI con matriz Python 3.11–3.14, `ruff`, `mypy` y umbral de cobertura.
