# Multi-Document Rule Generation Architecture

*Updated regulog architecture for regulatory rule sets derived from multiple source documents*

## The Multi-Document Reality

**Regulatory compliance requires processing multiple interconnected documents**:

### Financial Services Example
```
FCA Investment Advice Compliance Rules =
  ├── COBS 9 (Suitability Requirements)
  ├── COBS 4 (Client Communication)
  ├── SYSC 10 (Conflicts of Interest)
  ├── TC App 2.1 (Retail Client Classification)
  ├── FG21/1 (Guidance on Suitability)
  └── PS21/23 (Policy Statement Updates)
```

### Data Privacy Example
```
GDPR Compliance Rules =
  ├── GDPR Regulation (EU) 2016/679
  ├── UK Data Protection Act 2018
  ├── ICO Guidance Documents
  ├── EDPB Guidelines 4/2019
  ├── Adequacy Decision Updates
  └── Case Law References
```

### AI Governance Example
```
EU AI Act Compliance Rules =
  ├── AI Act Regulation (EU) 2024/1689
  ├── Delegated Acts (forthcoming)
  ├── Harmonised Standards (EN)
  ├── Commission Guidelines
  ├── EDPS Technical Guidance
  └── Member State Implementation
```

## Updated Architecture: Document Set Processing

### Multi-Document Processing Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                     Multi-Document Rule Generation Pipeline                              │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                         │
│  DOCUMENT SET INPUT                                                                     │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐                    │
│  │ Primary Regs    │    │ Guidance Docs   │    │ Policy Updates  │                    │
│  │ - COBS 9        │    │ - FG21/1        │    │ - PS21/23       │                    │
│  │ - COBS 4        │    │ - ICO Guidance  │    │ - Court Cases   │                    │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘                    │
│           │                       │                       │                           │
│           ▼                       ▼                       ▼                           │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐   │
│  │                     INDIVIDUAL DOCUMENT PROCESSING                              │   │
│  │  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐    │   │
│  │  │ PDF Analysis  │  │Classification │  │ Translation   │  │ Validation    │    │   │
│  │  │ Agent         │  │ Agent         │  │ Agent         │  │ Agent         │    │   │
│  │  └───────────────┘  └───────────────┘  └───────────────┘  └───────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────────────────┘   │
│           │                       │                       │                           │
│           ▼                       ▼                       ▼                           │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐   │
│  │                     RULE SET AGGREGATION & MERGING                             │   │
│  │  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐    │   │
│  │  │ Cross-Doc     │  │ Rule Priority │  │ Conflict      │  │ Unified Rule  │    │   │
│  │  │ Reference     │  │ Resolution    │  │ Resolution    │  │ Base Creation │    │   │
│  │  │ Mapping       │  │               │  │               │  │               │    │   │
│  │  └───────────────┘  └───────────────┘  └───────────────┘  └───────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────────────────┘   │
│           │                                                                             │
│           ▼                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐   │
│  │                     UNIFIED SRF OUTPUT                                         │   │
│  │  • Single coherent rule set                                                    │   │
│  │  • Multi-document provenance tracking                                          │   │
│  │  • Conflict resolution documentation                                           │   │
│  │  • Rule hierarchy and dependencies                                             │   │
│  └─────────────────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

## Updated SRF Format: Multi-Document Support

### Enhanced SRF Header
```rust
#[derive(Debug, Serialize, Deserialize)]
pub struct SRFHeader {
    pub magic: [u8; 8],
    pub version: u32,
    pub rule_count: u64,
    pub source_document_count: u32,        // NEW: Number of source documents
    pub document_index_offset: u64,        // NEW: Offset to document index
    pub rule_provenance_offset: u64,       // NEW: Offset to rule-document mapping
    pub conflict_resolution_offset: u64,   // NEW: Offset to conflict resolution data
    pub index_offset: u64,
    pub vector_offset: u64,
    pub metadata_offset: u64,
    pub checksum: u64,
    pub reserved: [u8; 8],                 // Reduced from 16 to accommodate new fields
}
```

