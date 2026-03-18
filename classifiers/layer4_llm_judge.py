"""
Layer 4: LLM Judge (Quality Validation)
Validates Layer 3 classifications and provides feedback for rework
"""

import json
import re
import pandas as pd
from typing import Dict, List, Optional, Tuple
from config import settings, bb_rules, prompts


class LLMJudge:
    """
    LLM-based quality judge for validating classifications
    """
    
    def __init__(self):
        """
        Initialize the LLM judge
        """
        self.approval_threshold = settings.JUDGE_APPROVAL_THRESHOLD
        self.llm_provider = settings.LLM_PROVIDER
        self.temperature = settings.LLM_TEMPERATURE
        
        print(f"✅ Layer 4 (Judge) initializing...")
        print(f"   LLM Provider: {self.llm_provider}")
        print(f"   Approval threshold: {self.approval_threshold}")
        print(f"   Temperature: {self.temperature}")
        
        # Initialize LLM client (reuse same client as Layer 3)
        self._initialize_llm_client()
    
    def _initialize_llm_client(self):
        """
        Initialize the appropriate LLM client based on provider
        """
        if self.llm_provider == "azure_openai":
            if not all([settings.AZURE_OPENAI_ENDPOINT, 
                       settings.AZURE_OPENAI_API_KEY,
                       settings.AZURE_OPENAI_DEPLOYMENT]):
                print("   ⚠️  WARNING: Azure OpenAI credentials not complete")
                self.client = None
                return
            
            from openai import AzureOpenAI
            self.client = AzureOpenAI(
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION
            )
            self.model = settings.AZURE_OPENAI_DEPLOYMENT
            print(f"   ✅ Azure OpenAI client initialized (Judge)")
            
        elif self.llm_provider == "openai":
            if not settings.OPENAI_API_KEY:
                print("   ⚠️  WARNING: OPENAI_API_KEY not set")
                self.client = None
                return
            
            from openai import OpenAI
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = settings.OPENAI_MODEL
            print(f"   ✅ OpenAI client initialized (Judge)")
            
        elif self.llm_provider == "gemini":
            if not settings.GEMINI_API_KEY:
                print("   ⚠️  WARNING: GEMINI_API_KEY not set")
                self.client = None
                return
            
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.client = genai.GenerativeModel(settings.GEMINI_MODEL)
            self.model = settings.GEMINI_MODEL
            print(f"   ✅ Gemini client initialized (Judge)")
            
        else:
            print(f"   ❌ Unknown LLM provider: {self.llm_provider}")
            self.client = None
    
    def _format_judge_prompt(self, sku_data: Dict, layer3_result: Dict) -> str:
        """
        Format the judge prompt with SKU data and Layer 3 classification
        
        Args:
            sku_data: Original SKU data
            layer3_result: Layer 3 classification result
            
        Returns:
            Formatted judge prompt
        """
        # Helper function for safe string extraction
        def safe_get(field, max_len=None):
            value = sku_data.get(field, '')
            if value is None or value == '' or (isinstance(value, float) and pd.isna(value)):
                return 'N/A'
            value = str(value)
            if max_len and len(value) > max_len:
                return value[:max_len]
            return value
        
        # Format validation rules
        validation_rules_text = prompts.format_validation_rules(bb_rules.JUDGE_VALIDATION_RULES)
        
        # Fill judge prompt template
        prompt = prompts.ACTIVE_LLM_JUDGE_PROMPT.format(
            sku_id=safe_get('sku_id'),
            product_name=safe_get('sku_name'),
            product_group=safe_get('product_group'),
            brand=safe_get('brand'),
            description=safe_get('sku_description'),
            about_product=safe_get('ds_about_the_product', 300),
            features=safe_get('ds_features', 200),
            assigned_L1=layer3_result.get('L1', 'N/A'),
            assigned_L2=layer3_result.get('L2', 'N/A'),
            assigned_L3=layer3_result.get('L3', 'N/A'),
            evaluator_confidence=layer3_result.get('confidence', 0),
            evaluator_reasoning=layer3_result.get('reasoning', 'N/A'),
            matched_keywords=', '.join(layer3_result.get('matched_keywords', [])),
            validation_rules=validation_rules_text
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
            return None
        
        try:
            if self.llm_provider in ["azure_openai", "openai"]:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a quality assurance judge for BigBasket's taxonomy classification system. Respond only with valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature,
                    max_tokens=400
                )
                return response.choices[0].message.content
            
            elif self.llm_provider == "gemini":
                response = self.client.generate_content(
                    prompt,
                    generation_config={
                        'temperature': self.temperature,
                        'max_output_tokens': 400
                    }
                )
                return response.text
            
        except Exception as e:
            print(f"   ❌ Judge API error: {e}")
            return None
    
    def _parse_judge_response(self, response_text: str) -> Optional[Dict]:
        """
        Parse judge JSON response
        
        Args:
            response_text: Raw LLM response
            
        Returns:
            Parsed dictionary or None if parsing fails
        """
        if not response_text:
            return None
        
        try:
            # Extract JSON (handle markdown code blocks)
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    json_str = response_text
            
            # Parse JSON
            result = json.loads(json_str)
            
            # Validate required fields
            required_fields = ['decision', 'judge_score', 'feedback']
            for field in required_fields:
                if field not in result:
                    print(f"   ⚠️  Missing field in judge response: {field}")
                    return None
            
            return result
            
        except json.JSONDecodeError as e:
            print(f"   ❌ JSON parsing error: {e}")
            return None
    
    def evaluate(self, sku_data: Dict, layer3_result: Dict) -> Dict:
        """
        Evaluate a Layer 3 classification
        
        Args:
            sku_data: Original SKU data
            layer3_result: Layer 3 classification result
            
        Returns:
            Judge evaluation result
        """
        sku_id = sku_data.get('sku_id', 'unknown')
        
        # Format judge prompt
        prompt = self._format_judge_prompt(sku_data, layer3_result)
        
        # Call LLM
        response_text = self._call_llm(prompt)
        
        if not response_text:
            # API call failed - default to uncertain
            return {
                'sku_id': sku_id,
                'decision': 'UNCERTAIN',
                'judge_score': 0.5,
                'feedback': 'Judge API call failed',
                'evaluation': {
                    'accuracy_score': 0.5,
                    'rule_compliance_score': 0.5,
                    'reasoning_quality_score': 0.5,
                    'confidence_alignment_score': 0.5
                },
                'violated_rules': [],
                'suggested_improvements': '',
                'error': 'API call failed'
            }
        
        # Parse response
        parsed_result = self._parse_judge_response(response_text)
        
        if not parsed_result:
            # Parsing failed - default to uncertain
            return {
                'sku_id': sku_id,
                'decision': 'UNCERTAIN',
                'judge_score': 0.5,
                'feedback': 'Failed to parse judge response',
                'evaluation': {
                    'accuracy_score': 0.5,
                    'rule_compliance_score': 0.5,
                    'reasoning_quality_score': 0.5,
                    'confidence_alignment_score': 0.5
                },
                'violated_rules': [],
                'suggested_improvements': '',
                'error': 'Parsing failed',
                'raw_response': response_text[:200]
            }
        
        # Return judge evaluation
        return {
            'sku_id': sku_id,
            'decision': parsed_result['decision'],
            'judge_score': float(parsed_result['judge_score']),
            'feedback': parsed_result['feedback'],
            'evaluation': parsed_result.get('evaluation', {}),
            'violated_rules': parsed_result.get('violated_rules', []),
            'suggested_improvements': parsed_result.get('suggested_improvements', ''),
            'raw_response': response_text
        }
    
    def evaluate_batch(self, skus_with_layer3_results: List[Tuple]) -> Dict:
        """
        Evaluate a batch of Layer 3 classifications
        
        Args:
            skus_with_layer3_results: List of (sku_data, layer3_result) tuples
            
        Returns:
            Dictionary with approved, rejected, uncertain lists
        """
        approved = []
        rejected = []
        uncertain = []
        
        print(f"\n   Judging {len(skus_with_layer3_results)} Layer 3 classifications...")
        
        for i, (sku_data, layer3_result) in enumerate(skus_with_layer3_results, 1):
            if i % 10 == 0:
                print(f"   Progress: {i}/{len(skus_with_layer3_results)} judged...")
            
            # Evaluate
            judge_result = self.evaluate(sku_data, layer3_result)
            
            # Categorize based on decision
            result_combined = {
                **layer3_result,  # Layer 3 classification
                'judge_decision': judge_result['decision'],
                'judge_score': judge_result['judge_score'],
                'judge_feedback': judge_result['feedback'],
                'judge_evaluation': judge_result.get('evaluation', {}),
                'violated_rules': judge_result.get('violated_rules', [])
            }
            
            if judge_result['decision'] == 'APPROVE' and judge_result['judge_score'] >= self.approval_threshold:
                approved.append(result_combined)
            elif judge_result['decision'] == 'REJECT':
                # Add rework information
                result_combined['suggested_improvements'] = judge_result.get('suggested_improvements', '')
                rejected.append(result_combined)
            else:  # UNCERTAIN
                uncertain.append(result_combined)
        
        print(f"   ✅ Judging complete:")
        print(f"      APPROVED: {len(approved)}")
        print(f"      REJECTED: {len(rejected)} (need rework)")
        print(f"      UNCERTAIN: {len(uncertain)} (need human review)")
        
        return {
            'approved': approved,
            'rejected': rejected,
            'uncertain': uncertain
        }
