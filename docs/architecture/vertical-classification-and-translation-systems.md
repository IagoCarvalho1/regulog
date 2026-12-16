# Vertical Classification and Translation Systems

*Domain-specific rule classification and Datalog translation optimized for regulatory verticals*

## Domain-Specific Classification Taxonomies

Each regulog vertical uses specialized classification systems that understand the unique characteristics of their regulatory domain.

### Financial Services Classification System

```python
class FinancialServicesClassificationAgent:
    def __init__(self, embedding_retriever):
        self.embedding_retriever = embedding_retriever
        self.financial_taxonomy = self.load_financial_taxonomy()

    def load_financial_taxonomy(self):
        """Financial services specific rule classification"""
        return {
            # Conduct Rules (FCA COBS, MiFID II)
            'conduct_rules': {
                'suitability_rules': {
                    'patterns': ['suitable', 'appropriate', 'knowledge', 'experience', 'objectives'],
                    'entities': ['client', 'investor', 'product', 'advice'],
                    'datalog_template': 'suitability_violation(firm_id, client_id, product_id)',
                    'fca_refs': ['COBS 9.2', 'COBS 10.1'],
                    'mifid_refs': ['Article 25']
                },
                'best_execution_rules': {
                    'patterns': ['best execution', 'venue', 'execution policy', 'order handling'],
                    'entities': ['firm', 'client', 'order', 'venue', 'instrument'],
                    'datalog_template': 'best_execution_violation(firm_id, order_id)',
                    'fca_refs': ['COBS 11.2'],
                    'mifid_refs': ['Article 27']
                },
                'fair_treatment_rules': {
                    'patterns': ['fair treatment', 'customers interests', 'conflicts of interest'],
                    'entities': ['firm', 'client', 'conflict', 'interest'],
                    'datalog_template': 'fair_treatment_violation(firm_id, client_id)',
                    'fca_refs': ['COBS 2.1', 'SYSC 10'],
                    'mifid_refs': ['Article 23']
                }
            },

            # Prudential Rules (Basel III, CRR/CRD IV)
            'prudential_rules': {
                'capital_adequacy_rules': {
                    'patterns': ['capital ratio', 'tier 1', 'tier 2', 'leverage ratio', 'capital buffer'],
                    'entities': ['bank', 'capital', 'risk_weighted_assets', 'exposure'],
                    'datalog_template': 'capital_adequacy_violation(bank_id, ratio_type)',
                    'basel_refs': ['Basel III Framework'],
                    'eu_refs': ['CRR Article 92']
                },
                'liquidity_rules': {
                    'patterns': ['liquidity coverage', 'stable funding', 'liquid assets'],
                    'entities': ['bank', 'liquid_assets', 'cash_outflows', 'funding'],
                    'datalog_template': 'liquidity_violation(bank_id, ratio_type)',
                    'basel_refs': ['LCR', 'NSFR'],
                    'eu_refs': ['CRR Article 412']
                },
                'large_exposure_rules': {
                    'patterns': ['large exposure', 'concentration', 'exposure limit'],
                    'entities': ['bank', 'counterparty', 'exposure', 'eligible_capital'],
                    'datalog_template': 'large_exposure_violation(bank_id, counterparty_id)',
                    'basel_refs': ['Large Exposures Framework'],
                    'eu_refs': ['CRR Part Four']
                }
            },

            # Market Rules (MAR, EMIR)
            'market_rules': {
                'market_abuse_rules': {
                    'patterns': ['inside information', 'market manipulation', 'disclosure'],
                    'entities': ['person', 'issuer', 'financial_instrument', 'information'],
                    'datalog_template': 'market_abuse_violation(person_id, violation_type)',
                    'eu_refs': ['MAR Article 14', 'MAR Article 15']
                },
                'clearing_rules': {
                    'patterns': ['central clearing', 'OTC derivative', 'clearing obligation'],
                    'entities': ['counterparty', 'derivative', 'ccp', 'clearing_threshold'],
                    'datalog_template': 'clearing_violation(counterparty_id, derivative_id)',
                    'eu_refs': ['EMIR Article 4']
                }
            },

            # Reporting Rules (MiFIR, SFTR)
            'reporting_rules': {
                'transaction_reporting_rules': {
                    'patterns': ['transaction reporting', 'trade repository', 'reporting deadline'],
                    'entities': ['firm', 'transaction', 'competent_authority', 'instrument'],
                    'datalog_template': 'transaction_reporting_violation(firm_id, transaction_id)',
                    'eu_refs': ['MiFIR Article 26']
                },
                'securities_financing_rules': {
                    'patterns': ['securities financing', 'repo', 'securities lending', 'margin lending'],
                    'entities': ['counterparty', 'sft', 'trade_repository'],
                    'datalog_template': 'sftr_violation(counterparty_id, sft_id)',
                    'eu_refs': ['SFTR Article 4']
                }
            }
        }

    def classify_financial_rule(self, rule_text, document_context):
        """Classify rule using financial services taxonomy"""

        # Multi-level classification
        primary_category = self.classify_primary_category(rule_text)
        secondary_category = self.classify_secondary_category(rule_text, primary_category)
        entity_analysis = self.extract_financial_entities(rule_text)
        threshold_analysis = self.extract_financial_thresholds(rule_text)
        temporal_analysis = self.extract_financial_timing(rule_text)

        # Regulatory framework mapping
        framework_mapping = self.map_to_regulatory_frameworks(
            rule_text, primary_category, secondary_category
        )

        return {
            'primary_category': primary_category,
            'secondary_category': secondary_category,
            'entities': entity_analysis,
            'thresholds': threshold_analysis,
            'temporal_elements': temporal_analysis,
            'regulatory_frameworks': framework_mapping,
            'datalog_template': self.get_datalog_template(primary_category, secondary_category),
            'confidence_score': self.calculate_classification_confidence(rule_text)
        }

    def extract_financial_entities(self, rule_text):
        """Extract financial services specific entities"""

        financial_entities = {
            'regulated_entities': ['firm', 'bank', 'investment_firm', 'credit_institution'],
            'clients': ['retail_client', 'professional_client', 'eligible_counterparty'],
            'products': ['financial_instrument', 'derivative', 'security', 'fund'],
            'activities': ['advice', 'execution', 'portfolio_management', 'underwriting'],
            'markets': ['trading_venue', 'mtf', 'otf', 'regulated_market'],
            'infrastructure': ['ccp', 'csd', 'trade_repository']
        }

        extracted_entities = {}
        for category, entity_types in financial_entities.items():
            for entity_type in entity_types:
                if self.entity_mentioned(rule_text, entity_type):
                    if category not in extracted_entities:
                        extracted_entities[category] = []
                    extracted_entities[category].append(entity_type)

        return extracted_entities

    def extract_financial_thresholds(self, rule_text):
        """Extract financial thresholds and ratios"""

        threshold_patterns = {
            'capital_ratios': r'(\d+(?:\.\d+)?)\s*%.*(?:capital|ratio)',
            'monetary_amounts': r'€(\d+(?:,\d{3})*(?:\.\d{2})?)\s*(?:million|billion)?',
            'percentages': r'(\d+(?:\.\d+)?)\s*%',
            'basis_points': r'(\d+)\s*basis\s*points',
            'time_periods': r'(\d+)\s*(days?|months?|years?)',
            'leverage_ratios': r'leverage.*?(\d+(?:\.\d+)?)\s*%',
            'liquidity_ratios': r'(?:LCR|liquidity).*?(\d+)\s*%'
        }

        extracted_thresholds = {}
        for threshold_type, pattern in threshold_patterns.items():
            matches = re.findall(pattern, rule_text, re.IGNORECASE)
            if matches:
                extracted_thresholds[threshold_type] = matches

        return extracted_thresholds
```

