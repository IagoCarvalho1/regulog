# Agentic PDF-to-Datalog Conversion Pipeline

*How regulog converts FCA regulatory PDFs into executable Datalog rules using specialized LLM agents and embedding-based knowledge injection*

## The Challenge: From Natural Language Regulations to Formal Logic

**Input**: FCA regulatory PDF with natural language rules like:
> "A firm must not recommend high-risk products unless the client has appropriate knowledge and experience"

**Output**: Executable Datalog rules:
```datalog
fca_violation(firm_id, "inappropriate_recommendation") :-
    provides_advice(firm_id, client_id, advice_id),
    recommends_product(advice_id, product_id),
    product_risk_level(product_id, "high"),
    !adequate_knowledge_and_experience(client_id, product_id).
```

**Core Innovation**: Use specialized LLM agents with embedding-based knowledge injection to handle this translation systematically and reliably.

## Agent Architecture Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│  PDF Analysis   │────▶│  Classification  │────▶│   Translation   │────▶│   Validation     │────▶│   Integration   │
│     Agent       │    │      Agent       │    │      Agent      │    │      Agent       │    │      Agent      │
└─────────────────┘    └──────────────────┘    └─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │                       │                       │
         ▼                       ▼                       ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│Extract structure│    │Classify rule     │    │Generate Datalog │    │Check syntax &    │    │Combine into     │
│Identify rules   │    │Assess complexity │    │Apply patterns   │    │logical validity  │    │executable system│
│Map references   │    │Determine domain  │    │Handle ambiguity │    │Verify coverage   │    │Generate tests   │
└─────────────────┘    └──────────────────┘    └─────────────────┘    └──────────────────┘    └─────────────────┘

                            Each agent receives optimized context via embedding-based retrieval
                                                        │
                                                        ▼
                                              ┌─────────────────┐
                                              │ Vector Database │
                                              │ (FCA-Datalog    │
                                              │  Library)       │
                                              └─────────────────┘
```

## Agent Specifications

### 1. PDF Analysis Agent

**Purpose**: Structure extraction and initial rule identification

```python
class PDFAnalysisAgent:
    def __init__(self, embedding_retriever):
        self.retriever = embedding_retriever
        self.pdf_processor = PDFProcessor()

    def analyze_fca_document(self, pdf_path):
        # Extract text and structure
        document_structure = self.pdf_processor.extract_hierarchical_structure(pdf_path)

        # Get context for PDF analysis patterns
        context = self.retriever.get_analysis_context(document_structure)

        # LLM analysis with injected context
        analysis_prompt = f"""
        {context}

        Analyze this FCA document structure and identify:
        1. Individual rule statements
        2. Cross-references and dependencies
        3. Defined terms and their scope
        4. Exception and exemption clauses

        Document: {document_structure}
        """

        return self.llm_analyze(analysis_prompt)

    def extract_rule_statements(self, document_analysis):
        """Extract individual regulatory statements for classification"""
        return {
            'primary_rules': [...],      # Main obligations/prohibitions
            'definitions': [...],        # Term definitions
            'exceptions': [...],         # Exception clauses
            'cross_references': [...],   # References to other rules
            'examples': [...]           # Illustrative examples
        }
```

### 2. Classification Agent

**Purpose**: Categorize rules by type, complexity, and domain

```python
class ClassificationAgent:
    def __init__(self, embedding_retriever):
        self.retriever = embedding_retriever
        self.classifier_model = ClassificationModel()

    def classify_regulatory_content(self, rule_statements):
        classifications = []

        for rule in rule_statements:
            # Get classification context based on rule content
            classification_context = self.retriever.get_classification_context(rule.text)

            # Embedding-based rule type prediction
            rule_embedding = self.create_rule_embedding(rule.text)
            predicted_type = self.classifier_model.classify_rule_type(rule_embedding)

            # Domain identification
            fca_domain = self.identify_fca_domain(rule_embedding, classification_context)

            # Complexity assessment
            complexity = self.assess_rule_complexity(rule, classification_context)

            classifications.append({
                'rule_id': rule.id,
                'rule_text': rule.text,
                'rule_type': predicted_type,     # quantifiable, subjective, procedural
                'fca_domain': fca_domain,        # COBS, PROD, GENPRU, etc.
                'complexity': complexity,        # simple, moderate, complex
                'ambiguity_markers': self.identify_ambiguous_terms(rule.text),
                'embedding': rule_embedding
            })

        return classifications

    def identify_fca_domain(self, rule_embedding, context):
        """Use embedding similarity to identify FCA domain"""
        domain_embeddings = context['domain_embeddings']
        similarities = {
            domain: cosine_similarity(rule_embedding, embedding)
            for domain, embedding in domain_embeddings.items()
        }
        return max(similarities, key=similarities.get)
