//! Python bindings for regulog core engine using PyO3

use crate::{
    vector_engine::{RegulogVectorEngine, VectorEngineConfig, VectorSearchResult, SimilarityMatch},
    srf_format::{SRFReader, SRFWriter, SRFCompiledRule, SRFStats},
    errors::{Result, RegulogError},
};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};
use std::collections::HashMap;

/// Initialize the regulog core module
#[pymodule]
fn _regulog_core(_py: Python, m: &PyModule) -> PyResult<()> {
    // Initialize logging
    crate::init();

    // Add classes
    m.add_class::<PyRegulogVectorEngine>()?;
    m.add_class::<PySRFReader>()?;
    m.add_class::<PySRFWriter>()?;
    m.add_class::<PyVectorSearchResult>()?;
    m.add_class::<PySimilarityMatch>()?;
    m.add_class::<PySRFStats>()?;

    // Add functions
    m.add_function(wrap_pyfunction!(init, m)?)?;
    m.add_function(wrap_pyfunction!(get_version, m)?)?;

    Ok(())
}

/// Initialize regulog core engine
#[pyfunction]
fn init() {
    crate::init();
}

/// Get regulog core version
#[pyfunction]
fn get_version() -> String {
    crate::VERSION.to_string()
}

/// Python wrapper for RegulogVectorEngine
#[pyclass(name = "RegulogVectorEngine")]
pub struct PyRegulogVectorEngine {
    inner: RegulogVectorEngine,
}

#[pymethods]
impl PyRegulogVectorEngine {
    #[new]
    fn new(config: Option<&PyDict>) -> PyResult<Self> {
        let config = if let Some(config_dict) = config {
            VectorEngineConfig {
                dimension: config_dict.get_item("dimension")?.unwrap_or_else(|| 384.into()).extract()?,
                connectivity: config_dict.get_item("connectivity")?.unwrap_or_else(|| 16.into()).extract()?,
                expansion_add: config_dict.get_item("expansion_add")?.unwrap_or_else(|| 128.into()).extract()?,
                expansion_search: config_dict.get_item("expansion_search")?.unwrap_or_else(|| 64.into()).extract()?,
                max_results: config_dict.get_item("max_results")?.unwrap_or_else(|| 100.into()).extract()?,
                search_timeout_ms: config_dict.get_item("search_timeout_ms")?.unwrap_or_else(|| 5.into()).extract()?,
            }
        } else {
            VectorEngineConfig::default()
        };

        let engine = RegulogVectorEngine::new(config)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to create vector engine: {}", e)))?;

        Ok(PyRegulogVectorEngine { inner: engine })
    }

    fn bulk_load_embeddings(&mut self, embeddings: &PyList, metadata: &PyList) -> PyResult<()> {
        // Convert Python embeddings to Rust format
        let rust_embeddings: Result<Vec<Vec<f32>>> = embeddings
            .iter()
            .map(|item| {
                let py_list: &PyList = item.downcast()?;
                let embedding: Result<Vec<f32>, PyErr> = py_list
                    .iter()
                    .map(|x| x.extract::<f32>())
                    .collect();
                Ok(embedding?)
            })
            .collect();

        let rust_embeddings = rust_embeddings?;

        // Convert Python metadata to Rust format
        let rust_metadata: Result<Vec<crate::vector_engine::RuleMetadata>, PyErr> = metadata
            .iter()
            .map(|item| {
                let py_dict: &PyDict = item.downcast()?;
                Ok(crate::vector_engine::RuleMetadata {
                    rule_id: py_dict.get_item("rule_id")?.unwrap().extract()?,
                    rule_type: py_dict.get_item("rule_type")?.unwrap().extract()?,
                    domain: py_dict.get_item("domain")?.unwrap().extract()?,
                    token_count: py_dict.get_item("token_count")?.unwrap().extract()?,
                    confidence: py_dict.get_item("confidence")?.unwrap().extract()?,
                    file_offset: py_dict.get_item("file_offset")?.unwrap_or_else(|| 0.into()).extract()?,
                    jurisdiction_type: py_dict.get_item("jurisdiction_type")?.unwrap_or_else(|| "rule_based".into()).extract()?,
                    confidence_threshold: py_dict.get_item("confidence_threshold")?.unwrap_or_else(|| 0.6.into()).extract()?,
                })
            })
            .collect();

        let rust_metadata = rust_metadata?;

        self.inner
            .bulk_load_embeddings(&rust_embeddings, rust_metadata)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to load embeddings: {}", e)))?;

        Ok(())
    }

