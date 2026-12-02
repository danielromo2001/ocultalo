# ADR-004 — Strategy y Chain of Responsibility para detección y enmascaramiento

- **Estado:** Aceptado
- **Fecha:** 2026-11-24
- **Actualizado:** 2026-12-01
- **Decisores:** Equipo de arquitectura y plataforma
- **Ámbito:** `MaskingStrategy`, `SensitivePatternDetector`, `DetectorChain`, `TextProcessingSession`

## Contexto

La detección de PII en texto no es un algoritmo único: correos, tarjetas y patrones propios del negocio conviven en la misma cadena. Cada categoría puede requerir una transformación distinta (parcial, hash, redacción total).

Además, varias coincidencias pueden:

- Aparecer en la misma línea.
- Solaparse entre categorías.
- Tener longitudes distintas.
- Provenir de detectores de terceros con errores de índices.

El reemplazo secuencial ingenuo (aplicar regla 1, luego regla 2 sobre el texto ya modificado) desplaza índices y puede enmascarar fragmentos ya transformados. Un `if/elif` por categoría cierra el diseño a nuevas extensiones. La versión 1.1.0 conservaba una coincidencia y descartaba el resto del solapamiento, lo que podía dejar visible el fragmento no cubierto por la ganadora.

## Decisión

Combinar dos patrones de comportamiento y separar explícitamente detección de reemplazo:

1. **Strategy** (`MaskingStrategy`): encapsula el algoritmo de transformación (`PartialMaskStrategy`, `HashMaskStrategy`, estrategias de terceros).
2. **Chain of Responsibility** (`DetectorChain` + `_DetectorHandler`): cada eslabón encapsula un `SensitivePatternDetector` y delega en el siguiente. La cadena **solo detecta**: recolecta `TextMatch` y no modifica el texto.
3. **TextProcessingSession** (`application`): resuelve la política de solapamientos y aplica los reemplazos. `TextSanitizer` es la fachada que crea una sesión por operación.

La política de la cadena y de la sesión es:

1. Recolectar todas las `TextMatch` de todos los eslabones.
2. Validar el contrato: un objeto distinto de `TextMatch` o un rango fuera de `0 <= start < end <= len(texto)` lanza `InvalidTextMatchError`.
3. Ordenar por `start` ascendente, longitud descendente y `rule_id` como desempate estable.
4. Fusionar en una única región todas las coincidencias que se solapan o se tocan (`start <= fin_de_la_región`).
5. Si todo el clúster comparte regla y categoría, enmascarar la región con la estrategia de la coincidencia representativa (la primera del clúster).
6. Si el clúster mezcla reglas o categorías, enmascarar la región completa con `*` para no conservar fragmentos que otra estrategia habría ocultado.
7. Aplicar los reemplazos de **derecha a izquierda** para conservar los índices.
8. Retornar el texto y una tupla de `AppliedMask` (`rule_id`, `category`, `start`, `end`) para la auditoría; un clúster mixto aporta una máscara por cada firma `(rule_id, category)`.

La estrategia aplicada proviene de la regla que aportó el detector representativo cuando el clúster es homogéneo. La categoría reportada es la del detector; el `rule_id` es el de la regla. En un clúster mixto se reportan todas las categorías y reglas implicadas.

La auditoría usa `TextProcessingSession.inspect`, que ejecuta la misma resolución de regiones pero **no invoca** `MaskingStrategy.mask`. Así el reporte y el enmascaramiento comparten política sin compartir efectos secundarios.

## Alternativas consideradas

| Alternativa | Ventajas | Desventajas | Decisión |
| --- | --- | --- | --- |
| `if/elif` por categoría | Fácil de leer al inicio | Viola OCP; cada nuevo patrón modifica la cadena; pruebas acopladas | Rechazada |
| Un único regex con alternancia | Una sola pasada, rápido | Difícil de mantener; categorías y estrategias por grupo; sin extensión externa | Rechazada |
| Aplicar cada regla secuencialmente con `str.replace` | Simple | Desplaza índices; vuelve a procesar texto ya enmascarado; no controla solapamientos | Rechazada |
| Conservar solo la coincidencia ganadora y descartar el resto | Menos texto enmascarado; máscara más legible | Deja visible el fragmento de la coincidencia perdedora; riesgo de fuga | Rechazada en 1.2.0 |
| Pipeline funcional de detectores | Composable | No modela responsabilidades ni orden de forma explícita; metadatos dispersos | Rechazada |
| Motor DLP externo | Cobertura amplia | Dependencia, latencia, red, costo, difícil de auditar | Rechazada para la serie 1.x |
| Strategy + Chain con unión de solapamientos | Extensible, determinista, auditable, falla cerrado | Más clases y una política de región que documentar | **Aceptada** |

