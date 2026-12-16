//! regulog Core Engine
//!
//! High-performance regulatory compliance verification engine with dual-engine architecture.
//! Provides fast vector similarity search, SRF format processing, and Soufflé/Squirrel integration.

pub mod vector_engine;
pub mod srf_format;
pub mod multi_document;
pub mod rule_processing;
pub mod compliance_engine;
pub mod errors;

#[cfg(feature = "python-bindings")]
pub mod python_bindings;

// Re-exports
pub use vector_engine::{RegulogVectorEngine, SimilarityMatch, VectorSearchResult};
pub use srf_format::{SRFReader, SRFWriter, SRFCompiledRule, SRFHeader};
pub use multi_document::{
    MultiDocumentCompiledRule,
    SourceDocument,
    DocumentType,
    RuleProvenance,
    ConflictResolution,
    MultiDocumentRuleBuilder
};
pub use rule_processing::{RuleProcessor, ExtractedRule, ProcessingResult};
pub use compliance_engine::{ComplianceEngine, ComplianceResult, VerificationRequest};
pub use errors::{RegulogError, Result};

use once_cell::sync::Lazy;

/// Initialize logging for the regulog core engine
pub static LOGGER: Lazy<()> = Lazy::new(|| {
    tracing_subscriber::fmt()
        .with_env_filter(
            tracing_subscriber::EnvFilter::from_default_env()
                .add_directive("regulog_core=info".parse().unwrap())
        )
        .init();
});

/// regulog Core Engine version
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

/// Initialize the regulog core engine
pub fn init() {
    Lazy::force(&LOGGER);
    tracing::info!("regulog Core Engine v{} initialized", VERSION);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_initialization() {
        init();
        // Should not panic
    }

    #[test]
    fn test_version() {
        assert!(!VERSION.is_empty());
    }
}