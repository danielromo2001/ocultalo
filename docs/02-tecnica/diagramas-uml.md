# Diagramas UML de OCULTALO

Los diagramas de este documento representan las clases, colaboraciones y flujos reales de **OCULTALO 1.2.0**. La distribución se llama `ocultalo`; el paquete de importación se mantiene como `pii_anonymizer` para preservar la API de la serie 1.x.

## 1. Diagrama de clases editable

El componente tiene un diagrama UML editable en Draw.io:

| Alcance | Archivo | Contenido |
| --- | --- | --- |
| OCULTALO | [diagrama-clases-componente.drawio](diagrama-clases-componente.drawio) | Paquetes `api`, `application`, `domain` e `infrastructure`; clases, interfaces, relaciones UML y patrones Builder, Facade, Composite, Strategy, Chain of Responsibility y Ports & Adapters. |

El archivo se abre y edita con [Draw.io](https://app.diagrams.net/) o con la aplicación de escritorio. Las relaciones usan notación UML:

| Relación | Notación | Uso en el diagrama |
| --- | --- | --- |
| Realización | Línea discontinua con triángulo hueco | Una clase implementa una interfaz o puerto. |
| Herencia | Línea continua con triángulo hueco | `InvalidRuleError` hereda de `AnonymizerError`. |
| Dependencia | Línea discontinua con flecha abierta | Uso, creación o delegación. |
| Asociación | Línea continua | Una clase conoce o referencia a otra. |
| Agregación | Rombo hueco | El todo contiene partes que pueden existir aparte. |
| Composición | Rombo relleno | El todo posee y gestiona sus partes. |

La app de demostración tiene su **propio diagrama independiente** en su repositorio:
[diagrama-clases-app-taller.drawio](https://github.com/danielromo2001/pii-anonymizer-workshop-app/blob/main/docs/diagrama-clases-app-taller.drawio).
No es una figura combinada con la del componente: cada repositorio documenta su alcance. La app **no consume** la librería.

## 2. Diagrama de clases

> Por legibilidad, el diagrama Mermaid usa `DetectorHandler` y `Candidate`. En el código son las clases internas `_DetectorHandler` y `_Candidate`.

```mermaid
classDiagram
    direction TB

    namespace Api {
        class AnonymizerBuilder {
            -dict~str, AnonymizationRule~ _pending_rules
            -SaltProvider _salt_provider
            -bool _include_defaults
            +with_default_rules() AnonymizerBuilder
            +add_rule(rule) AnonymizerBuilder
            +with_salt_provider(provider) AnonymizerBuilder
            +build() PiiAnonymizer
            +partial_mask_strategy(prefix, suffix, char)$ MaskingStrategy
            +hash_mask_strategy(provider, length)$ MaskingStrategy
            +email_detector()$ SensitivePatternDetector
            +credit_card_detector()$ SensitivePatternDetector
            -_default_rules(provider) list
        }
    }

    namespace Application {
        class PiiAnonymizer {
            <<interface>>
            +anonymize_map(data) dict
            +anonymize_text(raw_text) str
            +register_rule(rule) None
            +audit_compliance(data) ComplianceReport
        }

        class DefaultPiiAnonymizer {
            -AnonymizeMapUseCase _anonymize_map_use_case
            -AnonymizeTextUseCase _anonymize_text_use_case
            -RegisterRuleUseCase _register_rule_use_case
            -AuditComplianceUseCase _audit_compliance_use_case
            +anonymize_map(data) dict
            +anonymize_text(raw_text) str
            +register_rule(rule) None
            +audit_compliance(data) ComplianceReport
        }

        class RuleRepository {
            <<interface>>
            +save(rule) None
            +get_all() list
        }

        class StructureTraverser {
            <<interface>>
            +traverse(data) tuple
        }

        class AnonymizeMapUseCase {
            -RuleRepository _rule_repository
            -StructureTraverser _traverser
            +execute(data) dict
        }

        class AnonymizeTextUseCase {
            -RuleRepository _rule_repository
            -TextSanitizer _text_sanitizer
            +execute(raw_text) str
        }

        class RegisterRuleUseCase {
            -RuleRepository _rule_repository
            +execute(rule) None
        }

        class AuditComplianceUseCase {
            -RuleRepository _rule_repository
            -StructureTraverser _auditor
            +execute(data) ComplianceReport
        }

        class RuleIndex {
            +Mapping~str, AnonymizationRule~ field_rules
            +tuple~AnonymizationRule~ detector_rules
            +from_rules(rules)$ RuleIndex
            +find_field_rule(field_name) AnonymizationRule
        }

        class TextSanitizer {
            +mask(text, rules) str
            +session(detector_rules) TextProcessingSession
        }

        class TextProcessingSession {
            -DetectorChain _chain
            +sanitize(text, rule_id) tuple
            +inspect(text, rule_id) tuple
            -_resolve(text, rule_id) list
        }

        class DetectorChain {
            <<service>>
            -DetectorHandler _head
            +detect(text) list
        }

        class DetectorHandler {
            -AnonymizationRule _rule
            -SensitivePatternDetector _detector
            -DetectorHandler _next
            +set_next(next_handler) DetectorHandler
            +handle(text, collected) None
        }

        class Candidate {
            +TextMatch match
            +MaskingStrategy strategy
            +str rule_id
            +str category
        }

        class AppliedMask {
            +str rule_id
            +str category
            +int start
            +int end
        }
    }

    namespace Domain {
        class AnonymizationRule {
            +str rule_id
            +MaskingStrategy strategy
            +tuple~str~ field_names
            +SensitivePatternDetector detector
            +tuple~str~ normalized_field_names
            +__post_init__() None
        }

        class TextMatch {
            +str category
            +int start
            +int end
            +str matched_text
            +__post_init__() None
        }

        class ComplianceReport {
            +int total_fields_scanned
            +int anonymized_fields_count
            +dict~str, int~ detected_categories
            +tuple~str~ applied_rule_ids
            +__post_init__() None
        }

        class MaskingStrategy {
            <<interface>>
            +mask(raw_value) str
        }

        class SensitivePatternDetector {
            <<interface>>
            +category str
            +detect(text) list~TextMatch~
        }

        class SaltProvider {
            <<interface>>
            +get_salt() str
        }

        class AnonymizerError {
        }

        class InvalidRuleError {
        }

        class InvalidTextMatchError {
        }

        class UnsupportedValueError {
        }

        class RecursiveStructureError {
        }

        class KeyCollisionError {
        }
    }

    namespace Infrastructure {
        class InMemoryRuleRepository {
            -dict~str, AnonymizationRule~ _rules
            +save(rule) None
            +get_all() list
        }

        class CompositeStructureTraverser {
            -TextSanitizer _text_sanitizer
            -NodeRegistry _registry
            +traverse(data) tuple
        }

        class CompositeComplianceAuditor {
            -TextSanitizer _text_sanitizer
            -NodeRegistry _registry
            +traverse(data) tuple
        }

        class TraversalContext {
            <<abstract>>
            +RuleIndex rule_index
            +int total_fields_scanned
            +int anonymized_fields_count
            +dict~str, int~ detected_categories
            +dict~str, None~ applied_rule_ids
            +find_field_rule(field_name) AnonymizationRule
            +create_node(value, field_rule) DataNode
            +transform_key(key) object
            +container(value) Iterator
            +process_scalar(value, field_rule) object
            +record_applied(applied) None
            +build_report() ComplianceReport
        }

        class MaskingTraversalContext {
            +transform_key(key) object
            +process_scalar(value, field_rule) object
        }

        class AuditingTraversalContext {
            +process_scalar(value, field_rule) object
        }

        class NodeRegistry {
            -list _factories
            +register(value_type, factory) NodeRegistry
            +create(value, field_rule) DataNode
        }

        class DataNode {
            <<abstract>>
            +process(context) object
        }

        class DictNode {
            -dict _data
            +process(context) dict
        }

        class ListNode {
            -list _data
            +process(context) list
        }

        class TupleNode {
            -tuple _data
            +process(context) tuple
        }

        class SetNode {
            -set _data
            +process(context) set
        }

        class ScalarNode {
            -object _value
            -AnonymizationRule _field_rule
            +process(context) object
        }

        class PartialMaskStrategy {
            -int _visible_prefix
            -int _visible_suffix
            -str _mask_char
            +mask(raw_value) str
            -_mask_core(value) str
        }

        class HashMaskStrategy {
            -SaltProvider _salt_provider
            -int _prefix_length
            +mask(raw_value) str
        }

        class RandomSaltProvider {
            +get_salt() str
        }

        class EmailDetector {
            -Pattern _PATTERN
            +category str
            +detect(text) list~TextMatch~
        }

        class CreditCardDetector {
            -Pattern _PATTERN
            +category str
            +detect(text) list~TextMatch~
        }
    }

    %% Frontera pública y Composition Root
    AnonymizerBuilder ..> DefaultPiiAnonymizer : «create»
    AnonymizerBuilder ..> InMemoryRuleRepository : «create»
    AnonymizerBuilder ..> CompositeStructureTraverser : «create»
    AnonymizerBuilder ..> CompositeComplianceAuditor : «create»
    AnonymizerBuilder ..> TextSanitizer : «create»
    AnonymizerBuilder ..> PartialMaskStrategy : «create»
    AnonymizerBuilder ..> HashMaskStrategy : «create»
    AnonymizerBuilder ..> RandomSaltProvider : «create»
    AnonymizerBuilder ..> EmailDetector : «create»
    AnonymizerBuilder ..> CreditCardDetector : «create»
    AnonymizerBuilder ..> AnonymizationRule : construye
    AnonymizerBuilder ..> AnonymizeMapUseCase : «create»
    AnonymizerBuilder ..> AnonymizeTextUseCase : «create»
    AnonymizerBuilder ..> RegisterRuleUseCase : «create»
    AnonymizerBuilder ..> AuditComplianceUseCase : «create»

    %% Fachada y casos de uso
    DefaultPiiAnonymizer ..|> PiiAnonymizer
    DefaultPiiAnonymizer --> AnonymizeMapUseCase : delega
    DefaultPiiAnonymizer --> AnonymizeTextUseCase : delega
    DefaultPiiAnonymizer --> RegisterRuleUseCase : delega
    DefaultPiiAnonymizer --> AuditComplianceUseCase : delega
    DefaultPiiAnonymizer ..> ComplianceReport : retorna

    AnonymizeMapUseCase --> RuleRepository
    AnonymizeMapUseCase --> StructureTraverser
    AnonymizeTextUseCase --> RuleRepository
    AnonymizeTextUseCase --> TextSanitizer
    RegisterRuleUseCase --> RuleRepository
    RegisterRuleUseCase ..> InvalidRuleError : valida
    AuditComplianceUseCase --> RuleRepository
    AuditComplianceUseCase --> StructureTraverser
    AuditComplianceUseCase ..> ComplianceReport : retorna

    %% Índice y procesamiento de texto
    RuleIndex --> AnonymizationRule : indexa
    TextSanitizer ..> RuleIndex : recibe reglas
    TextSanitizer ..> TextProcessingSession : «create»
    TextProcessingSession --> DetectorChain : usa
    TextProcessingSession --> MaskingStrategy : aplica
    TextProcessingSession ..> AppliedMask : «create»
    DetectorChain *-- DetectorHandler : head
    DetectorHandler --> DetectorHandler : next
    DetectorHandler --> AnonymizationRule : usa
    DetectorHandler --> SensitivePatternDetector : usa
    DetectorChain ..> Candidate : «create»

    %% Puertos y adaptadores de recorrido
    InMemoryRuleRepository ..|> RuleRepository
    CompositeStructureTraverser ..|> StructureTraverser
    CompositeComplianceAuditor ..|> StructureTraverser
    CompositeStructureTraverser ..> MaskingTraversalContext : «create»
    CompositeComplianceAuditor ..> AuditingTraversalContext : «create»
    CompositeStructureTraverser ..> NodeRegistry : usa
    CompositeComplianceAuditor ..> NodeRegistry : usa
    TraversalContext --> RuleIndex : usa
    TraversalContext --> TextProcessingSession : usa
    TraversalContext --> NodeRegistry : usa
    TraversalContext ..> AppliedMask : contabiliza
    TraversalContext ..> ComplianceReport : «create»
    MaskingTraversalContext --|> TraversalContext
    AuditingTraversalContext --|> TraversalContext
    NodeRegistry ..> DataNode : «create»

    %% Composite
    DataNode <|-- DictNode
    DataNode <|-- ListNode
    DataNode <|-- TupleNode
    DataNode <|-- SetNode
    DataNode <|-- ScalarNode
    DictNode ..> DataNode : «create» por valor
    ListNode ..> DataNode : «create» por elemento
    TupleNode ..> DataNode : «create» por elemento
    SetNode ..> DataNode : «create» por elemento
    ScalarNode --> AnonymizationRule : field_rule 0..1
    ScalarNode --> TraversalContext : usa

    %% Strategy
    AnonymizationRule --> MaskingStrategy : strategy 1
    AnonymizationRule --> SensitivePatternDetector : detector 0..1
    PartialMaskStrategy ..|> MaskingStrategy
    HashMaskStrategy ..|> MaskingStrategy
    HashMaskStrategy --> SaltProvider : usa
    RandomSaltProvider ..|> SaltProvider
    EmailDetector ..|> SensitivePatternDetector
    CreditCardDetector ..|> SensitivePatternDetector
    EmailDetector ..> TextMatch : «create»
    CreditCardDetector ..> TextMatch : «create»
    SensitivePatternDetector ..> TextMatch : retorna

    %% Excepciones
    InvalidRuleError --|> AnonymizerError
    InvalidTextMatchError --|> AnonymizerError
    UnsupportedValueError --|> AnonymizerError
    RecursiveStructureError --|> AnonymizerError
    KeyCollisionError --|> AnonymizerError
    AnonymizationRule ..> InvalidRuleError : lanza
    TextMatch ..> InvalidTextMatchError : lanza
    DictNode ..> KeyCollisionError : lanza
    TraversalContext ..> RecursiveStructureError : lanza
    MaskingTraversalContext ..> UnsupportedValueError : lanza
```

### 2.1 Clases por paquete

| Paquete | Clases e interfaces | Rol |
| --- | --- | --- |
| `api` | `AnonymizerBuilder` | Builder, fábrica estática y único *Composition Root*. |
| `application` | `PiiAnonymizer`, `DefaultPiiAnonymizer`, cuatro casos de uso, `RuleRepository`, `StructureTraverser`, `RuleIndex`, `TextSanitizer`, `TextProcessingSession`, `DetectorChain`, `DetectorHandler`, `Candidate`, `AppliedMask` | Orquestación, fachada, puertos secundarios, índice de reglas, procesamiento de texto y cadena de detección. |
| `domain` | `AnonymizationRule`, `TextMatch`, `ComplianceReport`, `MaskingStrategy`, `SensitivePatternDetector`, `SaltProvider`, `AnonymizerError`, `InvalidRuleError`, `InvalidTextMatchError`, `UnsupportedValueError`, `RecursiveStructureError`, `KeyCollisionError` | Modelo inmutable, excepciones y puertos de extensión. |
| `infrastructure` | `InMemoryRuleRepository`, `CompositeStructureTraverser`, `CompositeComplianceAuditor`, `TraversalContext`, `MaskingTraversalContext`, `AuditingTraversalContext`, `NodeRegistry`, `DataNode`, `DictNode`, `ListNode`, `TupleNode`, `SetNode`, `ScalarNode`, `PartialMaskStrategy`, `HashMaskStrategy`, `RandomSaltProvider`, `EmailDetector`, `CreditCardDetector` | Adaptadores concretos de persistencia, recorrido, contextos, estrategias y detección. |

### 2.2 Patrones representados

| Patrón | Clases | Lectura |
| --- | --- | --- |
| **Builder** | `AnonymizerBuilder` | Encadena configuración y construye un `PiiAnonymizer` completo. |
| **Facade** | `DefaultPiiAnonymizer` | Expone una fachada única y delega cada operación en su caso de uso. |
| **Composite** | `DataNode`, `DictNode`, `ListNode`, `TupleNode`, `SetNode`, `ScalarNode` | Los nodos contenedores contienen otros `DataNode`; `ScalarNode` es la hoja. `NodeRegistry` desacopla la creación. |
| **Strategy** | `MaskingStrategy`, `PartialMaskStrategy`, `HashMaskStrategy` | La regla selecciona el algoritmo de enmascaramiento en tiempo de ejecución. |
| **Chain of Responsibility** | `DetectorChain`, `DetectorHandler` | Cada eslabón detecta y delega en el siguiente; la cadena solo recolecta coincidencias. |
| **Session / Template Method** | `TextProcessingSession`, `TextSanitizer` | Resuelve la unión de solapamientos y aplica los reemplazos; la auditoría reutiliza la resolución sin ejecutar estrategias. |
| **Strategy contextual** | `TraversalContext`, `MaskingTraversalContext`, `AuditingTraversalContext` | El mismo Composite produce una copia sanitizada o un reporte según el contexto. |
| **Ports & Adapters** | `PiiAnonymizer`, `RuleRepository`, `StructureTraverser`, `MaskingStrategy`, `SensitivePatternDetector`, `SaltProvider` y sus adaptadores | El núcleo depende de abstracciones; la infraestructura las implementa. |
| **Value Objects** | `AnonymizationRule`, `TextMatch`, `ComplianceReport`, `AppliedMask`, `Candidate` | Datos inmutables y validados; no exponen PII en reportes. |

### 2.3 Notas de lectura

- `AnonymizationRule` valida en `__post_init__` que exista `rule_id`, estrategia y al menos un criterio (`field_names` o `detector`), y normaliza `field_names` a una tupla.
- `TextMatch` valida categoría no vacía y rangos no negativos; `ComplianceReport` copia defensivamente el diccionario y la tupla.
- `AppliedMask` y `Candidate` son metadatos internos; `AppliedMask` no incluye el valor original ni el enmascarado.
- `RuleIndex` centraliza la normalización `casefold` y la precedencia de reglas; el repositorio ya no implementa búsquedas de dominio.
- `TextProcessingSession` no guarda estado entre llamadas; `sanitize` aplica estrategias y `inspect` solo devuelve las regiones que se cubrirían.
- `MaskingTraversalContext` crea una copia sanitizada; `AuditingTraversalContext` cuenta hallazgos sin invocar `MaskingStrategy.mask`.
- `TraversalContext` se crea en cada invocación de `traverse`; los adaptadores no conservan estado entre llamadas.
- `DefaultPiiAnonymizer` no contiene lógica de negocio: solo traduce la llamada al caso de uso responsable.
- `AnonymizerBuilder` es la única clase que conoce simultáneamente las cuatro capas; esa excepción está confinada a la frontera pública.
- La app de taller no aparece en este diagrama porque es un repositorio separado y no consume la librería.

## 3. Diagrama de secuencia: `anonymize_map`

```mermaid
sequenceDiagram
    autonumber
    actor Client as Cliente
    participant Facade as DefaultPiiAnonymizer
    participant UC as AnonymizeMapUseCase
    participant Repo as InMemoryRuleRepository
    participant Trav as CompositeStructureTraverser
    participant Ctx as MaskingTraversalContext
    participant Node as DictNode / ListNode / ScalarNode
    participant Session as TextProcessingSession
    participant Chain as DetectorChain
    participant Det as SensitivePatternDetector
    participant Strat as MaskingStrategy

    Client->>Facade: anonymize_map(data)
    Facade->>UC: execute(data)
    UC->>Repo: get_all()
    Repo-->>UC: list de AnonymizationRule
    UC->>Trav: traverse(data)
    Trav->>Trav: RuleIndex.from_rules(rules)
    Trav->>Ctx: crear contexto de enmascaramiento
    Trav->>Node: DictNode(data).process(context)

    loop Por cada clave y valor
        Node->>Ctx: find_field_rule(key)
        Ctx-->>Node: regla o None
        Node->>Ctx: transform_key(key)
        Ctx->>Session: sanitize(clave)
        Session-->>Ctx: clave sanitizada

        alt Campo sensible con valor escalar
            Node->>Node: ScalarNode(value, rule).process(context)
            alt La regla tiene detector y el valor es texto
                Node->>Ctx: process_scalar(value, rule)
                Ctx->>Session: sanitize(value, rule_id)
                Session->>Chain: detect(value)
                Chain->>Det: detect(value)
                Det-->>Chain: list de TextMatch
                Chain-->>Session: candidatos
                Session->>Session: fusionar solapamientos
                Session->>Strat: mask(región representativa)
                Strat-->>Session: reemplazo
                Session-->>Ctx: texto + AppliedMask
            else Regla sin detector o valor no textual
                Node->>Strat: mask(valor como texto)
                Strat-->>Node: valor enmascarado
                Node->>Ctx: record_field_rule(rule)
            end
        else Contenedor anidado
            Node->>Ctx: create_node(valor, field_rule)
            Note over Node,Ctx: NodeRegistry elige DictNode, ListNode, TupleNode o SetNode
            Node->>Node: process(context)
            Note over Node: Recursión Composite; se crean nuevas estructuras
        else Texto sin regla de campo
            Node->>Ctx: process_scalar(texto, None)
            Ctx->>Session: sanitize(texto)
            Session->>Chain: detect(texto)
            Chain->>Det: detect(texto)
            Det-->>Chain: list de TextMatch
            Chain-->>Session: candidatos
            Session->>Session: fusionar solapamientos
            loop Regiones de derecha a izquierda
                Session->>Strat: mask(fragmento)
                Strat-->>Session: fragmento enmascarado
            end
            Session-->>Ctx: texto sanitizado + AppliedMask
            Ctx->>Ctx: acumular categorías, campos y reglas
            Ctx-->>Node: texto sanitizado
        end
    end

    Node-->>Trav: diccionario sanitizado
    Trav-->>UC: (sanitized, report)
    UC-->>Facade: sanitized
    Facade-->>Client: dict sanitizado
    Note over Client,Facade: La entrada original nunca se muta.
```

## 4. Diagrama de secuencia: `anonymize_text`

```mermaid
sequenceDiagram
    autonumber
    actor Client as Cliente
    participant Facade as DefaultPiiAnonymizer
    participant UC as AnonymizeTextUseCase
    participant Repo as InMemoryRuleRepository
    participant Sanitizer as TextSanitizer
    participant Session as TextProcessingSession
    participant Chain as DetectorChain
    participant Det as SensitivePatternDetector
    participant Strat as MaskingStrategy

    Client->>Facade: anonymize_text(raw_text)
    Facade->>UC: execute(raw_text)
    UC->>Repo: get_all()
    Repo-->>UC: reglas activas
    UC->>Sanitizer: mask(raw_text, rules)
    Sanitizer->>Session: TextProcessingSession(rules)
    Session->>Chain: detect(raw_text)
    Chain->>Det: detect(raw_text)
    Det-->>Chain: list de TextMatch
    Chain-->>Session: candidatos
    Session->>Session: validar rangos (fallo cerrado)
    Session->>Session: ordenar y fusionar solapamientos
    loop Regiones de derecha a izquierda
        Session->>Strat: mask(región)
        Strat-->>Session: reemplazo
    end
    Session-->>Sanitizer: texto sanitizado
    Sanitizer-->>UC: texto sanitizado
    UC-->>Facade: texto sanitizado
    Facade-->>Client: str
```

## 5. Diagrama de secuencia: `register_rule`

```mermaid
sequenceDiagram
    autonumber
    actor Client as Cliente
    participant Facade as DefaultPiiAnonymizer
    participant UC as RegisterRuleUseCase
    participant Repo as InMemoryRuleRepository
    participant Rule as AnonymizationRule

    Client->>Facade: register_rule(rule)
    Facade->>UC: execute(rule)
    UC->>Rule: validar instancia e invariantes
    alt Regla inválida
        Rule-->>UC: InvalidRuleError
        UC-->>Facade: InvalidRuleError
        Facade-->>Client: excepción
    else Regla válida
        UC->>Repo: save(rule)
        Repo-->>UC: None
        UC-->>Facade: None
        Facade-->>Client: None
    end
    Note over Repo: La regla queda en memoria; reemplaza otra con el mismo rule_id.
```

## 6. Diagrama de secuencia: `audit_compliance`

```mermaid
sequenceDiagram
    autonumber
    actor Client as Cliente
    participant Facade as DefaultPiiAnonymizer
    participant UC as AuditComplianceUseCase
    participant Repo as InMemoryRuleRepository
    participant Auditor as CompositeComplianceAuditor
    participant Ctx as AuditingTraversalContext
    participant Session as TextProcessingSession
    participant Report as ComplianceReport

    Client->>Facade: audit_compliance(data)
    Facade->>UC: execute(data)
    UC->>Repo: get_all()
    Repo-->>UC: reglas activas
    UC->>Auditor: traverse(data)
    Auditor->>Ctx: crear contexto de auditoría
    Auditor->>Ctx: recorrer Composite
    loop Por cada hoja
        Ctx->>Session: inspect(texto)
        Session-->>Ctx: AppliedMask (sin ejecutar estrategias)
        Ctx->>Ctx: acumular conteos y categorías
    end
    Ctx-->>Auditor: ComplianceReport
    Auditor-->>UC: report
    UC-->>Facade: ComplianceReport
    Facade-->>Client: ComplianceReport
    Note over Client,Report: El reporte contiene conteos y metadatos, nunca valores PII.
    Note over Ctx,Session: La auditoría no invoca MaskingStrategy.mask.
```

## 7. Trazabilidad código-diagrama

| Elemento del diagrama | Archivo fuente |
| --- | --- |
| `AnonymizerBuilder` | `src/pii_anonymizer/api/builder.py` |
| `PiiAnonymizer`, `RuleRepository`, `StructureTraverser` | `src/pii_anonymizer/_internal/application/ports.py` |
| `DefaultPiiAnonymizer` | `src/pii_anonymizer/_internal/application/facade.py` |
| Casos de uso | `src/pii_anonymizer/_internal/application/use_cases/` |
| `DetectorChain`, `DetectorHandler`, `Candidate`, `AppliedMask`, `TextProcessingSession`, `TextSanitizer`, `RuleIndex` | `src/pii_anonymizer/_internal/application/services/` |
| `AnonymizationRule`, `TextMatch`, `ComplianceReport` | `src/pii_anonymizer/_internal/domain/models.py` |
| `MaskingStrategy`, `SensitivePatternDetector`, `SaltProvider` | `src/pii_anonymizer/_internal/domain/ports.py` |
| `AnonymizerError`, `InvalidRuleError`, `InvalidTextMatchError`, `UnsupportedValueError`, `RecursiveStructureError`, `KeyCollisionError` | `src/pii_anonymizer/_internal/domain/exceptions.py` |
| `InMemoryRuleRepository` | `src/pii_anonymizer/_internal/infrastructure/persistence/in_memory_rule_repo.py` |
| `CompositeStructureTraverser`, `CompositeComplianceAuditor` | `src/pii_anonymizer/_internal/infrastructure/traversal/composite.py` |
| `TraversalContext`, `MaskingTraversalContext`, `AuditingTraversalContext` | `src/pii_anonymizer/_internal/infrastructure/traversal/context.py` |
| `NodeRegistry`, `DataNode`, `DictNode`, `ListNode`, `TupleNode`, `SetNode`, `ScalarNode` | `src/pii_anonymizer/_internal/infrastructure/traversal/nodes.py` |
| `PartialMaskStrategy`, `HashMaskStrategy`, `RandomSaltProvider` | `src/pii_anonymizer/_internal/infrastructure/strategies/` |
| `EmailDetector`, `CreditCardDetector` | `src/pii_anonymizer/_internal/infrastructure/detectors/` |

## 8. Cómo mantener los diagramas

1. Modifique el archivo `.drawio` en Draw.io y guárdelo como XML sin comprimir.
2. Actualice el diagrama Mermaid y las secuencias de este documento si cambia una clase, firma o relación.
3. Verifique que el XML sea válido y que no haya cajas solapadas.
4. Ejecute `mkdocs build --strict` para comprobar que los enlaces y el sitio siguen siendo válidos.
5. Mantenga la coherencia con [Arquitectura C4](arquitectura-c4.md), [Matriz SOLID/GRASP](matriz-solid-grasp.md) y los ADR.