## Beneficios

- **OCP:** agregar un detector o estrategia no modifica el núcleo.
- **Determinismo:** la política de solapamiento es explícita y reproducible.
- **Sin fuga entre solapamientos:** la región completa se enmascara; si el clúster mezcla reglas o categorías, la máscara total evita conservar fragmentos de otra detección dentro del valor visible.
- **Sin desplazamiento de índices:** el reemplazo derecha-izquierda evita recalcular posiciones.
- **Auditoría pura:** `inspect` comparte la resolución de regiones sin ejecutar estrategias.
- **Aislamiento:** los detectores solo conocen su patrón; las estrategias solo transforman; la sesión solo resuelve y reemplaza.
- **Pruebas:** cada estrategia y detector se prueba de forma independiente; la sesión se prueba con múltiples coincidencias, ventanas solapadas y rangos inválidos.
- **Robustez:** los índices inválidos o los objetos que no son `TextMatch` se rechazan con `InvalidTextMatchError`; el motor falla cerrado en lugar de ignorar una detección defectuosa.

## Costos y trade-offs de implementación

| Costo | Impacto | Mitigación |
| --- | --- | --- |
| Construcción de la cadena por operación de texto | Asignación de objetos por llamada | Número de reglas pequeño; se puede optimizar con caché en el futuro. |
| Sensibilidad al orden de reglas | Ante mismo rango, gana la primera registrada | Documentar; registrar primero la regla prioritaria. |
| La región fusionada puede mezclar estrategias | Un clúster con reglas o categorías distintas pierde el formato específico de cada estrategia | Decisión conservadora: se aplica una máscara total a la región y el reporte conserva todas las firmas; prioriza no dejar PII visible. |
| `AppliedMask` no incluye prioridad | El reporte no explica qué se descartó | Documentar; los conteos reflejan solo las regiones aplicadas. |
| Estrategias aplicadas sobre el fragmento actual | Si una estrategia devuelve texto con PII, no se re-detecta | Es responsabilidad de la estrategia; no se re-procesa por diseño. |
| Un detector lento afecta toda la cadena | Latencia acumulada | Mantener regex acotadas; monitorear; dividir reglas. |
| La cadena se evalúa sobre el texto original | Detección consistente, pero no sobre resultados intermedios | Es la semántica deseada para evitar doble enmascaramiento. |
| Categorías definidas por el detector | Una regla de campo puede reportar la categoría del detector | Documentado en la guía de uso; usar `rule_id` sin detector si se desea otra etiqueta. |

## Consecuencias

- `anonymize_text` obtiene solo reglas con detector; las reglas exclusivas de campo no participan.
- `TextProcessingSession` es stateless entre invocaciones: se reconstruye con las reglas vigentes en cada llamada, por lo que `register_rule` surte efecto de inmediato.
- La auditoría de mapas reutiliza la misma sesión a través de `AuditingTraversalContext`, garantizando coherencia de política entre texto y estructuras.
- Los detectores de terceros deben respetar el contrato de índices y devolver `TextMatch`; la sesión rechaza con `InvalidTextMatchError` las violaciones de ese contrato, aunque no puede corregir un patrón con falsos positivos o falsos negativos.
- Una futura prioridad explícita por regla requerirá ampliar `AnonymizationRule` o la política de orden, manteniendo compatibilidad.
- Un detector que devuelva un intervalo enorme puede agrandar la región fusionada; es el comportamiento conservador esperado.

## Evidencia

- `tests/test_anonymize_text.py`: múltiples correos, tarjetas, texto vacío y sin PII, reemplazos sin desplazamiento.
- `tests/test_extensibility.py`: estrategia de redacción, detector de cédulas, unión de solapamientos, ventanas inválidas y 1.200 detectores.
- `tests/test_builder_and_rules.py`: sustitución de estrategia mediante `SpyMaskingStrategy` y hashes deterministas con `FixedSaltProviderStub`.
- `tests/test_compliance_audit.py`: conteo de hallazgos por categoría y auditoría que no ejecuta estrategias.
- `tests/test_anonymize_map.py`: contenedores anidados, herencia de reglas, claves sanitizadas, colisiones, ciclos y profundidad.

## Referencias

- [Guía de extensión](../../01-funcional/guia-de-extension.md)
- [Diagramas UML](../diagramas-uml.md)
- [Matriz SOLID/GRASP](../matriz-solid-grasp.md)