### Data Privacy Classification System

```python
class DataPrivacyClassificationAgent:
    def __init__(self, embedding_retriever):
        self.embedding_retriever = embedding_retriever
        self.privacy_taxonomy = self.load_privacy_taxonomy()

    def load_privacy_taxonomy(self):
        """Data privacy specific rule classification"""
        return {
            # GDPR Principles (Article 5)
            'processing_principles': {
                'lawfulness_rules': {
                    'patterns': ['lawful basis', 'consent', 'legitimate interest', 'contract'],
                    'entities': ['controller', 'processor', 'data_subject', 'personal_data'],
                    'datalog_template': 'lawfulness_violation(controller_id, processing_id)',
                    'gdpr_refs': ['Article 6']
                },
                'purpose_limitation_rules': {
                    'patterns': ['purpose limitation', 'compatible purpose', 'further processing'],
                    'entities': ['processing_purpose', 'personal_data', 'controller'],
                    'datalog_template': 'purpose_limitation_violation(controller_id, processing_id)',
                    'gdpr_refs': ['Article 5(1)(b)']
                },
                'data_minimization_rules': {
                    'patterns': ['data minimization', 'adequate', 'relevant', 'excessive'],
                    'entities': ['personal_data', 'processing_purpose', 'data_categories'],
                    'datalog_template': 'data_minimization_violation(controller_id, processing_id)',
                    'gdpr_refs': ['Article 5(1)(c)']
                },
                'accuracy_rules': {
                    'patterns': ['accurate', 'up to date', 'rectification', 'erasure'],
                    'entities': ['personal_data', 'data_subject', 'controller'],
                    'datalog_template': 'accuracy_violation(controller_id, data_subject_id)',
                    'gdpr_refs': ['Article 5(1)(d)']
                }
            },

            # Individual Rights (Chapter III)
            'data_subject_rights': {
                'access_rights': {
                    'patterns': ['right of access', 'data subject access', 'copy of data'],
                    'entities': ['data_subject', 'controller', 'personal_data'],
                    'datalog_template': 'access_right_violation(controller_id, request_id)',
                    'gdpr_refs': ['Article 15']
                },
                'rectification_rights': {
                    'patterns': ['right to rectification', 'inaccurate data', 'incomplete data'],
                    'entities': ['data_subject', 'controller', 'personal_data'],
                    'datalog_template': 'rectification_right_violation(controller_id, request_id)',
                    'gdpr_refs': ['Article 16']
                },
                'erasure_rights': {
                    'patterns': ['right to erasure', 'right to be forgotten', 'deletion'],
                    'entities': ['data_subject', 'controller', 'personal_data'],
                    'datalog_template': 'erasure_right_violation(controller_id, request_id)',
                    'gdpr_refs': ['Article 17']
                },
                'portability_rights': {
                    'patterns': ['data portability', 'structured format', 'machine-readable'],
                    'entities': ['data_subject', 'controller', 'personal_data'],
                    'datalog_template': 'portability_right_violation(controller_id, request_id)',
                    'gdpr_refs': ['Article 20']
                }
            },

            # Security and Breach (Chapter IV)
            'security_requirements': {
                'data_protection_by_design_rules': {
                    'patterns': ['data protection by design', 'privacy by design', 'appropriate measures'],
                    'entities': ['controller', 'processor', 'processing_system'],
                    'datalog_template': 'design_violation(controller_id, system_id)',
                    'gdpr_refs': ['Article 25']
                },
                'security_measures_rules': {
                    'patterns': ['appropriate security', 'technical measures', 'organizational measures'],
                    'entities': ['controller', 'processor', 'personal_data'],
                    'datalog_template': 'security_violation(controller_id, processing_id)',
                    'gdpr_refs': ['Article 32']
                },
                'breach_notification_rules': {
                    'patterns': ['personal data breach', 'supervisory authority', '72 hours'],
                    'entities': ['controller', 'supervisory_authority', 'data_breach'],
                    'datalog_template': 'breach_notification_violation(controller_id, breach_id)',
                    'gdpr_refs': ['Article 33']
                }
            },

            # Accountability (Chapter IV)
            'accountability_requirements': {
                'record_keeping_rules': {
                    'patterns': ['records of processing', 'processing activities', 'documentation'],
                    'entities': ['controller', 'processor', 'processing_record'],
                    'datalog_template': 'record_keeping_violation(controller_id)',
                    'gdpr_refs': ['Article 30']
                },
                'dpia_rules': {
                    'patterns': ['data protection impact assessment', 'high risk', 'DPIA'],
                    'entities': ['controller', 'processing_operation', 'impact_assessment'],
                    'datalog_template': 'dpia_violation(controller_id, processing_id)',
                    'gdpr_refs': ['Article 35']
                }
            }
        }

    def classify_privacy_rule(self, rule_text, document_context):
        """Classify rule using data privacy taxonomy"""

        # GDPR-specific classification
        gdpr_principle = self.identify_gdpr_principle(rule_text)
        data_subject_right = self.identify_data_subject_right(rule_text)
        controller_obligation = self.identify_controller_obligation(rule_text)

        # Entity and data type analysis
        privacy_entities = self.extract_privacy_entities(rule_text)
        data_types = self.extract_data_types(rule_text)
        processing_activities = self.extract_processing_activities(rule_text)

        # Temporal and threshold analysis
        time_limits = self.extract_privacy_time_limits(rule_text)
        risk_thresholds = self.extract_privacy_risk_thresholds(rule_text)

        return {
            'gdpr_principle': gdpr_principle,
            'data_subject_right': data_subject_right,
            'controller_obligation': controller_obligation,
            'privacy_entities': privacy_entities,
            'data_types': data_types,
            'processing_activities': processing_activities,
            'time_limits': time_limits,
            'risk_thresholds': risk_thresholds,
            'datalog_template': self.get_privacy_datalog_template(gdpr_principle, data_subject_right),
            'jurisdiction_scope': self.determine_privacy_jurisdiction_scope(rule_text)
        }
```

