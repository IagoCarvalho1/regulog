//! Multi-document processing support for regulog

use crate::errors::{Result, SrfError};
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
// use uuid::Uuid; // Not used currently
use chrono::{DateTime, Utc};

/// Types of regulatory documents
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub enum DocumentType {
    PrimaryRegulation,    // Core regulatory text (e.g., GDPR, FCA COBS)
    GuidanceDocument,     // Interpretive guidance (e.g., ICO Guidance, FCA FG)
    PolicyStatement,      // Policy updates and clarifications (e.g., FCA PS)
    CaseLaw,             // Court decisions and precedents
    TechnicalStandard,   // Technical implementation standards (e.g., ISO, EN)
    Amendment,           // Amendments to existing regulations
    DelegatedAct,        // Delegated regulations (e.g., EU Commission acts)
    NationalImplementation, // National implementations of EU directives
}

/// Source document metadata
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SourceDocument {
    pub document_id: String,
    pub document_title: String,
    pub document_type: DocumentType,
    pub authority: String,                  // FCA, ICO, Commission, Court, etc.
    pub jurisdiction: String,               // UK, EU, US, etc.
    pub version: String,
    pub effective_date: Option<DateTime<Utc>>,
    pub file_path: String,
    pub document_hash: String,              // SHA-256 of document content
    pub processing_timestamp: DateTime<Utc>,
    pub language: String,                   // en, de, fr, etc.
    pub document_hierarchy: Option<DocumentHierarchy>,
}

/// Document hierarchy information for complex regulatory frameworks
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DocumentHierarchy {
    pub parent_document_id: Option<String>,  // Parent regulation if this is subsidiary
    pub hierarchy_level: u8,                 // 0 = primary, 1 = subsidiary, etc.
    pub supersedes: Vec<String>,             // Document IDs this document supersedes
    pub amended_by: Vec<String>,             // Document IDs that amend this document
}

/// How a document contributes to a specific rule
#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum ContributionType {
    PrimaryDefinition,     // Main rule definition
    Clarification,         // Clarifies ambiguous terms
    Exception,             // Adds exceptions or conditions
    Amendment,             // Modifies existing rule
    Example,               // Provides examples or illustrations
    CrossReference,        // References related requirements
    Interpretation,        // Official interpretation of rule
    EnforcementGuidance,   // How rule should be enforced
    TechnicalSpecification, // Technical implementation details
}

/// Contribution from a source document to a rule
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DocumentContribution {
    pub document_id: String,
    pub contribution_type: ContributionType,
    pub source_section: String,             // Section/article/paragraph reference
    pub rule_fragment: String,              // Specific text contributing to rule
    pub contribution_weight: f32,           // How much this source contributes (0.0-1.0)
    pub context: String,                    // Additional context about contribution
    pub line_numbers: Option<(u32, u32)>,   // Start and end line numbers in source
}

/// Provenance tracking for multi-document rules
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RuleProvenance {
    pub rule_id: String,
    pub source_documents: Vec<DocumentContribution>,
    pub primary_source: String,             // Main document ID
    pub derivation_method: DerivationMethod,
    pub confidence_sources: HashMap<String, f32>, // Confidence per source document
    pub conflict_resolutions: Vec<ConflictResolution>,
    pub last_updated: DateTime<Utc>,
    pub update_reason: Option<String>,
}

/// How a rule was derived from source documents
#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum DerivationMethod {
    DirectExtraction,      // Rule extracted directly from single source
    MultiSourceAggregation, // Rule aggregated from multiple sources
    ConflictResolution,    // Rule created by resolving conflicts
    ExpertInterpretation,  // Rule created through expert analysis
    CrossReferenceInference, // Rule inferred from cross-references
}

/// Conflict between multiple source documents
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ConflictResolution {
    pub conflict_id: String,
    pub conflicting_sources: Vec<String>,   // Document IDs with conflicts
    pub conflict_type: ConflictType,
    pub conflict_description: String,
    pub resolution_method: ResolutionMethod,
    pub resolution_rationale: String,
    pub final_interpretation: String,
    pub resolved_by: String,                // System or expert identifier
    pub resolution_timestamp: DateTime<Utc>,
    pub confidence_score: f32,              // Confidence in resolution
}