### Document Provenance Tracking
```rust
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SourceDocument {
    pub document_id: String,
    pub document_title: String,
    pub document_type: DocumentType,        // Primary, Guidance, Update, Case Law
    pub authority: String,                  // FCA, ICO, Commission, Court
    pub version: String,
    pub effective_date: Option<String>,
    pub file_path: String,
    pub document_hash: String,              // For integrity verification
    pub processing_timestamp: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum DocumentType {
    PrimaryRegulation,    // Core regulatory text
    GuidanceDocument,     // Interpretive guidance
    PolicyStatement,      // Policy updates and clarifications
    CaseLaw,             // Court decisions and precedents
    TechnicalStandard,   // Technical implementation standards
    Amendment,           // Amendments to existing regulations
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RuleProvenance {
    pub rule_id: String,
    pub source_documents: Vec<DocumentContribution>,
    pub primary_source: String,             // Main document ID
    pub derivation_method: DerivationMethod,
    pub confidence_sources: Vec<f32>,       // Confidence per source
    pub conflict_resolutions: Vec<ConflictResolution>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DocumentContribution {
    pub document_id: String,
    pub contribution_type: ContributionType,
    pub source_section: String,             // Section/article reference
    pub rule_fragment: String,              // Specific text contributing to rule
    pub contribution_weight: f32,           // How much this source contributes
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum ContributionType {
    PrimaryDefinition,     // Main rule definition
    Clarification,         // Clarifies ambiguous terms
    Exception,             // Adds exceptions or conditions
    Amendment,             // Modifies existing rule
    Example,               // Provides examples or illustrations
    CrossReference,        // References related requirements
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ConflictResolution {
    pub conflict_id: String,
    pub conflicting_sources: Vec<String>,   // Document IDs with conflicts
    pub conflict_description: String,
    pub resolution_method: ResolutionMethod,
    pub resolution_rationale: String,
    pub final_interpretation: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum ResolutionMethod {
    HierarchicalPriority,  // Primary regulation overrides guidance
    TemporalPriority,      // Later documents override earlier ones
    SpecificityPriority,   // More specific rules override general ones
    ExpertInterpretation,  // Manual resolution by domain expert
    ConservativeApproach,  // Choose most restrictive interpretation
}
```

### Updated Compiled Rule Structure
```rust
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SRFCompiledRule {
    pub rule_id: String,
    pub rule_text: String,
    pub datalog_code: String,
    pub squirrel_code: String,
    pub entities: Vec<String>,
    pub relationships: Vec<String>,
    pub thresholds: Vec<String>,
    pub cross_references: Vec<String>,
    pub embedding: Vec<f32>,
    pub metadata: RuleMetadata,

    // NEW: Multi-document fields
    pub provenance: RuleProvenance,         // Source document tracking
    pub document_fragments: Vec<String>,    // Original text fragments from sources
    pub confidence_by_source: HashMap<String, f32>, // Confidence per source doc
    pub last_updated: String,               // When rule was last modified
    pub update_reason: Option<String>,      // Why rule was updated
}
```

## Multi-Document Processing Implementation

