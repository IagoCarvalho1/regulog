"""
Predicate Signature Index

From paper Section 3.5:
Index of predicate signatures for efficient query-to-regulation matching.
Built during compilation by LogicSynthesizerAgent.

Enables two-level semantic search:
1. Coarse: Match concepts to predicate signatures (high precision)
2. Fine: Embedding retrieval within matched regulations (high recall)
"""

from typing import Dict, List, Any, Set, Tuple, Optional
import json
import pickle
from pathlib import Path
from collections import defaultdict

from regulog_search.predicate_signature import RegulationSignature


class PredicateSignatureIndex:
    """
    Index of predicate signatures for efficient query-to-regulation matching.

    Built during compilation by LogicSynthesizerAgent.
    Enables filtering thousands of regulations to ~10 relevant ones.
    """

    def __init__(self):
        # Main storage: regulation_id -> RegulationSignature
        self.signatures: Dict[str, RegulationSignature] = {}

        # Inverted index: predicate_name -> List[regulation_id]
        self.predicate_lookup: Dict[str, List[str]] = defaultdict(list)

        # Semantic tag index for fuzzy matching
        self.semantic_tag_lookup: Dict[str, List[str]] = defaultdict(list)

        # Statistics
        self.total_regulations = 0
        self.total_predicates = 0

    def add_regulation_signature(self, signature: RegulationSignature) -> None:
        """
        Add a regulation signature to the index.

        Args:
            signature: RegulationSignature to add
        """
        if signature.regulation_id in self.signatures:
            # Update existing
            old_sig = self.signatures[signature.regulation_id]
            # Remove old entries from inverted indices
            self._remove_from_indices(old_sig)

        # Store signature
        self.signatures[signature.regulation_id] = signature

        # Update inverted indices
        for predicate in signature.predicates:
            # Predicate name lookup
            if signature.regulation_id not in self.predicate_lookup[predicate.predicate_name]:
                self.predicate_lookup[predicate.predicate_name].append(signature.regulation_id)

            # Semantic tag lookup
            for tag in predicate.semantic_tags:
                if signature.regulation_id not in self.semantic_tag_lookup[tag]:
                    self.semantic_tag_lookup[tag].append(signature.regulation_id)

        # Update stats
        self.total_regulations = len(self.signatures)
        self.total_predicates = sum(len(sig.predicates) for sig in self.signatures.values())

    def _remove_from_indices(self, signature: RegulationSignature) -> None:
        """Remove a signature from inverted indices"""
        for predicate in signature.predicates:
            if signature.regulation_id in self.predicate_lookup[predicate.predicate_name]:
                self.predicate_lookup[predicate.predicate_name].remove(signature.regulation_id)

            for tag in predicate.semantic_tags:
                if signature.regulation_id in self.semantic_tag_lookup[tag]:
                    self.semantic_tag_lookup[tag].remove(signature.regulation_id)

    def query_by_predicates(self,
                           predicate_names: List[str],
                           threshold: float = 0.1) -> List[Tuple[str, float]]:
        """
        Query regulations by predicate names.

        From paper Section 3.5:
        Match(Q, K) = {R_i | Overlap(Concepts(Q), Sig(R_i)) > θ}

        Args:
            predicate_names: List of predicate names (from concept extraction)
            threshold: Minimum overlap threshold

        Returns:
            List of (regulation_id, score) tuples, sorted by score
        """
        if not predicate_names:
            return []

        # Collect candidate regulations
        candidate_scores: Dict[str, float] = defaultdict(float)

        for pred_name in predicate_names:
            # Direct predicate match
            if pred_name in self.predicate_lookup:
                for reg_id in self.predicate_lookup[pred_name]:
                    candidate_scores[reg_id] += 1.0

            # Semantic tag match (lower weight)
            pred_lower = pred_name.lower().replace('_', ' ')
            for tag in pred_lower.split():
                if tag in self.semantic_tag_lookup:
                    for reg_id in self.semantic_tag_lookup[tag]:
                        candidate_scores[reg_id] += 0.5

        # Normalize scores and filter by threshold
        max_possible_score = len(predicate_names)
        results = []

        for reg_id, score in candidate_scores.items():
            normalized_score = score / max_possible_score if max_possible_score > 0 else 0.0
            if normalized_score >= threshold:
                results.append((reg_id, normalized_score))

        # Sort by score descending
        results.sort(key=lambda x: x[1], reverse=True)

        return results

    def query_by_concepts(self,
                         concepts: Dict[str, float],
                         threshold: float = 0.5,
                         top_k: int = 10) -> List[Tuple[str, float]]:
        """
        Query regulations by weighted concepts.

        More sophisticated than query_by_predicates - uses concept weights
        and performs similarity matching with predicate signatures.

        Args:
            concepts: Dict mapping concept names to importance weights
            threshold: Minimum match threshold
            top_k: Maximum results to return

        Returns:
            List of (regulation_id, score) tuples
        """
        results = []

        for reg_id, signature in self.signatures.items():
            match_score = signature.match_concepts(concepts, threshold)
            if match_score >= threshold:
                results.append((reg_id, match_score))

        # Sort by score and return top_k
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]

    def get_signature(self, regulation_id: str) -> Optional[RegulationSignature]:
        """Get signature for a specific regulation"""
        return self.signatures.get(regulation_id)

    def get_all_predicate_names(self) -> Set[str]:
        """Get set of all predicate names in the index"""
        return set(self.predicate_lookup.keys())

    def get_regulations_by_predicate(self, predicate_name: str) -> List[str]:
        """Get all regulations that use a specific predicate"""
        return self.predicate_lookup.get(predicate_name, [])

    def get_statistics(self) -> Dict[str, Any]:
        """Get index statistics"""
        return {
            'total_regulations': self.total_regulations,
            'total_predicates': self.total_predicates,
            'unique_predicate_names': len(self.predicate_lookup),
            'unique_semantic_tags': len(self.semantic_tag_lookup),
            'avg_predicates_per_regulation': self.total_predicates / self.total_regulations if self.total_regulations > 0 else 0
        }

    def save(self, path: str, format: str = 'json') -> None:
        """
        Persist index to disk.

        Args:
            path: File path to save to
            format: 'json' or 'pickle'
        """
        path_obj = Path(path)
        path_obj.parent.mkdir(parents=True, exist_ok=True)

        if format == 'json':
            data = {
                'signatures': {
                    reg_id: sig.to_dict()
                    for reg_id, sig in self.signatures.items()
                },
                'statistics': self.get_statistics()
            }
            with open(path, 'w') as f:
                json.dump(data, f, indent=2)

        elif format == 'pickle':
            with open(path, 'wb') as f:
                pickle.dump(self, f)

        else:
            raise ValueError(f"Unsupported format: {format}")

    @classmethod
    def load(cls, path: str, format: str = 'json') -> 'PredicateSignatureIndex':
        """
        Load index from disk.

        Args:
            path: File path to load from
            format: 'json' or 'pickle'

        Returns:
            Loaded PredicateSignatureIndex
        """
        if format == 'json':
            with open(path, 'r') as f:
                data = json.load(f)

            index = cls()
            for reg_id, sig_data in data['signatures'].items():
                signature = RegulationSignature.from_dict(sig_data)
                index.add_regulation_signature(signature)

            return index

        elif format == 'pickle':
            with open(path, 'rb') as f:
                return pickle.load(f)

        else:
            raise ValueError(f"Unsupported format: {format}")

    def merge(self, other: 'PredicateSignatureIndex') -> None:
        """
        Merge another index into this one.

        Useful when processing multiple regulation sets.
        """
        for reg_id, signature in other.signatures.items():
            self.add_regulation_signature(signature)

    def __len__(self) -> int:
        return self.total_regulations

    def __contains__(self, regulation_id: str) -> bool:
        return regulation_id in self.signatures

    def __repr__(self) -> str:
        stats = self.get_statistics()
        return (f"PredicateSignatureIndex("
                f"regulations={stats['total_regulations']}, "
                f"predicates={stats['unique_predicate_names']})")