/// Types of conflicts that can occur between documents
#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum ConflictType {
    DirectContradiction,   // Documents directly contradict each other
    ThresholdMismatch,     // Different numerical thresholds
    ScopeDisagreement,     // Different scope of application
    ProcedureDifference,   // Different required procedures
    TerminologyDifference, // Same concept, different terminology
    TemporalConflict,      // Different effective dates or timelines
    JurisdictionalConflict, // Different requirements across jurisdictions
}

/// Methods for resolving conflicts between documents
#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum ResolutionMethod {
    HierarchicalPriority,  // Primary regulation overrides guidance
    TemporalPriority,      // Later documents override earlier ones
    SpecificityPriority,   // More specific rules override general ones
    JurisdictionalPriority, // Local rules override international ones
    ExpertInterpretation,  // Manual resolution by domain expert
    ConservativeApproach,  // Choose most restrictive interpretation
    StakeholderConsensus,  // Resolution based on stakeholder input
    RegulatoryGuidance,    // Follow specific regulatory guidance on conflicts
}

/// Enhanced compiled rule with multi-document support
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MultiDocumentCompiledRule {
    // Original rule fields
    pub rule_id: String,
    pub rule_text: String,
    pub datalog_code: String,
    pub squirrel_code: String,
    pub entities: Vec<String>,
    pub relationships: Vec<String>,
    pub thresholds: Vec<String>,
    pub cross_references: Vec<String>,
    pub embedding: Vec<f32>,
    pub metadata: crate::vector_engine::RuleMetadata,

    // Multi-document fields
    pub provenance: RuleProvenance,
    pub document_fragments: Vec<DocumentFragment>, // Original text fragments from sources
    pub confidence_by_source: HashMap<String, f32>,
    pub aggregation_metadata: AggregationMetadata,
}

/// Fragment of text from a source document
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DocumentFragment {
    pub document_id: String,
    pub fragment_text: String,
    pub section_reference: String,
    pub line_numbers: Option<(u32, u32)>,
    pub fragment_type: FragmentType,
    pub language: String,
}

/// Type of document fragment
#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum FragmentType {
    RuleDefinition,        // Core rule definition
    Example,               // Illustrative example
    Exception,             // Exception or condition
    CrossReference,        // Reference to other rules
    Explanation,           // Explanatory text
    Amendment,             // Amendment or modification
}

/// Metadata about how rules were aggregated
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AggregationMetadata {
    pub aggregation_method: String,         // Algorithm or process used
    pub source_count: u32,                  // Number of contributing sources
    pub conflict_count: u32,                // Number of conflicts resolved
    pub confidence_score: f32,              // Overall confidence in aggregation
    pub processing_time_ms: u64,            // Time taken to aggregate
    pub quality_metrics: QualityMetrics,
}

/// Quality metrics for aggregated rules
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct QualityMetrics {
    pub source_consistency: f32,           // How consistent sources are (0.0-1.0)
    pub coverage_completeness: f32,        // How complete coverage is (0.0-1.0)
    pub conflict_resolution_quality: f32,  // Quality of conflict resolution (0.0-1.0)
    pub cross_reference_validity: f32,     // Validity of cross-references (0.0-1.0)
    pub expert_review_required: bool,      // Whether expert review is needed
}

/// Document set processing result
#[derive(Debug, Serialize, Deserialize)]
pub struct DocumentSetProcessingResult {
    pub document_set_id: String,
    pub source_documents: Vec<SourceDocument>,
    pub total_rules_generated: u32,
    pub conflicts_detected: u32,
    pub conflicts_resolved: u32,
    pub processing_time_ms: u64,
    pub quality_score: f32,
    pub srf_file_path: String,
    pub processing_metadata: DocumentSetMetadata,
}

