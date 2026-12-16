"""
Base Squirrel Verification Object

As described in the regulog paper (Section 3.3.2):
Unlike traditional approaches where verification outputs are merely human-readable logs,
regulog agents produce Squirrel objects that provide programmatic access to verification state.

Each agent's output includes a Squirrel object S = <D, M, V_Ψ> where:
- D: Primary data payload
- M: Set of queryable methods for programmatic access
- V_Ψ: Verification context carrying Ψ-compatible state for composition
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Callable, Optional
from dataclasses import dataclass, field
import json


@dataclass
class VerificationContext:
    """
    V_Ψ: Verification context for compositional verification.
    Carries state that satisfies correctness predicates.
    """
    is_valid: bool
    confidence_score: float
    validation_checks: Dict[str, bool] = field(default_factory=dict)
    provenance_map: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'is_valid': self.is_valid,
            'confidence_score': self.confidence_score,
            'validation_checks': self.validation_checks,
            'provenance_map': self.provenance_map,
            'metadata': self.metadata
        }


class SquirrelVerificationObject(ABC):
    """
    Base class for Squirrel verification objects.

    Agents produce these objects which carry verification state
    and provide queryable methods (M) for downstream agents.

    This enables compositional verification where agent A_{i+1} can
    programmatically query the Squirrel object produced by A_i.
    """

    def __init__(self,
                 data: Dict[str, Any],
                 metadata: Dict[str, Any],
                 agent_name: str):
        """
        Initialize verification object.

        Args:
            data: Primary data payload (D component)
            metadata: Additional metadata about the data
            agent_name: Name of the agent that produced this object
        """
        self.data = data  # D: Primary data payload
        self.metadata = metadata
        self.agent_name = agent_name

        # V_Ψ: Verification context (initialized by validate())
        self.verification_context: Optional[VerificationContext] = None

        # Provenance tracking
        self._provenance_cache: Dict[str, Dict[str, Any]] = {}

    # Dict-like access for backward compatibility

    def __getitem__(self, key: str) -> Any:
        if key in self.data:
            return self.data[key]
        if key in self.metadata:
            return self.metadata[key]
        doc_meta = self.metadata.get("document_metadata", {})
        if key in doc_meta:
            return doc_meta[key]
        raise KeyError(key)

    def __contains__(self, key: str) -> bool:
        if key in self.data or key in self.metadata:
            return True
        return key in self.metadata.get("document_metadata", {})

    def get(self, key: str, default: Any = None) -> Any:
        if key in self.data:
            return self.data[key]
        if key in self.metadata:
            return self.metadata[key]
        return self.metadata.get("document_metadata", {}).get(key, default)

    # M: Set of queryable methods

    def get_provenance(self, item_id: str) -> Dict[str, Any]:
        """
        M.get_provenance: Retrieve source traceability for an item.

        Returns provenance information including:
        - Source document/regulation
        - Page/section numbers
        - Confidence scores
        - Extraction method
        """
        if item_id in self._provenance_cache:
            return self._provenance_cache[item_id]

        # Default implementation - subclasses can override
        return self.metadata.get('provenance', {}).get(item_id, {})

    def validate(self) -> bool:
        """
        M.validate: Execute self-consistency checks.

        Implements the correctness predicate Ψ for this object type.
        Updates verification_context with results.

        Returns:
            True if object passes all validation checks
        """
        validation_checks = {}

        # Basic structural validation
        validation_checks['has_data'] = bool(self.data)
        validation_checks['has_metadata'] = bool(self.metadata)

        # Subclass-specific validation
        validation_checks.update(self._perform_specific_validation())

        # Calculate confidence based on validation results
        passed_checks = sum(1 for v in validation_checks.values() if v)
        confidence = passed_checks / len(validation_checks) if validation_checks else 0.0

        is_valid = all(validation_checks.values())

        # Update verification context
        self.verification_context = VerificationContext(
            is_valid=is_valid,
            confidence_score=confidence,
            validation_checks=validation_checks,
            provenance_map=self._build_provenance_map(),
            metadata=self.metadata
        )

        return is_valid

    @abstractmethod
    def _perform_specific_validation(self) -> Dict[str, bool]:
        """
        Subclass-specific validation logic.

        Returns:
            Dictionary of validation check names to results
        """
        pass

    def _build_provenance_map(self) -> Dict[str, Dict[str, Any]]:
        """Build provenance map for all items in this object"""
        provenance_map = {}

        # Subclasses should override to build item-specific provenance
        if 'provenance' in self.metadata:
            provenance_map = self.metadata['provenance']

        return provenance_map

    def query(self, predicate: Callable[[Any], bool]) -> List[Any]:
        """
        M.query: Filter data based on predicates.

        Enables downstream agents to select subsets of data
        based on custom criteria.

        Args:
            predicate: Function that takes an item and returns bool

        Returns:
            List of items matching the predicate
        """
        # Default implementation - works for list-based data
        if isinstance(self.data, list):
            return [item for item in self.data if predicate(item)]
        elif isinstance(self.data, dict):
            return {k: v for k, v in self.data.items() if predicate(v)}
        else:
            # For single objects, return as list if predicate matches
            return [self.data] if predicate(self.data) else []

    def get_verification_state(self) -> Dict[str, Any]:
        """
        M.get_verification_state: Access V_Ψ for downstream agents.

        Returns the complete verification context, allowing downstream
        agents to:
        1. Check if upstream validation passed
        2. Access confidence scores
        3. Retrieve provenance information
        4. Make compositional verification decisions
        """
        if self.verification_context is None:
            # Auto-validate if not already done
            self.validate()

        return {
            'agent_name': self.agent_name,
            'verification_context': self.verification_context.to_dict() if self.verification_context else None,
            'data_summary': self._get_data_summary()
        }

    @abstractmethod
    def _get_data_summary(self) -> Dict[str, Any]:
        """
        Generate summary of data for verification state.
        Subclasses implement based on their data structure.
        """
        pass

    def to_squirrel_code(self) -> str:
        """
        Generate Squirrel code representation of this object.

        Produces executable Squirrel script that can be used
        for audit trail generation in the dual-engine system.
        """
        # Build class-based Squirrel object
        squirrel_class = self._generate_squirrel_class()

        # Build instantiation and methods
        squirrel_instance = self._generate_squirrel_instance()

        return f"{squirrel_class}\n\n{squirrel_instance}"

    @abstractmethod
    def _generate_squirrel_class(self) -> str:
        """Generate Squirrel class definition"""
        pass

    @abstractmethod
    def _generate_squirrel_instance(self) -> str:
        """Generate Squirrel object instantiation"""
        pass

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary"""
        return {
            'agent_name': self.agent_name,
            'data': self.data,
            'metadata': self.metadata,
            'verification_context': self.verification_context.to_dict() if self.verification_context else None
        }

    def to_json(self) -> str:
        """Serialize to JSON"""
        return json.dumps(self.to_dict(), indent=2, default=str)

    @classmethod
    @abstractmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SquirrelVerificationObject':
        """Deserialize from dictionary"""
        pass

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(agent={self.agent_name}, valid={self.verification_context.is_valid if self.verification_context else 'not validated'})"
