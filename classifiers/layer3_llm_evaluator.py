"""
Layer 3: LLM Evaluator (Classifier)
Uses LLM (OpenAI GPT-4 or Google Gemini) for intelligent classification
"""

import json
import re
import pandas as pd
from typing import Dict, List, Optional
from config import settings, bb_rules, prompts


class LLMEvaluator:
    """
    LLM-based classifier using GPT-4 or Gemini
    """
    
    def __init__(self):
        """
        Initialize the LLM evaluator
        """
        self.confidence_threshold = settings.LAYER3_CONFIDENCE_THRESHOLD
        self.llm_provider = settings.LLM_PROVIDER
        self.temperature = settings.LLM_TEMPERATURE
        
        print(f"✅ Layer 3 initializing...")
        print(f"   LLM Provider: {self.llm_provider}")
        print(f"   Confidence threshold: {self.confidence_threshold}")
        print(f"   Temperature: {self.temperature}")
        
        # Initialize LLM client
        self._initialize_llm_client()
    
    def _initialize_llm_client(self):
        """
        Initialize the appropriate LLM client based on provider
        """
        if self.llm_provider == "azure_openai":
            # Validate Azure OpenAI credentials
            if not all([settings.AZURE_OPENAI_ENDPOINT, 
                       settings.AZURE_OPENAI_API_KEY,
                       settings.AZURE_OPENAI_DEPLOYMENT]):
                print("   ⚠️  WARNING: Azure OpenAI credentials not complete in .env file")
                print("   Required: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT")
                self.client = None
                return
            
            from openai import AzureOpenAI
            self.client = AzureOpenAI(
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION
            )
            self.model = settings.AZURE_OPENAI_DEPLOYMENT
            print(f"   ✅ Azure OpenAI client initialized")
            print(f"      Endpoint: {settings.AZURE_OPENAI_ENDPOINT}")
            print(f"      Deployment: {settings.AZURE_OPENAI_DEPLOYMENT}")
            
        elif self.llm_provider == "openai":
            if not settings.OPENAI_API_KEY:
                print("   ⚠️  WARNING: OPENAI_API_KEY not set in .env file")
                print("   Layer 3 will not work without API key!")
                self.client = None
                return
            
            from openai import OpenAI
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = settings.OPENAI_MODEL
            print(f"   ✅ OpenAI client initialized (model: {self.model})")
            
        elif self.llm_provider == "gemini":
            if not settings.GEMINI_API_KEY:
                print("   ⚠️  WARNING: GEMINI_API_KEY not set in .env file")
                print("   Layer 3 will not work without API key!")
                self.client = None
                return
            
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.client = genai.GenerativeModel(settings.GEMINI_MODEL)
            self.model = settings.GEMINI_MODEL
            print(f"   ✅ Gemini client initialized (model: {self.model})")
            
        else:
            print(f"   ❌ Unknown LLM provider: {self.llm_provider}")
            self.client = None
    
    def _format_prompt(self, sku_data: Dict, candidates: List[Dict]) -> str:
        """
        Format the LLM prompt with SKU data and candidates
        
        Args:
            sku_data: SKU data dictionary
            candidates: List of candidate categories from Layer 2
            
        Returns:
            Formatted prompt string
        """
        # Format candidate categories
        candidates_text = prompts.format_candidate_categories([
            (c['L1'], c['L2'], c['L3'], c['similarity'])
            for c in candidates
        ])
        
        # Format BB rules summary
        bb_rules_text = prompts.format_bb_rules_summary(sku_data, bb_rules)
        
        # Helper function to safely get and truncate string fields
        def safe_get(field, max_len=None):
            value = sku_data.get(field, '')
            # Handle None, NaN, empty string
            if value is None or value == '' or (isinstance(value, float) and pd.isna(value)):
                return 'N/A'
            value = str(value)
            if max_len and len(value) > max_len:
                return value[:max_len]
            return value
        
        # Fill prompt template
        prompt = prompts.ACTIVE_LLM_EVALUATOR_PROMPT.format(
            sku_id=safe_get('sku_id') or 'unknown',
            product_name=safe_get('sku_name'),
            product_group=safe_get('product_group'),
            brand=safe_get('brand'),
            description=safe_get('sku_description'),
            about_product=safe_get('ds_about_the_product', 500),
            features=safe_get('ds_features', 300),
            benefits=safe_get('ds_benefits', 200),
            composition=safe_get('ds_composition', 200),
            specification=safe_get('ds_specification', 200),
            how_to_use=safe_get('ds_how_to_use', 150),
            nutritional_facts=safe_get('ds_nutritional_facts', 200),
            candidate_categories=candidates_text,
            bb_rules=bb_rules_text
        )
        
        return prompt
    
    def _call_llm(self, prompt: str) -> Optional[str]:
        """
        Call the LLM API
        
        Args:
            prompt: Formatted prompt
            
        Returns:
            LLM response text or None if error
        """
        if not self.client:
            print("   ❌ LLM client not initialized (missing API key)")
            return None
        
        try:
            if self.llm_provider == "azure_openai":
                # Azure OpenAI uses same API as OpenAI
                response = self.client.chat.completions.create(
                    model=self.model,  # This is the deployment name for Azure
                    messages=[
                        {"role": "system", "content": "You are a product categorization expert for BigBasket's Baby Care products. Respond only with valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature,
                    max_tokens=500
                )
                return response.choices[0].message.content
                
            elif self.llm_provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a product categorization expert for BigBasket's Baby Care products. Respond only with valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature,
                    max_tokens=500
                )
                return response.choices[0].message.content
            
            elif self.llm_provider == "gemini":
                response = self.client.generate_content(
                    prompt,
                    generation_config={
                        'temperature': self.temperature,
                        'max_output_tokens': 500
                    }
                )
                return response.text
            
        except Exception as e:
            print(f"   ❌ LLM API error: {e}")
            return None
    
    def _parse_llm_response(self, response_text: str) -> Optional[Dict]:
        """
        Parse LLM JSON response
        
        Args:
            response_text: Raw LLM response
            
        Returns:
            Parsed dictionary or None if parsing fails
        """
        if not response_text:
            return None
        
        try:
            # Try to extract JSON from response
            # LLM might wrap JSON in markdown code blocks
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                # Try to find JSON object directly
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    json_str = response_text
            
            # Parse JSON
            result = json.loads(json_str)
            
            # Validate required fields
            required_fields = ['L1', 'L2', 'L3', 'confidence', 'reasoning']
            for field in required_fields:
                if field not in result:
                    print(f"   ⚠️  Missing field in LLM response: {field}")
                    return None
            
            return result
            
        except json.JSONDecodeError as e:
            print(f"   ❌ JSON parsing error: {e}")
            print(f"   Response: {response_text[:200]}...")
            return None
    
    def classify_sku(self, sku_data: Dict, candidates: Optional[List[Dict]] = None) -> Dict:
        """
        Classify a single SKU using LLM
        
        Args:
            sku_data: Dictionary with SKU information
            candidates: Optional list of candidate categories from Layer 2
            
        Returns:
            Classification result dictionary
        """
        sku_id = sku_data.get('sku_id', 'unknown')
        
        # If no candidates provided, create empty list
        if not candidates:
            candidates = sku_data.get('layer2_candidates', [])
        
        # If still no candidates, return error
        if not candidates:
            return {
                'sku_id': sku_id,
                'L1': None,
                'L2': None,
                'L3': None,
                'confidence': 0.0,
                'classified_by': 'layer3_llm',
                'method': 'no_candidates',
                'reasoning': 'No candidate categories provided',
                'error': 'No candidates from Layer 2'
            }
        
        # Format prompt
        prompt = self._format_prompt(sku_data, candidates)
        
        # Call LLM
        response_text = self._call_llm(prompt)
        
        if not response_text:
            return {
                'sku_id': sku_id,
                'L1': None,
                'L2': None,
                'L3': None,
                'confidence': 0.0,
                'classified_by': 'layer3_llm',
                'method': 'api_error',
                'reasoning': 'LLM API call failed',
                'error': 'API call failed'
            }
        
        # Parse response
        parsed_result = self._parse_llm_response(response_text)
        
        if not parsed_result:
            return {
                'sku_id': sku_id,
                'L1': None,
                'L2': None,
                'L3': None,
                'confidence': 0.0,
                'classified_by': 'layer3_llm',
                'method': 'parse_error',
                'reasoning': 'Failed to parse LLM response',
                'error': 'JSON parsing failed',
                'raw_response': response_text[:200]
            }
        
        # Return successful classification
        return {
            'sku_id': sku_id,
            'L1': parsed_result['L1'],
            'L2': parsed_result['L2'],
            'L3': parsed_result['L3'],
            'confidence': float(parsed_result['confidence']),
            'classified_by': 'layer3_llm',
            'method': 'llm_evaluation',
            'reasoning': parsed_result['reasoning'],
            'matched_keywords': parsed_result.get('matched_keywords', []),
            'applied_rules': parsed_result.get('applied_rules', []),
            'selected_candidate_number': parsed_result.get('selected_category_number', None),
            'raw_response': response_text
        }
    
    def classify_with_feedback(self, sku_data: Dict, previous_result: Dict, judge_feedback: str, 
                               violated_rules: List[str], suggested_improvements: str, 
                               rework_attempt: int) -> Dict:
        """
        Rework classification based on judge feedback
        
        Args:
            sku_data: Original SKU data
            previous_result: Previous Layer 3 classification (rejected)
            judge_feedback: Feedback from judge
            violated_rules: List of violated rule IDs
            suggested_improvements: Specific suggestions from judge
            rework_attempt: Current rework attempt number (1, 2, or 3)
            
        Returns:
            New classification result
        """
        sku_id = sku_data.get('sku_id', 'unknown')
        
        # Get candidates (reuse from previous attempt)
        candidates = sku_data.get('layer2_candidates', [])
        
        if not candidates:
            return previous_result  # Can't rework without candidates
        
        # Helper function for safe string extraction
        def safe_get(field, max_len=None):
            value = sku_data.get(field, '')
            if value is None or value == '' or (isinstance(value, float) and pd.isna(value)):
                return 'N/A'
            value = str(value)
            if max_len and len(value) > max_len:
                return value[:max_len]
            return value
        
        # Format candidates
        candidates_text = prompts.format_candidate_categories([
            (c['L1'], c['L2'], c['L3'], c['similarity'])
            for c in candidates
        ])
        
        # Format rework prompt
        prompt = prompts.ACTIVE_LLM_REWORK_PROMPT.format(
            sku_id=safe_get('sku_id'),
            product_name=safe_get('sku_name'),
            brand=safe_get('brand'),
            description=safe_get('sku_description'),
            about_product=safe_get('ds_about_the_product', 500),
            features=safe_get('ds_features', 300),
            composition=safe_get('ds_composition', 200),
            product_group=safe_get('product_group'),
            previous_L1=previous_result.get('L1', 'N/A'),
            previous_L2=previous_result.get('L2', 'N/A'),
            previous_L3=previous_result.get('L3', 'N/A'),
            previous_reasoning=previous_result.get('reasoning', 'N/A'),
            previous_keywords=', '.join(previous_result.get('matched_keywords', [])),
            judge_feedback=judge_feedback,
            suggested_improvements=suggested_improvements,
            violated_rules=', '.join(violated_rules) if violated_rules else 'None',
            candidate_categories=candidates_text
        )
        
        # Call LLM with rework prompt
        response_text = self._call_llm(prompt)
        
        if not response_text:
            # Rework failed
            result = previous_result.copy()
            result['rework_failed'] = True
            result['rework_attempt'] = rework_attempt
            return result
        
        # Parse response
        parsed_result = self._parse_llm_response(response_text)
        
        if not parsed_result:
            # Parsing failed
            result = previous_result.copy()
            result['rework_failed'] = True
            result['rework_attempt'] = rework_attempt
            return result
        
        # Return reworked classification
        return {
            'sku_id': sku_id,
            'L1': parsed_result['L1'],
            'L2': parsed_result['L2'],
            'L3': parsed_result['L3'],
            'confidence': float(parsed_result['confidence']),
            'classified_by': 'layer3_llm',
            'method': 'llm_rework',
            'reasoning': parsed_result['reasoning'],
            'matched_keywords': parsed_result.get('matched_keywords', []),
            'applied_rules': parsed_result.get('applied_rules', []),
            'selected_candidate_number': parsed_result.get('selected_category_number', None),
            'rework_attempt': rework_attempt,
            'changes_made': parsed_result.get('changes_made', ''),
            'rule_compliance_notes': parsed_result.get('rule_compliance_notes', ''),
            'raw_response': response_text
        }
    
    def classify_batch(self, skus: List[Dict]) -> tuple[List[Dict], List[Dict]]:
        """
        Classify a batch of SKUs
        
        Args:
            skus: List of SKU data dictionaries
            
        Returns:
            Tuple of (accepted_classifications, rejected_skus)
        """
        accepted = []
        rejected = []
        
        print(f"\n   Processing {len(skus)} SKUs through Layer 3...")
        
        for i, sku_data in enumerate(skus, 1):
            if i % 10 == 0:
                print(f"   Progress: {i}/{len(skus)} SKUs processed...")
            
            # Get candidates from Layer 2 (if available)
            candidates = sku_data.get('layer2_candidates', [])
            
            # Classify
            result = self.classify_sku(sku_data, candidates)
            
            # Check if classification succeeded and meets threshold
            if result['L1'] and result['confidence'] >= self.confidence_threshold:
                accepted.append(result)
            else:
                # Pass to Layer 4 or human review
                sku_data['layer3_result'] = result
                rejected.append(sku_data)
        
        print(f"   ✅ Completed: {len(accepted)} accepted, {len(rejected)} rejected")
        
        return accepted, rejected