### Document Set Coordinator
```python
class DocumentSetProcessor:
    """Coordinates processing of multiple documents into unified rule set"""

    def __init__(self, vertical: str):
        self.vertical = vertical
        self.individual_processors = []
        self.rule_aggregator = RuleAggregator()
        self.conflict_resolver = ConflictResolver()

    async def process_document_set(self,
                                 document_paths: List[Path],
                                 document_metadata: List[Dict[str, Any]],
                                 output_srf_path: Path) -> DocumentSetResult:
        """Process multiple documents into unified rule set"""

        # Phase 1: Process each document individually
        individual_results = []
        for i, (doc_path, metadata) in enumerate(zip(document_paths, document_metadata)):
            self.logger.info(f"Processing document {i+1}/{len(document_paths)}: {doc_path.name}")

            result = await self.process_single_document(doc_path, metadata)
            individual_results.append(result)

        # Phase 2: Map cross-document references
        cross_references = await self.map_cross_document_references(individual_results)

        # Phase 3: Aggregate and merge rules
        aggregated_rules = await self.rule_aggregator.aggregate_rules(
            individual_results, cross_references
        )

        # Phase 4: Resolve conflicts
        resolved_rules = await self.conflict_resolver.resolve_conflicts(aggregated_rules)

        # Phase 5: Create unified rule base
        unified_rule_base = await self.create_unified_rule_base(resolved_rules)

        # Phase 6: Generate SRF with multi-document provenance
        srf_result = await self.write_multi_document_srf(unified_rule_base, output_srf_path)

        return DocumentSetResult(
            document_count=len(document_paths),
            total_rules=len(unified_rule_base),
            conflicts_resolved=len(self.conflict_resolver.get_conflicts()),
            srf_path=output_srf_path,
            processing_metadata=self.get_processing_metadata()
        )

class RuleAggregator:
    """Aggregates rules from multiple documents"""

    async def aggregate_rules(self,
                            individual_results: List[DocumentProcessingResult],
                            cross_references: Dict[str, List[str]]) -> List[AggregatedRule]:
        """Combine rules from multiple sources"""

        # Group rules by semantic similarity
        rule_groups = await self.group_semantically_similar_rules(individual_results)

        aggregated_rules = []
        for group in rule_groups:
            if len(group) == 1:
                # Single source rule - straightforward
                aggregated_rule = self.create_single_source_rule(group[0])
            else:
                # Multi-source rule - requires aggregation
                aggregated_rule = await self.merge_multi_source_rules(group)

            aggregated_rules.append(aggregated_rule)

        return aggregated_rules

    async def merge_multi_source_rules(self, rule_group: List[ExtractedRule]) -> AggregatedRule:
        """Merge multiple rules that address the same requirement"""

        # Identify primary source (usually the primary regulation)
        primary_rule = self.identify_primary_source(rule_group)

        # Collect contributions from other sources
        contributions = []
        for rule in rule_group:
            if rule.source_document != primary_rule.source_document:
                contribution = DocumentContribution(
                    document_id=rule.source_document,
                    contribution_type=self.classify_contribution_type(rule, primary_rule),
                    source_section=rule.section_reference,
                    rule_fragment=rule.rule_text,
                    contribution_weight=self.calculate_contribution_weight(rule, primary_rule)
                )
                contributions.append(contribution)

        # Create unified rule text
        unified_text = await self.create_unified_rule_text(primary_rule, contributions)

        # Generate unified Datalog and Squirrel code
        unified_datalog = await self.generate_unified_datalog(primary_rule, contributions)
        unified_squirrel = await self.generate_unified_squirrel(primary_rule, contributions)

        return AggregatedRule(
            base_rule=primary_rule,
            contributions=contributions,
            unified_text=unified_text,
            unified_datalog=unified_datalog,
            unified_squirrel=unified_squirrel,
            aggregation_confidence=self.calculate_aggregation_confidence(rule_group)
        )

class ConflictResolver:
    """Resolves conflicts between rules from different sources"""

    def __init__(self, vertical: str):
        self.vertical = vertical
        self.resolution_strategies = self.load_resolution_strategies()
        self.detected_conflicts = []

    async def resolve_conflicts(self, aggregated_rules: List[AggregatedRule]) -> List[ResolvedRule]:
        """Detect and resolve conflicts between aggregated rules"""

        # Phase 1: Detect conflicts
        conflicts = await self.detect_conflicts(aggregated_rules)

        # Phase 2: Classify conflict types
        classified_conflicts = self.classify_conflicts(conflicts)

        # Phase 3: Apply resolution strategies
        resolved_rules = []
        for rule in aggregated_rules:
            if rule.rule_id in [c.rule_id for c in conflicts]:
                resolved_rule = await self.resolve_rule_conflicts(rule, classified_conflicts)
            else:
                resolved_rule = ResolvedRule.from_aggregated(rule)

            resolved_rules.append(resolved_rule)

        return resolved_rules

    async def detect_conflicts(self, rules: List[AggregatedRule]) -> List[RuleConflict]:
        """Detect conflicts between rules"""

        conflicts = []

        # Check for direct contradictions
        contradictions = self.find_contradictory_rules(rules)
        conflicts.extend(contradictions)

        # Check for threshold conflicts
        threshold_conflicts = self.find_threshold_conflicts(rules)
        conflicts.extend(threshold_conflicts)

        # Check for procedural conflicts
        procedural_conflicts = self.find_procedural_conflicts(rules)
        conflicts.extend(procedural_conflicts)

        self.detected_conflicts = conflicts
        return conflicts

    def load_resolution_strategies(self) -> Dict[str, ResolutionStrategy]:
        """Load vertical-specific conflict resolution strategies"""

        strategies = {
            "financial_services": {
                "hierarchy": ["primary_regulation", "technical_standards", "guidance", "policy_statements"],
                "temporal_override": True,  # Later documents can override earlier ones
                "conservative_approach": True,  # When in doubt, choose stricter interpretation
                "expert_escalation": ["complex_derivatives", "cross_border_activities"]
            },
            "data_privacy": {
                "hierarchy": ["gdpr_regulation", "national_dpa_act", "regulatory_guidance", "edpb_guidelines"],
                "temporal_override": False,  # GDPR provisions generally stable
                "conservative_approach": True,  # Privacy-protective approach
                "expert_escalation": ["international_transfers", "automated_decision_making"]
            },
            "ai_governance": {
                "hierarchy": ["ai_act_regulation", "delegated_acts", "harmonised_standards", "guidance"],
                "temporal_override": True,  # Rapidly evolving field
                "conservative_approach": True,  # Risk-based approach
                "expert_escalation": ["high_risk_systems", "general_purpose_ai"]
            }
        }

        return strategies.get(self.vertical, {})
```

