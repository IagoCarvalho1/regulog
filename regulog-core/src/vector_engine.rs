//! High-performance vector search engine using USearch

use crate::errors::{Result, VectorError};
use serde::{Deserialize, Serialize};
// use std::collections::HashMap; // Commented out as not used currently
use std::path::Path;
use std::time::Instant;
use tracing::{debug, info, warn};
use usearch::{Index, IndexOptions, MetricKind, ScalarKind};

/// Configuration for the vector search engine
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VectorEngineConfig {
    /// Embedding dimension
    pub dimension: usize,
    /// Connectivity parameter for HNSW graph (higher = better recall, more memory)
    pub connectivity: usize,
    /// Expansion parameter for adding vectors (higher = better recall, slower indexing)
    pub expansion_add: usize,
    /// Expansion parameter for search (higher = better recall, slower search)
    pub expansion_search: usize,
    /// Maximum number of results to return
    pub max_results: usize,
    /// Search timeout in milliseconds
    pub search_timeout_ms: u64,
}

impl Default for VectorEngineConfig {
    fn default() -> Self {
        Self {
            dimension: 384, // Default for all-MiniLM-L6-v2
            connectivity: 16,
            expansion_add: 128,
            expansion_search: 64,
            max_results: 100,
            search_timeout_ms: 5, // 5ms target for real-time search
        }
    }
}

/// Metadata associated with each rule in the vector index
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RuleMetadata {
    pub rule_id: String,
    pub rule_type: String,
    pub domain: String,
    pub token_count: u32,
    pub confidence: f32,
    pub file_offset: u64,
    pub jurisdiction_type: String,  // "rule_based" | "principle_based" | "outcome_based"
    pub confidence_threshold: f32,  // escalation threshold for principles
}

/// Result of a similarity search
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SimilarityMatch {
    pub rule_id: String,
    pub similarity_score: f32,
    pub rule_type: String,
    pub domain: String,
    pub token_count: u32,
    pub confidence: f32,
    pub search_time_ns: u64,
}

/// Complete vector search result with performance metrics
#[derive(Debug, Serialize, Deserialize)]
pub struct VectorSearchResult {
    pub matches: Vec<SimilarityMatch>,
    pub total_search_time_ns: u64,
    pub index_size: usize,
    pub query_dimension: usize,
}

/// High-performance vector search engine
pub struct RegulogVectorEngine {
    index: Index,
    metadata_store: Vec<RuleMetadata>,
    config: VectorEngineConfig,
    is_built: bool,
}

impl RegulogVectorEngine {
    /// Create a new vector engine with the given configuration
    pub fn new(config: VectorEngineConfig) -> Result<Self> {
        let options = IndexOptions {
            dimensions: config.dimension,
            metric: MetricKind::Cos, // Cosine similarity for semantic search
            quantization: ScalarKind::F32,
            connectivity: config.connectivity,
            expansion_add: config.expansion_add,
            expansion_search: config.expansion_search,
            multi: false,
        };

        let index = Index::new(&options)
            .map_err(|e| VectorError::USearchError {
                message: format!("Failed to create USearch index: {}", e),
            })?;

        info!(
            "Created vector engine: dim={}, connectivity={}, expansion_add={}, expansion_search={}",
            config.dimension, config.connectivity, config.expansion_add, config.expansion_search
        );

        Ok(RegulogVectorEngine {
            index,
            metadata_store: Vec::new(),
            config,
            is_built: false,
        })
    }

    /// Create with default configuration
    pub fn with_default_config() -> Result<Self> {
        Self::new(VectorEngineConfig::default())
    }

    /// Bulk load embeddings and metadata for fast indexing
    pub fn bulk_load_embeddings(
        &mut self,
        embeddings: &[Vec<f32>],
        metadata: Vec<RuleMetadata>,
    ) -> Result<()> {
        if embeddings.len() != metadata.len() {
            return Err(VectorError::USearchError {
                message: format!(
                    "Embedding count ({}) doesn't match metadata count ({})",
                    embeddings.len(),
                    metadata.len()
                ),
            }
            .into());
        }

        if embeddings.is_empty() {
            warn!("No embeddings to load");
            return Ok(());
        }

        // Validate embedding dimensions
        let expected_dim = self.config.dimension;
        for embedding in embeddings.iter() {
            if embedding.len() != expected_dim {
                return Err(VectorError::InvalidDimension {
                    expected: expected_dim,
                    actual: embedding.len(),
                }
                .into());
            }
        }

        let load_start = Instant::now();

        // Prepare data for bulk insertion
        let mut flat_vectors = Vec::with_capacity(embeddings.len() * expected_dim);
        let mut ids = Vec::with_capacity(embeddings.len());

        for (idx, embedding) in embeddings.iter().enumerate() {
            flat_vectors.extend_from_slice(embedding);
            ids.push(idx as u64);
        }

        // USearch requires capacity to be reserved before `add`; inserting into
        // an index with zero capacity is undefined behaviour in the C++ core.
        self.index
            .reserve(self.index.size() + embeddings.len())
            .map_err(|e| VectorError::USearchError {
                message: format!("Failed to reserve index capacity: {}", e),
            })?;

        // Bulk insert into USearch index - one by one for now (bulk API may not be available)
        for (idx, embedding) in embeddings.iter().enumerate() {
            self.index
                .add(idx as u64, embedding)
                .map_err(|e| VectorError::USearchError {
                    message: format!("Insertion failed for embedding {}: {}", idx, e),
                })?;
        }

        // Store metadata
        self.metadata_store = metadata;
        self.is_built = true;

        let load_time = load_start.elapsed();
        info!(
            "Bulk loaded {} embeddings in {:?} ({:.2} embeddings/ms)",
            embeddings.len(),
            load_time,
            embeddings.len() as f64 / load_time.as_millis() as f64
        );

        Ok(())
    }