    fn similarity_search(&self, query_embedding: Vec<f32>, k: usize) -> PyResult<PyVectorSearchResult> {
        let result = self.inner
            .similarity_search(&query_embedding, k)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Search failed: {}", e)))?;

        Ok(PyVectorSearchResult::from(result))
    }

    fn batch_search(&self, queries: &PyList, k: usize) -> PyResult<Vec<PyVectorSearchResult>> {
        // Convert Python queries to Rust format
        let rust_queries: Result<Vec<Vec<f32>>, PyErr> = queries
            .iter()
            .map(|item| {
                let py_list: &PyList = item.downcast()?;
                let query: Result<Vec<f32>, PyErr> = py_list
                    .iter()
                    .map(|x| x.extract::<f32>())
                    .collect();
                Ok(query?)
            })
            .collect();

        let rust_queries = rust_queries?;

        let results = self.inner
            .batch_search(&rust_queries, k)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Batch search failed: {}", e)))?;

        Ok(results.into_iter().map(PyVectorSearchResult::from).collect())
    }

    fn save_index(&self, path: String) -> PyResult<()> {
        self.inner
            .save_index(path)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to save index: {}", e)))?;

        Ok(())
    }

    fn load_index(&mut self, path: String) -> PyResult<()> {
        self.inner
            .load_index(path)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to load index: {}", e)))?;

        Ok(())
    }

    fn stats(&self) -> PyResult<PyDict> {
        let stats = self.inner.stats();

        Python::with_gil(|py| {
            let dict = PyDict::new(py);
            dict.set_item("is_built", stats.is_built)?;
            dict.set_item("num_vectors", stats.num_vectors)?;
            dict.set_item("dimension", stats.dimension)?;
            dict.set_item("connectivity", stats.connectivity)?;
            dict.set_item("memory_usage_bytes", stats.memory_usage_bytes)?;
            Ok(dict.into())
        })
    }
}

/// Python wrapper for VectorSearchResult
#[pyclass(name = "VectorSearchResult")]
#[derive(Clone)]
pub struct PyVectorSearchResult {
    #[pyo3(get)]
    pub matches: Vec<PySimilarityMatch>,
    #[pyo3(get)]
    pub total_search_time_ns: u64,
    #[pyo3(get)]
    pub index_size: usize,
    #[pyo3(get)]
    pub query_dimension: usize,
}

impl From<VectorSearchResult> for PyVectorSearchResult {
    fn from(result: VectorSearchResult) -> Self {
        PyVectorSearchResult {
            matches: result.matches.into_iter().map(PySimilarityMatch::from).collect(),
            total_search_time_ns: result.total_search_time_ns,
            index_size: result.index_size,
            query_dimension: result.query_dimension,
        }
    }
}

/// Python wrapper for SimilarityMatch
#[pyclass(name = "SimilarityMatch")]
#[derive(Clone)]
pub struct PySimilarityMatch {
    #[pyo3(get)]
    pub rule_id: String,
    #[pyo3(get)]
    pub similarity_score: f32,
    #[pyo3(get)]
    pub rule_type: String,
    #[pyo3(get)]
    pub domain: String,
    #[pyo3(get)]
    pub token_count: u32,
    #[pyo3(get)]
    pub confidence: f32,
    #[pyo3(get)]
    pub search_time_ns: u64,
}

impl From<SimilarityMatch> for PySimilarityMatch {
    fn from(match_result: SimilarityMatch) -> Self {
        PySimilarityMatch {
            rule_id: match_result.rule_id,
            similarity_score: match_result.similarity_score,
            rule_type: match_result.rule_type,
            domain: match_result.domain,
            token_count: match_result.token_count,
            confidence: match_result.confidence,
            search_time_ns: match_result.search_time_ns,
        }
    }
}