/// Metadata about document set processing
#[derive(Debug, Serialize, Deserialize)]
pub struct DocumentSetMetadata {
    pub processing_timestamp: DateTime<Utc>,
    pub regulog_version: String,
    pub processing_parameters: HashMap<String, String>,
    pub vertical: String,
    pub jurisdiction: String,
    pub effective_date_range: Option<(DateTime<Utc>, DateTime<Utc>)>,
    pub update_frequency: Option<String>,    // How often this rule set should be updated
}

/// Builder for multi-document rule compilation
pub struct MultiDocumentRuleBuilder {
    base_rule: Option<crate::srf_format::SRFCompiledRule>,
    contributions: Vec<DocumentContribution>,
    conflicts: Vec<ConflictResolution>,
    fragments: Vec<DocumentFragment>,
}

impl MultiDocumentRuleBuilder {
    pub fn new() -> Self {
        Self {
            base_rule: None,
            contributions: Vec::new(),
            conflicts: Vec::new(),
            fragments: Vec::new(),
        }
    }

    pub fn with_base_rule(mut self, rule: crate::srf_format::SRFCompiledRule) -> Self {
        self.base_rule = Some(rule);
        self
    }

    pub fn add_contribution(mut self, contribution: DocumentContribution) -> Self {
        self.contributions.push(contribution);
        self
    }

    pub fn add_conflict_resolution(mut self, resolution: ConflictResolution) -> Self {
        self.conflicts.push(resolution);
        self
    }

    pub fn add_document_fragment(mut self, fragment: DocumentFragment) -> Self {
        self.fragments.push(fragment);
        self
    }

    pub fn build(mut self) -> Result<MultiDocumentCompiledRule> {
        let base_rule = self.base_rule.take().ok_or({
            SrfError::InvalidRuleData { offset: 0 }
        })?;

        // Calculate confidence by source
        let mut confidence_by_source = HashMap::new();
        for contribution in &self.contributions {
            confidence_by_source.insert(
                contribution.document_id.clone(),
                contribution.contribution_weight,
            );
        }

        // Determine primary source (highest contribution weight)
        let primary_source = self.contributions
            .iter()
            .max_by(|a, b| a.contribution_weight.partial_cmp(&b.contribution_weight).unwrap())
            .map(|c| c.document_id.clone())
            .unwrap_or_else(|| "unknown".to_string());

        // Create provenance
        let provenance = RuleProvenance {
            rule_id: base_rule.rule_id.clone(),
            source_documents: self.contributions.clone(),
            primary_source,
            derivation_method: if self.contributions.len() > 1 {
                DerivationMethod::MultiSourceAggregation
            } else {
                DerivationMethod::DirectExtraction
            },
            confidence_sources: confidence_by_source.clone(),
            conflict_resolutions: self.conflicts.clone(),
            last_updated: Utc::now(),
            update_reason: None,
        };

        // Calculate quality metrics
        let quality_metrics = QualityMetrics {
            source_consistency: self.calculate_source_consistency(),
            coverage_completeness: self.calculate_coverage_completeness(),
            conflict_resolution_quality: self.calculate_conflict_resolution_quality(),
            cross_reference_validity: 1.0, // TODO: Implement proper calculation
            expert_review_required: !self.conflicts.is_empty(),
        };

        // Create aggregation metadata
        let aggregation_metadata = AggregationMetadata {
            aggregation_method: "multi_document_builder".to_string(),
            source_count: self.contributions.len() as u32,
            conflict_count: self.conflicts.len() as u32,
            confidence_score: confidence_by_source.values().sum::<f32>() / confidence_by_source.len() as f32,
            processing_time_ms: 0, // Will be set by calling code
            quality_metrics,
        };

        Ok(MultiDocumentCompiledRule {
            rule_id: base_rule.rule_id,
            rule_text: base_rule.rule_text,
            datalog_code: base_rule.datalog_code,
            squirrel_code: base_rule.squirrel_code,
            entities: base_rule.entities,
            relationships: base_rule.relationships,
            thresholds: base_rule.thresholds,
            cross_references: base_rule.cross_references,
            embedding: base_rule.embedding,
            metadata: base_rule.metadata,
            provenance,
            document_fragments: self.fragments,
            confidence_by_source,
            aggregation_metadata,
        })
    }

