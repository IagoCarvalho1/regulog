"""
Predicate Signature Data Structures

From paper Section 3.5:
Sig(R_i) = {(p_j, a_j, τ_j)} where:
- p_j is predicate name
- a_j is arity
- τ_j is type signature

These signatures serve as a synthetic intermediate representation for
query-to-regulation matching.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Set


@dataclass
class PredicateSignature:
    """
    Represents a Datalog predicate signature.
    Used for semantic matching of queries to regulations.
    """
    predicate_name: str
    arity: int
    type_signature: List[str]
    source_regulation: str
    confidence: float
    example_usage: str = ""
    semantic_tags: List[str] = field(default_factory=list)  # For matching

    def to_dict(self) -> Dict[str, Any]:
        return {
            'predicate_name': self.predicate_name,
            'arity': self.arity,
            'type_signature': self.type_signature,
            'source_regulation': self.source_regulation,
            'confidence': self.confidence,
            'example_usage': self.example_usage,
            'semantic_tags': self.semantic_tags
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PredicateSignature':
        return cls(
            predicate_name=data['predicate_name'],
            arity=data['arity'],
            type_signature=data['type_signature'],
            source_regulation=data['source_regulation'],
            confidence=data['confidence'],
            example_usage=data.get('example_usage', ''),
            semantic_tags=data.get('semantic_tags', [])
        )

    def matches_concept(self, concept: str, concept_weight: float = 1.0) -> float:
        """
        Calculate similarity between this predicate and a query concept.

        Args:
            concept: Query concept (e.g., "client_knowledge", "risk_assessment")
            concept_weight: Weight for this concept

        Returns:
            Similarity score [0.0, 1.0]
        """
        concept_lower = concept.lower().replace('_', ' ').replace('-', ' ')
        pred_lower = self.predicate_name.lower().replace('_', ' ').replace('-', ' ')

        # Exact match
        if concept_lower == pred_lower:
            return 1.0 * concept_weight

        # Predicate name contains concept or vice versa
        if concept_lower in pred_lower:
            return 0.9 * concept_weight
        if pred_lower in concept_lower:
            return 0.85 * concept_weight

        # Check type signature
        for type_name in self.type_signature:
            type_lower = type_name.lower().replace('_', ' ')
            if concept_lower in type_lower or type_lower in concept_lower:
                return 0.7 * concept_weight

        # Check semantic tags
        for tag in self.semantic_tags:
            tag_lower = tag.lower().replace('_', ' ')
            if concept_lower in tag_lower or tag_lower in concept_lower:
                return 0.6 * concept_weight

        # Word overlap
        concept_words = set(concept_lower.split())
        pred_words = set(pred_lower.split())
        overlap = len(concept_words & pred_words)
        if overlap > 0:
            jaccard = overlap / len(concept_words | pred_words)
            return jaccard * 0.5 * concept_weight

        return 0.0

    def __hash__(self):
        return hash((self.predicate_name, self.arity, self.source_regulation))

    def __eq__(self, other):
        if not isinstance(other, PredicateSignature):
            return False
        return (
            self.predicate_name == other.predicate_name and
            self.arity == other.arity and
            self.source_regulation == other.source_regulation
        )

    def __repr__(self):
        return f"PredicateSignature({self.predicate_name}/{self.arity} from {self.source_regulation})"


@dataclass
class RegulationSignature:
    """
    Complete signature for a regulation including all its predicates.

    Example from paper:
    Sig(COBS_9.2.1R) = {
        (client_knowledge, 3, [ClientId, Asset, Level]),
        (product_risk, 2, [Asset, Risk]),
        (unsuitable, 2, [ClientId, Reason])
    }
    """
    regulation_id: str
    predicates: List[PredicateSignature]
    document_source: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'regulation_id': self.regulation_id,
            'predicates': [p.to_dict() for p in self.predicates],
            'document_source': self.document_source,
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RegulationSignature':
        return cls(
            regulation_id=data['regulation_id'],
            predicates=[PredicateSignature.from_dict(p) for p in data['predicates']],
            document_source=data['document_source'],
            metadata=data.get('metadata', {})
        )

    def get_predicate_names(self) -> Set[str]:
        """Get set of all predicate names in this regulation"""
        return {p.predicate_name for p in self.predicates}

    def get_predicate(self, predicate_name: str) -> PredicateSignature:
        """Get specific predicate by name"""
        return next((p for p in self.predicates if p.predicate_name == predicate_name), None)

    def match_concepts(self, concepts: Dict[str, float], threshold: float = 0.5) -> float:
        """
        Match a set of weighted concepts to this regulation's predicates.

        From paper Section 3.5:
        Match(Q, K) = {R_i | Overlap(Concepts(Q), Sig(R_i)) > θ}

        Args:
            concepts: Dict mapping concept names to weights
            threshold: Minimum overlap threshold

        Returns:
            Overall match score for this regulation
        """
        if not concepts or not self.predicates:
            return 0.0

        # Calculate max similarity for each concept across all predicates
        total_score = 0.0
        matched_concepts = 0

        for concept, weight in concepts.items():
            max_similarity = 0.0
            for predicate in self.predicates:
                similarity = predicate.matches_concept(concept, weight)
                max_similarity = max(max_similarity, similarity)

            if max_similarity >= threshold:
                total_score += max_similarity
                matched_concepts += 1

        # Normalize by number of matched concepts
        if matched_concepts > 0:
            return total_score / matched_concepts
        return 0.0

    def __repr__(self):
        return f"RegulationSignature({self.regulation_id}, {len(self.predicates)} predicates)"


def extract_predicate_signature_from_datalog(datalog_text: str,
                                             regulation_id: str) -> List[PredicateSignature]:
    """
    Extract predicate signatures from Datalog text.

    Parses Datalog rules to identify predicates and their arities.
    This is a simplified version - production would use proper Datalog parsing.

    Args:
        datalog_text: Datalog program text
        regulation_id: ID of the regulation

    Returns:
        List of extracted predicate signatures
    """
    import re

    signatures = []
    seen_predicates = set()

    # Remove comment lines before parsing
    cleaned_text = '\n'.join(
        line for line in datalog_text.splitlines()
        if not line.strip().startswith('%')
    )

    # Match predicates like: predicate_name(arg1, arg2, arg3)
    pattern = r'(\w+)\(([^)]+)\)'

    for match in re.finditer(pattern, cleaned_text):
        predicate_name = match.group(1)
        args = match.group(2)

        # Count arguments
        arity = len([a.strip() for a in args.split(',') if a.strip()])

        # Create signature key
        sig_key = (predicate_name, arity)

        if sig_key not in seen_predicates:
            seen_predicates.add(sig_key)

            # Try to infer type signature from argument names
            arg_names = [a.strip() for a in args.split(',')]
            type_signature = []
            for arg in arg_names:
                # Capitalize first letter for type name
                if arg and arg[0].isupper():
                    type_signature.append(arg)
                else:
                    # Generic type
                    type_signature.append("Any")

            signatures.append(PredicateSignature(
                predicate_name=predicate_name,
                arity=arity,
                type_signature=type_signature,
                source_regulation=regulation_id,
                confidence=0.9,  # Would be calculated properly in production
                semantic_tags=_generate_semantic_tags(predicate_name)
            ))

    return signatures


def _generate_semantic_tags(predicate_name: str) -> List[str]:
    """
    Generate semantic tags for a predicate to improve matching.

    Examples:
    - client_knowledge -> ["client", "knowledge", "know", "understanding"]
    - product_risk -> ["product", "risk", "risky", "danger"]
    """
    tags = []

    # Split on underscores
    words = predicate_name.lower().split('_')
    tags.extend(words)

    # Add common synonyms/variations
    synonyms = {
        'client': ['customer', 'user', 'account'],
        'knowledge': ['know', 'understanding', 'awareness', 'expertise'],
        'risk': ['risky', 'danger', 'hazard', 'exposure'],
        'suitable': ['appropriate', 'fit', 'proper'],
        'product': ['instrument', 'security', 'asset'],
        'advice': ['recommendation', 'guidance', 'counsel'],
        'transaction': ['trade', 'deal', 'exchange'],
    }

    for word in words:
        if word in synonyms:
            tags.extend(synonyms[word])

    return list(set(tags))  # Remove duplicates