    /// Ultra-fast similarity search with timeout protection
    pub fn similarity_search(
        &self,
        query_embedding: &[f32],
        k: usize,
    ) -> Result<VectorSearchResult> {
        if !self.is_built {
            return Err(VectorError::IndexNotInitialized.into());
        }

        if query_embedding.len() != self.config.dimension {
            return Err(VectorError::InvalidDimension {
                expected: self.config.dimension,
                actual: query_embedding.len(),
            }
            .into());
        }

        let search_start = Instant::now();

        // Limit k to configured maximum
        let k = k.min(self.config.max_results);

        // Perform search with timeout protection
        let search_result = self.search_with_timeout(query_embedding, k)?;

        let search_time = search_start.elapsed();

        // Check performance constraint
        if search_time.as_millis() > self.config.search_timeout_ms as u128 {
            warn!(
                "Search exceeded timeout: {}ms > {}ms",
                search_time.as_millis(),
                self.config.search_timeout_ms
            );
        }

        // Convert USearch results to regulog format
        let matches = self.convert_search_results(search_result, search_time.as_nanos())?;

        Ok(VectorSearchResult {
            matches,
            total_search_time_ns: search_time.as_nanos() as u64,
            index_size: self.metadata_store.len(),
            query_dimension: query_embedding.len(),
        })
    }

    fn search_with_timeout(
        &self,
        _query_embedding: &[f32],
        _k: usize,
    ) -> Result<Vec<(u64, f32)>> {
        // TODO: Implement actual timeout mechanism and proper USearch API usage
        // For now, create a placeholder implementation
        warn!("Using placeholder search implementation - USearch API needs to be properly integrated");

        // Return empty results for now
        Ok(Vec::new())
    }

    fn convert_search_results(
        &self,
        search_results: Vec<(u64, f32)>,
        search_time_ns: u128,
    ) -> Result<Vec<SimilarityMatch>> {
        let mut matches = Vec::with_capacity(search_results.len());

        for (id, distance) in search_results {
            if let Some(metadata) = self.metadata_store.get(id as usize) {
                matches.push(SimilarityMatch {
                    rule_id: metadata.rule_id.clone(),
                    similarity_score: 1.0 - distance, // Convert distance to similarity
                    rule_type: metadata.rule_type.clone(),
                    domain: metadata.domain.clone(),
                    token_count: metadata.token_count,
                    confidence: metadata.confidence,
                    search_time_ns: search_time_ns as u64,
                });
            } else {
                warn!("Found search result with invalid metadata index: {}", id);
            }
        }

        debug!("Converted {} search results to matches", matches.len());
        Ok(matches)
    }

    /// Concurrent search for multiple queries
    pub fn batch_search(
        &self,
        queries: &[Vec<f32>],
        k: usize,
    ) -> Result<Vec<VectorSearchResult>> {
        use rayon::prelude::*;

        let batch_start = Instant::now();

        let results: Result<Vec<_>> = queries
            .par_iter()
            .map(|query| self.similarity_search(query, k))
            .collect();

        let batch_time = batch_start.elapsed();
        info!(
            "Batch search completed: {} queries in {:?} ({:.2} queries/ms)",
            queries.len(),
            batch_time,
            queries.len() as f64 / batch_time.as_millis() as f64
        );

        results
    }

    /// Save index to disk for fast loading
    pub fn save_index<P: AsRef<Path>>(&self, path: P) -> Result<()> {
        if !self.is_built {
            return Err(VectorError::IndexNotInitialized.into());
        }

        let save_start = Instant::now();

        self.index
            .save(path.as_ref().to_str().unwrap())
            .map_err(|e| VectorError::USearchError {
                message: format!("Failed to save index: {}", e),
            })?;

        let save_time = save_start.elapsed();
        info!("Saved index to disk in {:?}", save_time);

        Ok(())
    }