### AI Governance Classification System

```python
class AIGovernanceClassificationAgent:
    def __init__(self, embedding_retriever):
        self.embedding_retriever = embedding_retriever
        self.ai_taxonomy = self.load_ai_governance_taxonomy()

    def load_ai_governance_taxonomy(self):
        """AI governance specific rule classification"""
        return {
            # EU AI Act Risk Categories
            'risk_classification': {
                'prohibited_ai_rules': {
                    'patterns': ['prohibited AI practices', 'cognitive behavioral manipulation', 'social scoring'],
                    'entities': ['ai_system', 'deployer', 'natural_person'],
                    'datalog_template': 'prohibited_ai_violation(deployer_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 5']
                },
                'high_risk_ai_rules': {
                    'patterns': ['high-risk AI system', 'critical infrastructure', 'fundamental rights'],
                    'entities': ['provider', 'deployer', 'ai_system', 'use_case'],
                    'datalog_template': 'high_risk_ai_violation(provider_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 6', 'Annex III']
                },
                'limited_risk_ai_rules': {
                    'patterns': ['transparency obligations', 'interaction with humans', 'emotional recognition'],
                    'entities': ['provider', 'deployer', 'ai_system', 'natural_person'],
                    'datalog_template': 'transparency_violation(provider_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 52']
                }
            },

            # Provider Obligations
            'provider_obligations': {
                'risk_management_rules': {
                    'patterns': ['risk management system', 'risk assessment', 'risk mitigation'],
                    'entities': ['provider', 'ai_system', 'risk_management_system'],
                    'datalog_template': 'risk_management_violation(provider_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 9']
                },
                'data_governance_rules': {
                    'patterns': ['training data', 'testing data', 'validation data', 'data governance'],
                    'entities': ['provider', 'ai_system', 'training_dataset'],
                    'datalog_template': 'data_governance_violation(provider_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 10']
                },
                'technical_documentation_rules': {
                    'patterns': ['technical documentation', 'system design', 'development process'],
                    'entities': ['provider', 'ai_system', 'technical_documentation'],
                    'datalog_template': 'documentation_violation(provider_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 11']
                },
                'record_keeping_rules': {
                    'patterns': ['automatic logging', 'logs', 'record keeping', 'traceability'],
                    'entities': ['provider', 'ai_system', 'log_record'],
                    'datalog_template': 'logging_violation(provider_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 12']
                }
            },

            # Deployer Obligations
            'deployer_obligations': {
                'human_oversight_rules': {
                    'patterns': ['human oversight', 'human supervision', 'meaningful human control'],
                    'entities': ['deployer', 'ai_system', 'human_overseer'],
                    'datalog_template': 'human_oversight_violation(deployer_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 14', 'Article 26']
                },
                'monitoring_rules': {
                    'patterns': ['monitoring', 'performance monitoring', 'system monitoring'],
                    'entities': ['deployer', 'ai_system', 'monitoring_system'],
                    'datalog_template': 'monitoring_violation(deployer_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 26']
                },
                'impact_assessment_rules': {
                    'patterns': ['fundamental rights impact assessment', 'FRIA', 'impact assessment'],
                    'entities': ['deployer', 'ai_system', 'impact_assessment'],
                    'datalog_template': 'impact_assessment_violation(deployer_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 27']
                }
            },

            # Conformity Assessment
            'conformity_assessment': {
                'ce_marking_rules': {
                    'patterns': ['CE marking', 'conformity marking', 'declaration of conformity'],
                    'entities': ['provider', 'ai_system', 'ce_marking'],
                    'datalog_template': 'ce_marking_violation(provider_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 19', 'Article 48']
                },
                'quality_management_rules': {
                    'patterns': ['quality management system', 'quality assurance', 'QMS'],
                    'entities': ['provider', 'ai_system', 'quality_management_system'],
                    'datalog_template': 'quality_management_violation(provider_id, ai_system_id)',
                    'eu_ai_act_refs': ['Article 17']
                }
            }
        }

    def classify_ai_governance_rule(self, rule_text, document_context):
        """Classify rule using AI governance taxonomy"""

        # AI Act specific classification
        risk_category = self.identify_ai_risk_category(rule_text)
        stakeholder_obligation = self.identify_stakeholder_obligation(rule_text)
        lifecycle_phase = self.identify_ai_lifecycle_phase(rule_text)

        # AI system characteristics
        ai_system_types = self.extract_ai_system_types(rule_text)
        use_cases = self.extract_ai_use_cases(rule_text)
        stakeholders = self.extract_ai_stakeholders(rule_text)

        # Technical requirements
        technical_requirements = self.extract_technical_requirements(rule_text)
        assessment_requirements = self.extract_assessment_requirements(rule_text)

        return {
            'risk_category': risk_category,
            'stakeholder_obligation': stakeholder_obligation,
            'lifecycle_phase': lifecycle_phase,
            'ai_system_types': ai_system_types,
            'use_cases': use_cases,
            'stakeholders': stakeholders,
            'technical_requirements': technical_requirements,
            'assessment_requirements': assessment_requirements,
            'datalog_template': self.get_ai_governance_datalog_template(risk_category, stakeholder_obligation),
            'regulatory_framework': self.determine_ai_regulatory_framework(rule_text)
        }
```