## Quality Testing for Multi-Document Rule Sets

### Enhanced Quality Validation
```python
class MultiDocumentQualityTestAgent(SimilarityQualityTestAgent):
    """Extended quality testing for multi-document rule generation"""

    def __init__(self, vertical: str):
        super().__init__(vertical)
        self.multi_doc_signature = dspy.ChainOfThought(
            "rule_set, source_documents, conflicts_resolved -> quality_assessment"
        )

    async def test_multi_document_quality(self,
                                        srf_reader: SRFReader,
                                        source_documents: List[SourceDocument]) -> MultiDocQualityResult:
        """Comprehensive quality testing for multi-document rule sets"""

        quality_tests = [
            self.test_source_coverage(srf_reader, source_documents),
            self.test_conflict_resolution_quality(srf_reader),
            self.test_provenance_accuracy(srf_reader, source_documents),
            self.test_cross_reference_validity(srf_reader),
            self.test_rule_consistency_across_sources(srf_reader),
        ]

        results = await asyncio.gather(*quality_tests)

        overall_score = self.calculate_overall_multi_doc_score(results)

        return MultiDocQualityResult(
            overall_score=overall_score,
            source_coverage_score=results[0],
            conflict_resolution_score=results[1],
            provenance_accuracy_score=results[2],
            cross_reference_validity_score=results[3],
            consistency_score=results[4],
            quality_passed=overall_score >= self.get_multi_doc_threshold()
        )

    async def test_source_coverage(self,
                                 srf_reader: SRFReader,
                                 source_documents: List[SourceDocument]) -> float:
        """Test that all important source content is represented"""

        # Load all rules from SRF
        all_rules = srf_reader.load_rules_by_filter(None, None)

        # Check coverage of each source document
        coverage_scores = []
        for doc in source_documents:
            doc_coverage = await self.assess_document_coverage(all_rules, doc)
            coverage_scores.append(doc_coverage)

        return sum(coverage_scores) / len(coverage_scores)
```

## Benefits of Multi-Document Architecture

### **1. Regulatory Reality Alignment**
- **Complete coverage**: All relevant regulatory sources included
- **Hierarchical respect**: Primary regulations vs. guidance properly weighted
- **Temporal tracking**: Updates and amendments properly incorporated

### **2. Conflict Resolution**
- **Systematic approach**: Automated detection and resolution of conflicts
- **Audit trail**: Complete documentation of resolution decisions
- **Expert escalation**: Complex conflicts flagged for human review

### **3. Provenance Tracking**
- **Source attribution**: Every rule traced to original documents
- **Confidence weighting**: Rules weighted by source authority and clarity
- **Update management**: Changes tracked across document versions

### **4. Quality Assurance**
- **Multi-source validation**: Cross-checking between related documents
- **Coverage testing**: Ensuring no regulatory gaps
- **Consistency verification**: Rules don't contradict across sources

This architecture ensures regulog can handle the **real-world complexity of regulatory compliance** where multiple interconnected documents must be processed together to create a coherent, complete, and accurate rule set.