    fn calculate_source_consistency(&self) -> f32 {
        // TODO: Implement proper consistency calculation
        if self.conflicts.is_empty() {
            1.0
        } else {
            1.0 - (self.conflicts.len() as f32 / (self.contributions.len() as f32 + 1.0))
        }
    }

    fn calculate_coverage_completeness(&self) -> f32 {
        // TODO: Implement proper coverage calculation
        if self.contributions.is_empty() {
            0.0
        } else {
            0.8 // Placeholder
        }
    }

    fn calculate_conflict_resolution_quality(&self) -> f32 {
        if self.conflicts.is_empty() {
            1.0 // No conflicts = perfect resolution
        } else {
            // Average confidence of conflict resolutions
            let total_confidence: f32 = self.conflicts.iter()
                .map(|c| c.confidence_score)
                .sum();
            total_confidence / self.conflicts.len() as f32
        }
    }
}

impl Default for MultiDocumentRuleBuilder {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_document_type_serialization() {
        let doc_type = DocumentType::PrimaryRegulation;
        let serialized = serde_json::to_string(&doc_type).unwrap();
        let deserialized: DocumentType = serde_json::from_str(&serialized).unwrap();
        assert_eq!(doc_type, deserialized);
    }

    #[test]
    fn test_source_document_creation() {
        let source_doc = SourceDocument {
            document_id: "fca_cobs_9".to_string(),
            document_title: "FCA COBS 9 - Suitability".to_string(),
            document_type: DocumentType::PrimaryRegulation,
            authority: "FCA".to_string(),
            jurisdiction: "UK".to_string(),
            version: "2024.1".to_string(),
            effective_date: Some(Utc::now()),
            file_path: "/docs/fca_cobs_9.pdf".to_string(),
            document_hash: "abc123".to_string(),
            processing_timestamp: Utc::now(),
            language: "en".to_string(),
            document_hierarchy: None,
        };

        assert_eq!(source_doc.document_type, DocumentType::PrimaryRegulation);
        assert_eq!(source_doc.authority, "FCA");
    }

    #[test]
    fn test_multi_document_rule_builder() {
        let base_rule = crate::srf_format::SRFCompiledRule {
            rule_id: "test_rule".to_string(),
            rule_text: "Test rule text".to_string(),
            datalog_code: "test_rule(X).".to_string(),
            squirrel_code: "function test() {}".to_string(),
            entities: vec!["entity1".to_string()],
            relationships: vec!["relationship1".to_string()],
            thresholds: vec!["threshold1".to_string()],
            cross_references: vec!["ref1".to_string()],
            embedding: vec![0.1, 0.2, 0.3],
            metadata: crate::vector_engine::RuleMetadata {
                rule_id: "test_rule".to_string(),
                rule_type: "obligation".to_string(),
                domain: "financial_services".to_string(),
                token_count: 100,
                confidence: 0.9,
                file_offset: 0,
                jurisdiction_type: "rule_based".to_string(),
                confidence_threshold: 0.0,
            },
            exemplar_clusters: vec![],
            confidence_threshold: 0.0,
        };

        let contribution = DocumentContribution {
            document_id: "doc1".to_string(),
            contribution_type: ContributionType::PrimaryDefinition,
            source_section: "Section 1".to_string(),
            rule_fragment: "Fragment text".to_string(),
            contribution_weight: 0.8,
            context: "Test context".to_string(),
            line_numbers: Some((10, 15)),
        };

        let multi_doc_rule = MultiDocumentRuleBuilder::new()
            .with_base_rule(base_rule)
            .add_contribution(contribution)
            .build()
            .unwrap();

        assert_eq!(multi_doc_rule.rule_id, "test_rule");
        assert_eq!(multi_doc_rule.provenance.source_documents.len(), 1);
        assert_eq!(multi_doc_rule.aggregation_metadata.source_count, 1);
    }
}