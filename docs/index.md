# OCULTALO

**Detección, enmascaramiento y auditoría de PII en memoria para aplicaciones Python.**

OCULTALO es una librería Python 3.11+ que sanitiza textos y estructuras anidadas antes de que lleguen a logs, exportaciones, soporte o modelos analíticos. Se ejecuta dentro del proceso de la aplicación, sin servidor, sin base de datos y sin dependencias de ejecución.

[Instalar y empezar](https://github.com/danielromo2001/ocultalo#4-quickstart){ .md-button .md-button--primary }
[Ver el repositorio](https://github.com/danielromo2001/ocultalo){ .md-button }

## Qué ofrece

| Operación | Entrada | Salida |
| --- | --- | --- |
| `anonymize_map` | Diccionario anidado | Copia sanitizada sin mutar la entrada |
| `anonymize_text` | Texto plano | Texto con PII enmascarada |
| `register_rule` | `AnonymizationRule` | Regla registrada o reemplazada |
| `audit_compliance` | Diccionario anidado | `ComplianceReport` con conteos, sin valores PII |

## Cómo se consume

OCULTALO es una **librería**, no un servicio HTTP. La API pública se importa desde `pii_anonymizer.api`:

```python
from pii_anonymizer.api import AnonymizerBuilder

anonymizer = AnonymizerBuilder().with_default_rules().build()
print(anonymizer.anonymize_text("Contacto: ana@example.com"))
```

| Concepto | Valor |
| --- | --- |
| Distribución | `ocultalo` |
| Importación | `pii_anonymizer` |
| Entrada pública | `pii_anonymizer.api` |
| Servidor HTTP | No |
| Dependencias de ejecución | Ninguna |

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

- Versión documentada: **1.1.0**.
- Distribución renombrada a **OCULTALO** (`ocultalo`); el import `pii_anonymizer` se mantiene estable.
- Suite de **49 pruebas** y **97,70 % de cobertura** (medición de 1.0.0; 1.1.0 no modifica el código de la librería).
- La app de taller es un repositorio separado y **no consume** la librería.

## Límites

Los detectores incluidos son basados en expresiones regulares para correo y tarjeta; no son modelos de lenguaje ni NER. Las máscaras parciales conservan extremos y el hash es irreversible, pero no cifrado. Revise la sección de seguridad del [README](https://github.com/danielromo2001/ocultalo#8-seguridad-y-límites) antes de usarlo con datos de alta sensibilidad.
