# Diagramas UML de OCULTALO

Los diagramas de este documento representan las clases, colaboraciones y flujos reales de **OCULTALO 1.1.0**. La distribución se llama `ocultalo`; el paquete de importación se mantiene como `pii_anonymizer` para preservar la API de la serie 1.x.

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

> Por legibilidad, el diagrama Mermaid usa `DetectorHandler` y `Candidate`. En el código y en el archivo `.drawio` son las clases internas `_DetectorHandler` y `_Candidate`.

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
            +find_by_field(field_name) AnonymizationRule
            +get_detector_rules() list
        }

        class StructureTraverser {
            <<interface>>
            +traverse(data, rules) tuple
        }

        class AnonymizeMapUseCase {
            -RuleRepository _rule_repository
            -StructureTraverser _traverser
            +execute(data) dict
        }

        class AnonymizeTextUseCase {
            -RuleRepository _rule_repository
            +execute(raw_text) str
        }

        class RegisterRuleUseCase {
            -RuleRepository _rule_repository
            +execute(rule) None
        }

        class AuditComplianceUseCase {
            -RuleRepository _rule_repository
            -StructureTraverser _traverser
            +execute(data) ComplianceReport
        }

        class DetectorChain {
            <<service>>
            -DetectorHandler _head
            +apply(text) str
            +apply_detailed(text) tuple
            -_resolve_overlaps(candidates, length)$ list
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
            +__post_init__() None
        }

        class TextMatch {
            +str category
            +int start
            +int end
            +str matched_text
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
    }

    namespace Infrastructure {
        class InMemoryRuleRepository {
            -dict~str, AnonymizationRule~ _rules
            +save(rule) None
            +get_all() list
            +find_by_field(field_name) AnonymizationRule
            +get_detector_rules() list
        }

        class CompositeStructureTraverser {
            +traverse(data, rules) tuple
        }

        class TraversalContext {
            +dict~str, AnonymizationRule~ field_rules
            +tuple~AnonymizationRule~ detector_rules
            +int total_fields_scanned
            +int anonymized_fields_count
            +dict~str, int~ detected_categories
            +dict~str, None~ applied_rule_ids
            -DetectorChain _detector_chain
            +find_field_rule(field_name) AnonymizationRule
            +record_field_mask(rule) None
            +apply_detectors(text) str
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
    AnonymizeTextUseCase ..> DetectorChain : «create»
    RegisterRuleUseCase --> RuleRepository
    RegisterRuleUseCase ..> InvalidRuleError : valida
    AuditComplianceUseCase --> RuleRepository
    AuditComplianceUseCase --> StructureTraverser
    AuditComplianceUseCase ..> ComplianceReport : retorna

    %% Cadena de responsabilidad
    DetectorChain *-- DetectorHandler : head
    DetectorHandler --> DetectorHandler : next
    DetectorHandler --> AnonymizationRule : usa
    DetectorHandler --> SensitivePatternDetector : usa
    DetectorChain ..> Candidate : «create»
    DetectorChain ..> AppliedMask : «create»
    DetectorChain ..> TextMatch : usa
    DetectorChain ..> MaskingStrategy : aplica

    %% Puertos y adaptadores
    InMemoryRuleRepository ..|> RuleRepository
    CompositeStructureTraverser ..|> StructureTraverser
    CompositeStructureTraverser ..> TraversalContext : «create»
    CompositeStructureTraverser ..> DictNode : «create»
    CompositeStructureTraverser ..> ComplianceReport : retorna
    TraversalContext --> DetectorChain : usa
    TraversalContext --> AnonymizationRule : indexa
    TraversalContext ..> AppliedMask : contabiliza

    %% Composite
    DataNode <|-- DictNode
    DataNode <|-- ListNode
    DataNode <|-- ScalarNode
    DataNode o-- DataNode : children 0..*
    DictNode ..> ScalarNode : «create» si hay regla
    DictNode ..> ListNode : «create» para listas
    DictNode ..> DictNode : «create» para mapas
    ListNode ..> DataNode : «create» por elemento
    ScalarNode --> AnonymizationRule : field_rule 0..1
    ScalarNode --> TraversalContext : usa
    ScalarNode ..> MaskingStrategy : aplica
    ScalarNode ..> DetectorChain : delega texto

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
    AnonymizationRule ..> InvalidRuleError : lanza
```

### 2.1 Clases por paquete

| Paquete | Clases e interfaces | Rol |
| --- | --- | --- |
| `api` | `AnonymizerBuilder` | Builder, fábrica estática y único *Composition Root*. |
| `application` | `PiiAnonymizer`, `DefaultPiiAnonymizer`, cuatro casos de uso, `RuleRepository`, `StructureTraverser`, `DetectorChain`, `DetectorHandler`, `Candidate`, `AppliedMask` | Orquestación, fachada, puertos secundarios y cadena de detección. |
| `domain` | `AnonymizationRule`, `TextMatch`, `ComplianceReport`, `MaskingStrategy`, `SensitivePatternDetector`, `SaltProvider`, `AnonymizerError`, `InvalidRuleError` | Modelo inmutable, excepciones y puertos de extensión. |
| `infrastructure` | `InMemoryRuleRepository`, `CompositeStructureTraverser`, `TraversalContext`, `DataNode`, `DictNode`, `ListNode`, `ScalarNode`, `PartialMaskStrategy`, `HashMaskStrategy`, `RandomSaltProvider`, `EmailDetector`, `CreditCardDetector` | Adaptadores concretos de persistencia, recorrido, estrategias y detección. |

### 2.2 Patrones representados

| Patrón | Clases | Lectura |
| --- | --- | --- |
| **Builder** | `AnonymizerBuilder` | Encadena configuración y construye un `PiiAnonymizer` completo. |
| **Facade** | `DefaultPiiAnonymizer` | Expone una fachada única y delega cada operación en su caso de uso. |
| **Composite** | `DataNode`, `DictNode`, `ListNode`, `ScalarNode` | `DictNode` y `ListNode` contienen otros `DataNode`; `ScalarNode` es la hoja. |
| **Strategy** | `MaskingStrategy`, `PartialMaskStrategy`, `HashMaskStrategy` | La regla selecciona el algoritmo de enmascaramiento en tiempo de ejecución. |
| **Chain of Responsibility** | `DetectorChain`, `DetectorHandler` | Cada eslabón detecta y delega en el siguiente; la cadena resuelve solapamientos. |
| **Ports & Adapters** | `PiiAnonymizer`, `RuleRepository`, `StructureTraverser`, `MaskingStrategy`, `SensitivePatternDetector`, `SaltProvider` y sus adaptadores | El núcleo depende de abstracciones; la infraestructura las implementa. |
| **Value Objects** | `AnonymizationRule`, `TextMatch`, `ComplianceReport`, `AppliedMask`, `Candidate` | Datos inmutables y validados; no exponen PII en reportes. |

### 2.3 Notas de lectura

- `AnonymizationRule` valida en `__post_init__` que exista `rule_id`, estrategia y al menos un criterio (`field_names` o `detector`).
- `ComplianceReport` copia defensivamente el diccionario y la tupla; no contiene valores originales ni la copia sanitizada.
- `AppliedMask` y `Candidate` son metadatos internos de la cadena; `AppliedMask` no incluye el valor original ni el enmascarado.
- `TraversalContext` se crea en cada invocación de `traverse`; el adaptador `CompositeStructureTraverser` no conserva estado entre llamadas.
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
    participant Ctx as TraversalContext
    participant Node as DictNode / ScalarNode
    participant Chain as DetectorChain
    participant Det as SensitivePatternDetector
    participant Strat as MaskingStrategy

    Client->>Facade: anonymize_map(data)
    Facade->>UC: execute(data)
    UC->>Repo: get_all()
    Repo-->>UC: list de AnonymizationRule
    UC->>Trav: traverse(data, rules)
    Trav->>Ctx: crear contexto por invocación
    Note over Ctx: field_rules, detector_rules y conteos en cero
    Trav->>Node: DictNode(data).process(context)

    loop Por cada clave y valor
        Node->>Ctx: find_field_rule(key)
        Ctx-->>Node: regla o None

        alt Campo sensible con valor escalar
            Node->>Node: ScalarNode(value, rule).process(context)
            Node->>Strat: mask(valor como texto)
            Strat-->>Node: valor enmascarado
            Node->>Ctx: record_field_mask(rule)
        else Contenedor anidado
            Node->>Node: DictNode / ListNode.process(context)
            Note over Node: Recursión Composite, se crean nuevas estructuras
        else Texto sin regla de campo
            Node->>Ctx: apply_detectors(texto)
            Ctx->>Chain: apply_detailed(texto)
            Chain->>Det: detect(texto)
            Det-->>Chain: list de TextMatch
            Chain->>Chain: filtrar y resolver solapamientos
            loop De derecha a izquierda
                Chain->>Strat: mask(fragmento)
                Strat-->>Chain: fragmento enmascarado
            end
            Chain-->>Ctx: texto sanitizado + AppliedMask
            Ctx->>Ctx: acumular categorías, campos y reglas
            Ctx-->>Node: texto sanitizado
        end
    end

    Node-->>Trav: diccionario sanitizado
    Trav->>Trav: construir ComplianceReport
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
    participant Chain as DetectorChain
    participant Det as SensitivePatternDetector
    participant Strat as MaskingStrategy

    Client->>Facade: anonymize_text(raw_text)
    Facade->>UC: execute(raw_text)
    UC->>Repo: get_detector_rules()
    Repo-->>UC: reglas con detector
    UC->>Chain: DetectorChain(rules)
    UC->>Chain: apply(raw_text)
    Chain->>Det: detect(raw_text)
    Det-->>Chain: list de TextMatch
    Chain->>Chain: resolver solapamientos
    Chain->>Strat: mask(coincidencia)
    Strat-->>Chain: reemplazo
    Chain-->>UC: texto sanitizado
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
    participant Trav as CompositeStructureTraverser
    participant Report as ComplianceReport

    Client->>Facade: audit_compliance(data)
    Facade->>UC: execute(data)
    UC->>Repo: get_all()
    Repo-->>UC: reglas activas
    UC->>Trav: traverse(data, rules)
    Trav-->>UC: (sanitized, report)
    UC->>Report: descartar sanitized y retornar report
    UC-->>Facade: ComplianceReport
    Facade-->>Client: ComplianceReport
    Note over Client,Report: El reporte contiene conteos y metadatos, nunca valores PII.
```

## 7. Trazabilidad código-diagrama

| Elemento del diagrama | Archivo fuente |
| --- | --- |
| `AnonymizerBuilder` | `src/pii_anonymizer/api/builder.py` |
| `PiiAnonymizer`, `RuleRepository`, `StructureTraverser` | `src/pii_anonymizer/_internal/application/ports.py` |
| `DefaultPiiAnonymizer` | `src/pii_anonymizer/_internal/application/facade.py` |
| Casos de uso | `src/pii_anonymizer/_internal/application/use_cases/` |
| `DetectorChain`, `DetectorHandler`, `Candidate`, `AppliedMask` | `src/pii_anonymizer/_internal/application/services/detector_chain.py` |
| `AnonymizationRule`, `TextMatch`, `ComplianceReport` | `src/pii_anonymizer/_internal/domain/models.py` |
| `MaskingStrategy`, `SensitivePatternDetector`, `SaltProvider` | `src/pii_anonymizer/_internal/domain/ports.py` |
| `AnonymizerError`, `InvalidRuleError` | `src/pii_anonymizer/_internal/domain/exceptions.py` |
| `InMemoryRuleRepository` | `src/pii_anonymizer/_internal/infrastructure/persistence/in_memory_rule_repo.py` |
| `CompositeStructureTraverser`, `TraversalContext`, nodos Composite | `src/pii_anonymizer/_internal/infrastructure/traversal/composite.py` |
| `PartialMaskStrategy`, `HashMaskStrategy`, `RandomSaltProvider` | `src/pii_anonymizer/_internal/infrastructure/strategies/` |
| `EmailDetector`, `CreditCardDetector` | `src/pii_anonymizer/_internal/infrastructure/detectors/` |

## 8. Cómo mantener los diagramas

1. Modifique el archivo `.drawio` en Draw.io y guárdelo como XML sin comprimir.
2. Actualice el diagrama Mermaid y las secuencias de este documento si cambia una clase, firma o relación.
3. Verifique que el XML sea válido y que no haya cajas solapadas.
4. Ejecute `mkdocs build --strict` para comprobar que los enlaces y el sitio siguen siendo válidos.
5. Mantenga la coherencia con [Arquitectura C4](arquitectura-c4.md), [Matriz SOLID/GRASP](matriz-solid-grasp.md) y los ADR.