```

### 3. Translation Agent

**Purpose**: Convert natural language rules to Datalog using relevant patterns

```python
class TranslationAgent:
    def __init__(self, embedding_retriever, datalog_engine):
        self.retriever = embedding_retriever
        self.datalog_engine = datalog_engine

    def translate_to_datalog(self, classified_rule):
        # Get highly relevant translation context
        translation_context = self.retriever.retrieve_translation_context(
            rule_embedding=classified_rule['embedding'],
            rule_type=classified_rule['rule_type'],
            fca_domain=classified_rule['fca_domain'],
            complexity=classified_rule['complexity']
        )

        # Construct specialized prompt
        translation_prompt = f"""
        {translation_context}

        Translate this FCA rule to Datalog:

        Original Rule: {classified_rule['rule_text']}
        Rule Type: {classified_rule['rule_type']}
        FCA Domain: {classified_rule['fca_domain']}
        Complexity: {classified_rule['complexity']}
        Ambiguous Terms: {classified_rule['ambiguity_markers']}

        Requirements:
        1. Use provided patterns as templates
        2. Apply conservative interpretation for ambiguous terms
        3. Include clear entity relationships
        4. Generate both violation detection and compliance verification rules
        """

        # Generate initial translation
        initial_datalog = self.llm_translate(translation_prompt)

        # Syntax validation and repair
        validated_datalog = self.validate_and_repair_syntax(initial_datalog)

        # Conservative interpretation application
        if classified_rule['ambiguity_markers']:
            conservative_datalog = self.apply_conservative_interpretation(
                validated_datalog,
                classified_rule['ambiguity_markers'],
                translation_context['conservative_guidelines']
            )
            return conservative_datalog

        return validated_datalog

    def apply_conservative_interpretation(self, datalog_rules, ambiguous_terms, guidelines):
        """Apply conservative thresholds for ambiguous regulatory terms"""
        for term in ambiguous_terms:
            if term in guidelines['conservative_mappings']:
                conservative_rule = guidelines['conservative_mappings'][term]
                datalog_rules = self.replace_ambiguous_with_conservative(
                    datalog_rules, term, conservative_rule
                )
        return datalog_rules
