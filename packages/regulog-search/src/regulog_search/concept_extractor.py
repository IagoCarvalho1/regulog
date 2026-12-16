"""
Concept Extractor

From paper Section 3.5:
Extracts semantic concepts from natural language queries.
Maps queries to predicate-like structures for matching.

Example:
Query: "Can I recommend crypto to 70-year-old client?"
Concepts: {
    'client_demographics': 'elderly',
    'product_type': 'crypto',
    'action': 'recommend',
    'assessment_needed': 'suitability'
}
"""

from typing import Dict, List, Any
from dataclasses import dataclass
import re


@dataclass
class ExtractedConcepts:
    """Result of concept extraction"""
    entities: List[str]
    relations: List[str]
    actions: List[str]
    inferred_predicates: List[str]
    weights: Dict[str, float]  # concept -> importance weight

    def to_dict(self) -> Dict[str, Any]:
        return {
            'entities': self.entities,
            'relations': self.relations,
            'actions': self.actions,
            'inferred_predicates': self.inferred_predicates,
            'weights': self.weights
        }

    def get_all_concepts(self) -> List[str]:
        """Get flat list of all extracted concepts"""
        return (self.entities + self.relations +
                self.actions + self.inferred_predicates)


class ConceptExtractor:
    """
    Extracts semantic concepts from natural language queries.

    In production, this would use an LLM or NLP pipeline.
    For now, we use rule-based extraction with domain knowledge.
    """

    def __init__(self):
        # Domain-specific concept mappings
        self.entity_patterns = {
            r'\bclient\b|\bcustomer\b|\binvestor\b': 'client',
            r'\bproduct\b|\binstrument\b|\basset\b': 'product',
            r'\bcrypto\b|\bcryptocurrency\b': 'crypto',
            r'\brisk\b|\brisky\b': 'risk',
            r'\bknowledge\b|\bexperience\b|\bexpertise\b': 'knowledge',
            r'\badvice\b|\brecommendation\b|\bguidance\b': 'advice',
            r'\btransaction\b|\btrade\b': 'transaction',
            r'\b\d+\s*year[s]?\s*old\b|\belderly\b|\bsenior\b': 'client_age',
        }

        self.action_patterns = {
            r'\brecommend\b|\badvise\b|\bsuggest\b': 'recommend',
            r'\bbuy\b|\bpurchase\b|\bacquire\b': 'buy',
            r'\bsell\b|\bdispose\b': 'sell',
            r'\binvest\b|\binvestment\b': 'invest',
            r'\bcheck\b|\bverify\b|\bvalidate\b': 'verify',
            r'\bassess\b|\bevaluate\b': 'assess',
        }

        self.relation_patterns = {
            r'\bsuit[a-z]*\b|\bappropriate\b': 'suitability',
            r'\bcompl[y|iant]*\b': 'compliance',
            r'\brisk[y]* level\b|\brisk assessment\b': 'risk_level',
            r'\bknowledge level\b|\bexperience level\b': 'knowledge_level',
        }

        # Predicate templates for common regulatory concepts
        self.predicate_templates = {
            'suitability': ['client_knowledge', 'product_risk', 'unsuitable', 'suitable'],
            'compliance': ['compliant', 'violation', 'requirement_met'],
            'risk': ['product_risk', 'client_risk_tolerance', 'risk_mismatch'],
            'advice': ['provides_advice', 'advice_given', 'recommendation_made'],
            'transaction': ['transaction_valid', 'transaction_limit', 'suspicious_transaction'],
        }

    async def extract_concepts(self, query: str) -> ExtractedConcepts:
        """
        Extract concepts from natural language query.

        Args:
            query: Natural language query

        Returns:
            ExtractedConcepts with entities, relations, actions, predicates
        """
        query_lower = query.lower()

        # Extract entities
        entities = self._extract_patterns(query_lower, self.entity_patterns)

        # Extract actions
        actions = self._extract_patterns(query_lower, self.action_patterns)

        # Extract relations
        relations = self._extract_patterns(query_lower, self.relation_patterns)

        # Infer predicates from extracted concepts
        inferred_predicates = self._infer_predicates(entities, actions, relations)

        # Calculate concept weights
        weights = self._calculate_weights(entities, actions, relations, inferred_predicates)

        return ExtractedConcepts(
            entities=entities,
            relations=relations,
            actions=actions,
            inferred_predicates=inferred_predicates,
            weights=weights
        )

    def _extract_patterns(self, text: str, patterns: Dict[str, str]) -> List[str]:
        """Extract concepts using regex patterns"""
        extracted = []
        for pattern, concept in patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                extracted.append(concept)
        return list(set(extracted))  # Remove duplicates

    def _infer_predicates(self,
                         entities: List[str],
                         actions: List[str],
                         relations: List[str]) -> List[str]:
        """
        Infer likely predicate names from extracted concepts.

        This is where we map natural language to Datalog-like predicates.
        """
        predicates = set()

        # Add predicates from relation templates
        for relation in relations:
            if relation in self.predicate_templates:
                predicates.update(self.predicate_templates[relation])

        # Combine entities with actions to form predicates
        for action in actions:
            for entity in entities:
                # e.g., "recommend" + "product" -> "recommends_product"
                predicates.add(f"{action}_{entity}")
                # Also add entity-based predicates
                predicates.add(f"{entity}_{action}")

        # Add entity attribute predicates
        for entity in entities:
            if entity == 'client':
                predicates.update(['client_knowledge', 'client_age', 'client_risk_tolerance'])
            elif entity == 'product':
                predicates.update(['product_risk', 'product_type', 'product_category'])
            elif entity == 'risk':
                predicates.update(['risk_level', 'risk_assessment', 'risk_mismatch'])

        # Add action-based predicates
        for action in actions:
            if action in ['recommend', 'advise']:
                predicates.update(['provides_advice', 'advice_suitable'])
            elif action in ['assess', 'verify']:
                predicates.update(['assessment_required', 'verification_needed'])

        return list(predicates)

    def _calculate_weights(self,
                          entities: List[str],
                          actions: List[str],
                          relations: List[str],
                          predicates: List[str]) -> Dict[str, float]:
        """
        Calculate importance weights for concepts.

        Actions and relations are typically more important than entities
        for regulatory matching.
        """
        weights = {}

        # Actions are highly important
        for action in actions:
            weights[action] = 1.0

        # Relations are very important
        for relation in relations:
            weights[relation] = 1.0

        # Entities are moderately important
        for entity in entities:
            weights[entity] = 0.7

        # Inferred predicates inherit weights
        for predicate in predicates:
            # Default medium weight
            base_weight = 0.6

            # Higher weight if derived from action or relation
            for action in actions:
                if action in predicate:
                    base_weight = max(base_weight, 0.8)

            for relation in relations:
                if relation in predicate:
                    base_weight = max(base_weight, 0.9)

            weights[predicate] = base_weight

        return weights