/// Python wrapper for SRFReader
#[pyclass(name = "SRFReader")]
pub struct PySRFReader {
    inner: SRFReader,
}

#[pymethods]
impl PySRFReader {
    #[new]
    fn new(file_path: String) -> PyResult<Self> {
        let reader = SRFReader::new(file_path)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to create SRF reader: {}", e)))?;

        Ok(PySRFReader { inner: reader })
    }

    fn load_vector_engine(&mut self) -> PyResult<()> {
        self.inner
            .load_vector_engine()
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to load vector engine: {}", e)))?;

        Ok(())
    }

    fn load_rule_by_id(&self, rule_id: String) -> PyResult<Option<PyDict>> {
        let rule = self.inner
            .load_rule_by_id(&rule_id)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to load rule: {}", e)))?;

        if let Some(rule) = rule {
            Python::with_gil(|py| {
                let dict = PyDict::new(py);
                dict.set_item("rule_id", rule.rule_id)?;
                dict.set_item("rule_text", rule.rule_text)?;
                dict.set_item("datalog_code", rule.datalog_code)?;
                dict.set_item("squirrel_code", rule.squirrel_code)?;
                dict.set_item("entities", rule.entities)?;
                dict.set_item("embedding", rule.embedding)?;
                Ok(Some(dict.into()))
            })
        } else {
            Ok(None)
        }
    }

    fn similarity_search(&self, query_embedding: Vec<f32>, k: usize) -> PyResult<PyVectorSearchResult> {
        let result = self.inner
            .similarity_search(&query_embedding, k)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Search failed: {}", e)))?;

        Ok(PyVectorSearchResult::from(result))
    }

    fn get_rule_provenance(&self, rule_id: String) -> PyResult<Option<PyDict>> {
        if let Some(provenance) = self.inner.get_rule_provenance(&rule_id) {
            Python::with_gil(|py| {
                let dict = PyDict::new(py);
                dict.set_item("rule_id", &provenance.rule_id)?;
                dict.set_item("primary_source", &provenance.primary_source)?;
                dict.set_item("derivation_method", format!("{:?}", provenance.derivation_method))?;
                dict.set_item("last_updated", provenance.last_updated.to_rfc3339())?;
                dict.set_item("source_document_count", provenance.source_documents.len())?;
                dict.set_item("conflict_count", provenance.conflict_resolutions.len())?;
                Ok(Some(dict.into()))
            })
        } else {
            Ok(None)
        }
    }

    fn get_source_documents(&self) -> PyResult<Option<Vec<PyDict>>> {
        if let Some(docs) = self.inner.get_source_documents() {
            Python::with_gil(|py| {
                let py_docs: Result<Vec<_>, PyErr> = docs.iter().map(|doc| {
                    let dict = PyDict::new(py);
                    dict.set_item("document_id", &doc.document_id)?;
                    dict.set_item("document_title", &doc.document_title)?;
                    dict.set_item("document_type", format!("{:?}", doc.document_type))?;
                    dict.set_item("authority", &doc.authority)?;
                    dict.set_item("jurisdiction", &doc.jurisdiction)?;
                    dict.set_item("version", &doc.version)?;
                    dict.set_item("language", &doc.language)?;
                    dict.set_item("file_path", &doc.file_path)?;
                    dict.set_item("processing_timestamp", doc.processing_timestamp.to_rfc3339())?;
                    Ok(dict.into())
                }).collect();
                Ok(Some(py_docs?))
            })
        } else {
            Ok(None)
        }
    }

    fn has_multi_document_data(&self) -> PyResult<bool> {
        Ok(self.inner.has_multi_document_data())
    }

    fn stats(&self) -> PyResult<PySRFStats> {
        let stats = self.inner.stats();
        Ok(PySRFStats::from(stats))
    }
}