```

### 4. Validation Agent

**Purpose**: Ensure correctness, consistency, and completeness

```python
class ValidationAgent:
    def __init__(self, embedding_retriever, datalog_engine):
        self.retriever = embedding_retriever
        self.datalog_engine = datalog_engine
        self.syntax_validator = DatalogSyntaxValidator()

    def validate_datalog_translation(self, datalog_rules, original_rule, classification):
        # Get validation-specific context
        validation_context = self.retriever.get_validation_context(
            datalog_rules, original_rule, classification
        )

        validation_results = {
            'syntax_validation': self.validate_syntax(datalog_rules),
            'logical_consistency': self.check_logical_consistency(datalog_rules),
            'completeness_check': self.verify_rule_completeness(datalog_rules, original_rule),
            'fca_compliance_mapping': self.verify_fca_mapping(datalog_rules, classification),
            'conservative_interpretation_check': self.verify_conservative_approach(datalog_rules)
        }

        return validation_results

    def validate_syntax(self, datalog_rules):
        """Validate Datalog syntax using Soufflé parser"""
        try:
            self.datalog_engine.parse(datalog_rules)
            return {'valid': True, 'errors': []}
        except SyntaxError as e:
            return {'valid': False, 'errors': [str(e)]}

    def check_logical_consistency(self, datalog_rules):
        """Check for logical contradictions and circular dependencies"""
        # Parse rules into dependency graph
        dependency_graph = self.build_dependency_graph(datalog_rules)

        # Check for cycles
        cycles = self.detect_cycles(dependency_graph)

        # Check for contradictions
        contradictions = self.detect_contradictions(datalog_rules)

        return {
            'consistent': len(cycles) == 0 and len(contradictions) == 0,
            'cycles': cycles,
            'contradictions': contradictions
        }

    def verify_rule_completeness(self, datalog_rules, original_rule):
        """Ensure all aspects of original rule are captured"""
        # Extract key obligations from original rule
        obligations = self.extract_obligations(original_rule)

        # Check if each obligation is represented in Datalog
        coverage = {}
        for obligation in obligations:
            coverage[obligation] = self.check_obligation_coverage(obligation, datalog_rules)

        completeness_score = sum(coverage.values()) / len(coverage)

        return {
            'complete': completeness_score >= 0.95,
            'coverage_score': completeness_score,
            'missing_obligations': [k for k, v in coverage.items() if not v]
        }
```

### 5. Integration Agent

**Purpose**: Combine validated rules into coherent, executable system

```python
class IntegrationAgent:
    def __init__(self, embedding_retriever, datalog_engine):
        self.retriever = embedding_retriever
        self.datalog_engine = datalog_engine

    def integrate_datalog_rules(self, validated_rules):
        # Get integration patterns and best practices
        integration_context = self.retriever.get_integration_context(validated_rules)

        # Resolve cross-rule dependencies
        dependency_resolved_rules = self.resolve_dependencies(validated_rules)

        # Optimize rule execution order
        execution_order = self.optimize_execution_order(dependency_resolved_rules)

        # Generate unified rule base
        unified_rules = self.create_unified_rule_base(dependency_resolved_rules, execution_order)

        # Generate test cases
        test_cases = self.generate_compliance_test_cases(unified_rules)

        # Create Squirrel integration code
        squirrel_integration = self.generate_squirrel_integration(unified_rules)

        return {
            'unified_datalog': unified_rules,
            'execution_order': execution_order,
            'test_cases': test_cases,
            'squirrel_integration': squirrel_integration,
            'documentation': self.generate_integration_documentation(validated_rules)
        }

    def generate_squirrel_integration(self, datalog_rules):
        """Generate Squirrel code that uses Datalog results for business audit trails"""
        squirrel_code = f"""
        // Generated Squirrel integration for FCA compliance verification
        function verify_fca_compliance(client_data, advice_data) {{
            print("=== FCA Compliance Verification ===" );

            // Execute Datalog analysis
            local datalog_results = souffle_engine.execute({datalog_rules});

            // Generate business audit trail
            foreach(violation in datalog_results.violations) {{
                print("⚠️ VIOLATION DETECTED: " + violation.type);
                print("   Client: " + violation.client_id);
                print("   Rule: " + violation.fca_rule);
                print("   Details: " + violation.description);
                print("   Required Action: " + violation.required_action);
            }}

            return {{
                formal_proof: datalog_results.mathematical_derivation,
                business_audit_trail: get_execution_trace(),
                regulatory_examination_ready: true,
                violations: datalog_results.violations,
                compliance_status: datalog_results.violations.len() == 0
            }};
        }}
        """
        return squirrel_code
```

## Embedding-Based Context Injection

Each agent receives optimized context through the embedding retrieval system:

### Context Retrieval Examples

```python
# Translation Agent Context Retrieval
translation_context = embedding_retriever.retrieve_relevant_components(
    query_embedding=rule_embedding,
    agent_type="translation",
    filters={
        'fca_domain': 'COBS',
        'rule_type': 'subjective',
        'complexity': 'moderate'
    },
    max_tokens=1200
)