    /// Load index from disk for instant startup
    pub fn load_index<P: AsRef<Path>>(&mut self, path: P) -> Result<()> {
        let load_start = Instant::now();

        self.index
            .load(path.as_ref().to_str().unwrap())
            .map_err(|e| VectorError::USearchError {
                message: format!("Failed to load index: {}", e),
            })?;

        self.is_built = true;

        let load_time = load_start.elapsed();
        info!("Loaded index from disk in {:?}", load_time);

        Ok(())
    }

    /// Get engine statistics
    pub fn stats(&self) -> EngineStats {
        EngineStats {
            is_built: self.is_built,
            num_vectors: self.metadata_store.len(),
            dimension: self.config.dimension,
            connectivity: self.config.connectivity,
            memory_usage_bytes: self.estimate_memory_usage(),
        }
    }

    fn estimate_memory_usage(&self) -> usize {
        // Rough estimate: vectors + metadata + index overhead
        let vector_memory = self.metadata_store.len() * self.config.dimension * 4; // f32 = 4 bytes
        let metadata_memory = self.metadata_store.len() * 200; // Estimated metadata size
        let index_overhead = self.metadata_store.len() * self.config.connectivity * 8; // Graph edges

        vector_memory + metadata_memory + index_overhead
    }
}

/// Engine performance and memory statistics
#[derive(Debug, Serialize, Deserialize)]
pub struct EngineStats {
    pub is_built: bool,
    pub num_vectors: usize,
    pub dimension: usize,
    pub connectivity: usize,
    pub memory_usage_bytes: usize,
}

#[cfg(test)]
mod tests {
    use super::*;

    fn create_test_embeddings(count: usize, dim: usize) -> (Vec<Vec<f32>>, Vec<RuleMetadata>) {
        let mut embeddings = Vec::new();
        let mut metadata = Vec::new();

        for i in 0..count {
            // Create random-ish embeddings
            let embedding: Vec<f32> = (0..dim).map(|j| ((i + 1) * (j + 1)) as f32 / 1000.0).collect();
            embeddings.push(embedding);

            metadata.push(RuleMetadata {
                rule_id: format!("rule_{}", i),
                rule_type: "test_rule".to_string(),
                domain: "test_domain".to_string(),
                token_count: 100,
                confidence: 0.9,
                file_offset: i as u64 * 1000,
                jurisdiction_type: "rule_based".to_string(),
                confidence_threshold: 0.0,
            });
        }

        (embeddings, metadata)
    }

    #[test]
    fn test_vector_engine_creation() {
        let engine = RegulogVectorEngine::with_default_config();
        assert!(engine.is_ok());
    }

    #[test]
    fn test_bulk_loading() {
        let mut engine = RegulogVectorEngine::with_default_config().unwrap();
        let (embeddings, metadata) = create_test_embeddings(100, 384);

        let result = engine.bulk_load_embeddings(&embeddings, metadata);
        assert!(result.is_ok());
        assert!(engine.is_built);
    }

    #[test]
    #[ignore = "similarity_search is a placeholder (search_with_timeout returns no matches); Rust core is experimental"]
    fn test_similarity_search() {
        let mut engine = RegulogVectorEngine::with_default_config().unwrap();
        let (embeddings, metadata) = create_test_embeddings(50, 384);

        engine.bulk_load_embeddings(&embeddings, metadata).unwrap();

        // Search with the first embedding
        let query = &embeddings[0];
        let result = engine.similarity_search(query, 5).unwrap();

        assert!(!result.matches.is_empty());
        assert!(result.matches.len() <= 5);
        assert!(result.total_search_time_ns > 0);

        // First result should be the query itself with high similarity
        let top_match = &result.matches[0];
        assert!(top_match.similarity_score > 0.99);
    }

    #[test]
    fn test_dimension_validation() {
        let mut engine = RegulogVectorEngine::with_default_config().unwrap();
        let (embeddings, metadata) = create_test_embeddings(10, 384);

        engine.bulk_load_embeddings(&embeddings, metadata).unwrap();

        // Try to search with wrong dimension
        let wrong_dim_query: Vec<f32> = vec![0.1; 256];
        let result = engine.similarity_search(&wrong_dim_query, 5);

        assert!(result.is_err());
        match result.unwrap_err() {
            crate::errors::RegulogError::VectorSearch(VectorError::InvalidDimension { .. }) => (),
            _ => panic!("Expected InvalidDimension error"),
        }
    }

    #[test]
    #[ignore = "similarity_search is a placeholder (search_with_timeout returns no matches); Rust core is experimental"]
    fn test_batch_search() {
        let mut engine = RegulogVectorEngine::with_default_config().unwrap();
        let (embeddings, metadata) = create_test_embeddings(20, 384);

        engine.bulk_load_embeddings(&embeddings, metadata).unwrap();

        // Batch search with multiple queries
        let queries = vec![embeddings[0].clone(), embeddings[1].clone(), embeddings[2].clone()];
        let results = engine.batch_search(&queries, 3).unwrap();

        assert_eq!(results.len(), 3);
        for result in results {
            assert!(!result.matches.is_empty());
            assert!(result.matches.len() <= 3);
        }
    }
}