/// Python wrapper for SRFWriter
#[pyclass(name = "SRFWriter")]
pub struct PySRFWriter {
    inner: Option<SRFWriter>,
}

#[pymethods]
impl PySRFWriter {
    #[new]
    fn new(file_path: String) -> PyResult<Self> {
        let writer = SRFWriter::new(file_path)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to create SRF writer: {}", e)))?;

        Ok(PySRFWriter { inner: Some(writer) })
    }

    fn write_compiled_rules(&mut self, rules: &PyList) -> PyResult<()> {
        let mut writer = self.inner.take()
            .ok_or_else(|| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>("Writer already used"))?;

        // Convert Python rules to Rust format
        let rust_rules: Result<Vec<SRFCompiledRule>, PyErr> = rules
            .iter()
            .map(|item| {
                let py_dict: &PyDict = item.downcast()?;

                // Extract embedding
                let embedding_list: &PyList = py_dict.get_item("embedding")?.unwrap().downcast()?;
                let embedding: Vec<f32> = embedding_list
                    .iter()
                    .map(|x| x.extract::<f32>())
                    .collect::<Result<Vec<_>, _>>()?;

                Ok(SRFCompiledRule {
                    rule_id: py_dict.get_item("rule_id")?.unwrap().extract()?,
                    rule_text: py_dict.get_item("rule_text")?.unwrap().extract()?,
                    datalog_code: py_dict.get_item("datalog_code")?.unwrap().extract()?,
                    squirrel_code: py_dict.get_item("squirrel_code")?.unwrap().extract()?,
                    entities: py_dict.get_item("entities")?.unwrap().extract()?,
                    relationships: py_dict.get_item("relationships")?.unwrap_or_else(|| PyList::empty(py_dict.py()).into()).extract()?,
                    thresholds: py_dict.get_item("thresholds")?.unwrap_or_else(|| PyList::empty(py_dict.py()).into()).extract()?,
                    cross_references: py_dict.get_item("cross_references")?.unwrap_or_else(|| PyList::empty(py_dict.py()).into()).extract()?,
                    embedding,
                    metadata: crate::vector_engine::RuleMetadata {
                        rule_id: py_dict.get_item("rule_id")?.unwrap().extract()?,
                        rule_type: py_dict.get_item("rule_type")?.unwrap_or_else(|| "unknown".into()).extract()?,
                        domain: py_dict.get_item("domain")?.unwrap_or_else(|| "unknown".into()).extract()?,
                        token_count: py_dict.get_item("token_count")?.unwrap_or_else(|| 0.into()).extract()?,
                        confidence: py_dict.get_item("confidence")?.unwrap_or_else(|| 1.0.into()).extract()?,
                        file_offset: 0,
                    },
                })
            })
            .collect();

        let rust_rules = rust_rules?;

        writer
            .write_compiled_rules(&rust_rules)
            .map_err(|e| PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(format!("Failed to write rules: {}", e)))?;

        Ok(())
    }
}

/// Python wrapper for SRFStats
#[pyclass(name = "SRFStats")]
#[derive(Clone)]
pub struct PySRFStats {
    #[pyo3(get)]
    pub rule_count: u64,
    #[pyo3(get)]
    pub file_size_bytes: usize,
    #[pyo3(get)]
    pub vector_engine_loaded: bool,
    #[pyo3(get)]
    pub version: u32,
    #[pyo3(get)]
    pub source_document_count: u32,
    #[pyo3(get)]
    pub has_multi_document_data: bool,
}

impl From<SRFStats> for PySRFStats {
    fn from(stats: SRFStats) -> Self {
        PySRFStats {
            rule_count: stats.rule_count,
            file_size_bytes: stats.file_size_bytes,
            vector_engine_loaded: stats.vector_engine_loaded,
            version: stats.version,
            source_document_count: stats.source_document_count,
            has_multi_document_data: stats.has_multi_document_data,
        }
    }
}

// Error conversion helpers
impl From<RegulogError> for PyErr {
    fn from(err: RegulogError) -> PyErr {
        PyErr::new::<pyo3::exceptions::PyRuntimeError, _>(err.to_string())
    }
}