## Domain-Specific Translation Agents

Each vertical has specialized translation agents that understand domain-specific regulatory language and patterns.

### Financial Services Translation Agent

```python
class FinancialServicesTranslationAgent:
    def __init__(self, embedding_retriever):
        self.embedding_retriever = embedding_retriever
        self.financial_patterns = self.load_financial_datalog_patterns()
        self.conservative_mappings = self.load_financial_conservative_mappings()

    def translate_financial_rule_to_datalog(self, classified_rule):
        """Translate financial rule using domain-specific patterns"""

        # Get financial services context
        translation_context = self.embedding_retriever.retrieve_financial_context(
            rule_text=classified_rule.rule_text,
            primary_category=classified_rule.primary_category,
            entities=classified_rule.entities,
            thresholds=classified_rule.thresholds
        )

        # Apply domain-specific translation patterns
        if classified_rule.primary_category == 'conduct_rules':
            return self.translate_conduct_rule(classified_rule, translation_context)
        elif classified_rule.primary_category == 'prudential_rules':
            return self.translate_prudential_rule(classified_rule, translation_context)
        elif classified_rule.primary_category == 'market_rules':
            return self.translate_market_rule(classified_rule, translation_context)
        elif classified_rule.primary_category == 'reporting_rules':
            return self.translate_reporting_rule(classified_rule, translation_context)

    def translate_conduct_rule(self, classified_rule, context):
        """Translate FCA COBS/MiFID conduct rules"""

        if classified_rule.secondary_category == 'suitability_rules':
            return self.generate_suitability_datalog(classified_rule, context)
        elif classified_rule.secondary_category == 'best_execution_rules':
            return self.generate_best_execution_datalog(classified_rule, context)
        elif classified_rule.secondary_category == 'fair_treatment_rules':
            return self.generate_fair_treatment_datalog(classified_rule, context)

    def generate_suitability_datalog(self, rule, context):
        """Generate Datalog for suitability assessment rules"""

        # Extract key elements for suitability
        entities = self.extract_suitability_entities(rule.rule_text)
        requirements = self.extract_suitability_requirements(rule.rule_text)

        # Apply conservative interpretation for ambiguous terms
        conservative_requirements = self.apply_conservative_suitability_interpretation(requirements)

        datalog_code = f"""
        % Suitability assessment requirements - {rule.rule_id}
        suitability_assessment_required({entities['firm']}, {entities['client']}, {entities['product']}) :-
            provides_advice({entities['firm']}, {entities['client']}, advice_id),
            recommends_product(advice_id, {entities['product']}).

        % Conservative interpretation of suitability requirements
        adequate_suitability_assessment({entities['client']}, {entities['product']}) :-
            {conservative_requirements['knowledge_requirement']},
            {conservative_requirements['experience_requirement']},
            {conservative_requirements['financial_situation_requirement']},
            {conservative_requirements['investment_objectives_requirement']}.

        % Violation detection
        fca_violation({entities['firm']}, "inadequate_suitability_assessment") :-
            suitability_assessment_required({entities['firm']}, {entities['client']}, {entities['product']}),
            !adequate_suitability_assessment({entities['client']}, {entities['product']}).
        """

        return {
            'datalog_code': datalog_code,
            'conservative_interpretations': conservative_requirements,
            'regulatory_references': rule.regulatory_frameworks,
            'confidence_score': self.calculate_translation_confidence(rule, context)
        }
```

This vertical-specific approach ensures each regulatory domain gets the specialized handling it needs for maximum accuracy and regulatory compliance.