# Returns:
{
    'datalog_patterns': [
        'knowledge_assessment_pattern',
        'suitability_violation_pattern',
        'conservative_interpretation_pattern'
    ],
    'translation_examples': [
        'cobs_9_2_similar_translation',
        'subjective_term_handling_example'
    ],
    'interpretation_guidelines': [
        'conservative_knowledge_assessment',
        'suitability_warning_requirements'
    ]
}
```

## End-to-End Example

### Input: FCA COBS 9.2.1R
*"A firm must obtain the necessary information regarding the client's knowledge and experience in the investment field relevant to the specific type of product or service."*

### Agent Processing Pipeline:

**1. PDF Analysis Agent Output:**
```json
{
  "rule_id": "COBS_9_2_1R",
  "rule_text": "A firm must obtain the necessary information regarding the client's knowledge and experience...",
  "rule_structure": {
    "obligation": "must obtain",
    "subject": "firm",
    "object": "information",
    "qualifiers": ["necessary", "relevant"]
  },
  "cross_references": ["COBS 9.2.2R", "COBS 9.3.1R"]
}
```

**2. Classification Agent Output:**
```json
{
  "rule_type": "procedural_with_subjective_elements",
  "fca_domain": "COBS",
  "complexity": "moderate",
  "ambiguity_markers": ["necessary information", "relevant to specific type"],
  "quantifiable_aspects": ["obtain information", "before advice"],
  "subjective_aspects": ["necessary", "relevant"]
}
```

**3. Translation Agent Output:**
```datalog
% FCA COBS 9.2.1R - Knowledge Assessment Requirement
knowledge_assessment_required(firm_id, client_id, product_id) :-
    firm(firm_id),
    client(client_id),
    product(product_id),
    intends_to_provide_advice(firm_id, client_id, product_id).

% Conservative interpretation of "necessary information"
adequate_knowledge_assessment(client_id, product_id) :-
    documented_knowledge_level(client_id, asset_class),
    documented_experience_level(client_id, asset_class),
    product_asset_class(product_id, asset_class),
    assessment_date_recent(client_id, Date),
    Date >= (current_date - 365).  % Conservative: annual refresh

% Violation detection
fca_violation(firm_id, "inadequate_knowledge_assessment") :-
    knowledge_assessment_required(firm_id, client_id, product_id),
    !adequate_knowledge_assessment(client_id, product_id).
```

**4. Validation Agent Output:**
```json
{
  "syntax_valid": true,
  "logical_consistency": true,
  "completeness_score": 0.95,
  "fca_compliance_verified": true,
  "conservative_interpretation_applied": true
}
```

**5. Integration Agent Output:**
```datalog
% Complete FCA compliance rule base
% Dependencies resolved, execution order optimized

% Base facts
firm(firm_id).
client(client_id).
product(product_id).

% Knowledge assessment rules (from COBS 9.2.1R)
[... integrated rules ...]

% Test cases generated
test_case_1 :-
    firm("FIRM001"),
    client("CLIENT001"),
    product("HIGH_RISK_CRYPTO"),
    !documented_knowledge_level("CLIENT001", "crypto"),
    fca_violation("FIRM001", "inadequate_knowledge_assessment").
```

## Performance Characteristics

### Expected Metrics:
- **Processing Speed**: 5-15 seconds per regulatory rule
- **Translation Accuracy**: 90%+ for quantifiable rules, 85%+ for subjective rules
- **Context Relevance**: 95%+ of injected library components used in translation
- **Scalability**: Linear scaling with PDF size and rule count

### Quality Assurance:
- **Human Validation**: Expert review of 10% of translations
- **Regression Testing**: Automated test suite for rule changes
- **Continuous Learning**: Feedback loop improves embedding retrieval over time

---

This agentic approach with embedding-based context injection transforms the intractable problem of **general natural language to formal logic conversion** into a **systematic, scalable, and reliable regulatory compliance automation system**.