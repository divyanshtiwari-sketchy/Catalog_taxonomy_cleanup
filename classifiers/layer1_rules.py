"""
Layer 1: Rule-Based Classifier
Fast, deterministic classification using keyword matching and BigBasket custom rules
"""

import re
import pandas as pd
from typing import Dict, List, Tuple, Optional
from collections import Counter
from config import settings, bb_rules


class RuleBasedClassifier:
    """
    Rule-based classifier using keyword matching, brand rules, and product group rules
    """
    
    def __init__(self, taxonomy_df: pd.DataFrame):
        """
        Initialize the rule-based classifier
        
        Args:
            taxonomy_df: DataFrame with taxonomy master (L1, L2, L3 columns)
        """
        self.taxonomy_df = taxonomy_df
        self.taxonomy_index = self._build_taxonomy_index()
        self.confidence_threshold = settings.LAYER1_CONFIDENCE_THRESHOLD
        
        print(f"✅ Layer 1 initialized with {len(taxonomy_df)} taxonomy paths")
        print(f"   Confidence threshold: {self.confidence_threshold}")
    
    def _build_taxonomy_index(self) -> Dict[str, List[Dict]]:
        """
        Build an inverted index of keywords to taxonomy paths
        
        Returns:
            Dictionary mapping keywords to list of taxonomy path dictionaries
        """
        print("Building taxonomy keyword index...")
        
        keyword_index = {}
        
        for idx, row in self.taxonomy_df.iterrows():
            l1, l2, l3 = row['L1'], row['L2'], row['L3']
            
            # Extract keywords from taxonomy names
            keywords = self._extract_keywords(f"{l1} {l2} {l3}")
            
            # Store taxonomy path for each keyword
            for keyword in keywords:
                if keyword not in keyword_index:
                    keyword_index[keyword] = []
                
                keyword_index[keyword].append({
                    'L1': l1,
                    'L2': l2,
                    'L3': l3,
                    'path': f"{l1} > {l2} > {l3}"
                })
        
        print(f"   Indexed {len(keyword_index)} unique keywords")
        return keyword_index
    
    def _extract_keywords(self, text: str) -> List[str]:
        """
        Extract keywords from text
        
        Args:
            text: Input text
            
        Returns:
            List of keywords
        """
        if not text or pd.isna(text):
            return []
        
        # Convert to lowercase
        text = str(text).lower()
        
        # Remove special characters, keep alphanumeric and spaces
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        
        # Split into words
        words = text.split()
        
        # Filter out common stop words and short words
        stop_words = {'the', 'and', 'or', 'for', 'with', 'from', 'to', 'in', 'on', 'at', 'by'}
        keywords = [w for w in words if len(w) > 2 and w not in stop_words]
        
        return keywords
    
    def _combine_sku_text(self, sku_data: Dict) -> Tuple[str, Dict[str, float]]:
        """
        Combine SKU text from multiple fields with weights
        
        Args:
            sku_data: Dictionary with SKU information
            
        Returns:
            Tuple of (combined_text, field_contributions)
        """
        combined_parts = []
        field_contributions = {}
        
        # Get text from each field with its weight
        for field, weight in settings.FIELD_WEIGHTS.items():
            value = sku_data.get(field, '')
            
            if value and value != '' and not pd.isna(value):
                value = str(value).strip()
                
                # Add field text weighted by repeating it
                # Higher weight = more repetitions = more importance
                repetitions = int(weight)
                if repetitions > 0:
                    combined_parts.extend([value] * repetitions)
                
                # Track contribution
                field_contributions[field] = weight
        
        combined_text = ' '.join(combined_parts)
        return combined_text, field_contributions
    
    def _apply_brand_rule(self, sku_data: Dict) -> Optional[Dict]:
        """
        Apply brand → category mapping rule
        
        Args:
            sku_data: SKU data dictionary
            
        Returns:
            Brand rule dict if applicable, None otherwise
        """
        brand = sku_data.get('brand', '').strip()
        
        if not brand:
            return None
        
        # Check if brand exists in rules
        if brand in bb_rules.BRAND_CATEGORY_RULES:
            return bb_rules.BRAND_CATEGORY_RULES[brand]
        
        return None
    
    def _apply_product_group_rule(self, sku_data: Dict) -> Optional[Dict]:
        """
        Apply product group → category mapping rule
        
        Args:
            sku_data: SKU data dictionary
            
        Returns:
            Product group rule dict if applicable, None otherwise
        """
        product_group = sku_data.get('product_group', '').strip()
        
        if not product_group:
            return None
        
        # Check if product group exists in rules
        if product_group in bb_rules.PRODUCT_GROUP_RULES:
            return bb_rules.PRODUCT_GROUP_RULES[product_group]
        
        return None
    
    def _check_exclusions(self, sku_data: Dict, candidate_path: Dict) -> bool:
        """
        Check if a candidate path violates exclusion rules
        
        Args:
            sku_data: SKU data dictionary
            candidate_path: Candidate taxonomy path
            
        Returns:
            True if path should be excluded, False otherwise
        """
        # Combine SKU text for exclusion checking
        combined_text = f"{sku_data.get('sku_name', '')} {sku_data.get('description', '')} {sku_data.get('ds_about_the_product', '')}".lower()
        
        # Check each exclusion rule
        for keyword, exclusion in bb_rules.EXCLUSION_RULES.items():
            if keyword in combined_text:
                # Check L3 exclusions
                if 'exclude_L3' in exclusion:
                    if candidate_path['L3'] in exclusion['exclude_L3']:
                        return True  # Exclude this path
                
                # Check L2 exclusions
                if 'exclude_L2' in exclusion:
                    if candidate_path['L2'] in exclusion['exclude_L2']:
                        return True  # Exclude this path
        
        return False  # Don't exclude
    
    def _match_category_keywords(self, sku_text: str, l3_category: str) -> int:
        """
        Match category-specific keywords
        
        Args:
            sku_text: Combined SKU text
            l3_category: L3 category name
            
        Returns:
            Number of matched keywords
        """
        if l3_category not in bb_rules.CATEGORY_KEYWORDS:
            return 0
        
        sku_text_lower = sku_text.lower()
        keywords = bb_rules.CATEGORY_KEYWORDS[l3_category]
        
        matches = 0
        for keyword in keywords:
            if keyword.lower() in sku_text_lower:
                matches += 1
        
        return matches
    
    def _calculate_confidence(
        self, 
        sku_data: Dict,
        matched_keywords: List[str],
        total_taxonomy_keywords: int,
        field_contributions: Dict[str, float],
        brand_rule: Optional[Dict],
        product_group_rule: Optional[Dict],
        category_keyword_matches: int
    ) -> float:
        """
        Calculate confidence score for classification
        
        Args:
            sku_data: SKU data
            matched_keywords: List of matched keywords
            total_taxonomy_keywords: Total keywords in taxonomy path
            field_contributions: Which fields contributed
            brand_rule: Applied brand rule (if any)
            product_group_rule: Applied product group rule (if any)
            category_keyword_matches: Number of category-specific keyword matches
            
        Returns:
            Confidence score (0.0 to 1.0)
        """
        # Base score from keyword matching
        if total_taxonomy_keywords > 0:
            unique_matches = len(set(matched_keywords))
            base_score = (unique_matches / total_taxonomy_keywords) * 0.5  # Max 0.5 from keywords
        else:
            base_score = 0.0
        
        # Category keyword bonus
        category_bonus = min(category_keyword_matches * 0.1, 0.3)  # Max 0.3 from category keywords
        
        # Field weight average (higher if important fields contributed)
        if field_contributions:
            avg_weight = sum(field_contributions.values()) / len(field_contributions)
            field_bonus = min(avg_weight * 0.05, 0.15)  # Max 0.15
        else:
            field_bonus = 0.0
        
        # Brand rule boost
        brand_boost = brand_rule.get('confidence_boost', 0) if brand_rule else 0
        
        # Product group boost
        pg_boost = product_group_rule.get('confidence_boost', 0) if product_group_rule else 0
        
        # Confidence adjustments from bb_rules
        adjustments = 0
        
        # Check data completeness
        if not sku_data.get('description') or sku_data.get('description') == '':
            adjustments += bb_rules.CONFIDENCE_ADJUSTMENTS.get('missing_description', 0)
        
        if not sku_data.get('ds_features') or sku_data.get('ds_features') == '':
            adjustments += bb_rules.CONFIDENCE_ADJUSTMENTS.get('missing_features', 0)
        
        if not sku_data.get('ds_about_the_product') or sku_data.get('ds_about_the_product') == '':
            adjustments += bb_rules.CONFIDENCE_ADJUSTMENTS.get('missing_about_product', 0)
        
        # Check data richness
        if sku_data.get('brand'):
            adjustments += bb_rules.CONFIDENCE_ADJUSTMENTS.get('brand_present', 0)
        
        if sku_data.get('product_group'):
            adjustments += bb_rules.CONFIDENCE_ADJUSTMENTS.get('product_group_present', 0)
        
        if len(matched_keywords) > 3:
            adjustments += bb_rules.CONFIDENCE_ADJUSTMENTS.get('multiple_keywords_matched', 0)
        
        # Baby Care specific adjustments
        if sku_data.get('ds_nutritional_facts') and sku_data.get('ds_nutritional_facts') != '':
            adjustments += bb_rules.CONFIDENCE_ADJUSTMENTS.get('has_nutritional_facts', 0)
        
        if sku_data.get('ds_ingredients') or sku_data.get('ds_composition'):
            adjustments += bb_rules.CONFIDENCE_ADJUSTMENTS.get('has_ingredients', 0)
        
        # Calculate final confidence
        confidence = (
            base_score +
            category_bonus +
            field_bonus +
            brand_boost +
            pg_boost +
            adjustments
        )
        
        # Clamp to [0, 1]
        confidence = max(0.0, min(1.0, confidence))
        
        return confidence
    
    def classify_sku(self, sku_data: Dict) -> Dict:
        """
        Classify a single SKU using rule-based matching
        
        Args:
            sku_data: Dictionary with SKU information
            
        Returns:
            Classification result dictionary
        """
        sku_id = sku_data.get('sku_id', 'unknown')
        
        # NOTE: product_group is system-generated and unreliable (only 80% present, not reviewed)
        # We use it as a WEAK SIGNAL (hint) but verify with keyword matching
        
        # 1. Get product group as a hint (not definitive)
        product_group_hint = self._apply_product_group_rule(sku_data)
        
        # 2. Apply brand rule (strong signal)
        brand_rule = self._apply_brand_rule(sku_data)
        
        # 3. Combine SKU text (including product_group as weighted field)
        combined_text, field_contributions = self._combine_sku_text(sku_data)
        
        # 4. Extract keywords from SKU text
        sku_keywords = self._extract_keywords(combined_text)
        
        # 5. Find candidate taxonomy paths by keyword matching
        candidate_scores = Counter()
        matched_keywords_per_path = {}
        
        for keyword in sku_keywords:
            if keyword in self.taxonomy_index:
                for path_dict in self.taxonomy_index[keyword]:
                    path = path_dict['path']
                    candidate_scores[path] += 1
                    
                    if path not in matched_keywords_per_path:
                        matched_keywords_per_path[path] = []
                    matched_keywords_per_path[path].append(keyword)
        
        # 6. If brand rule exists, filter candidates to match brand L1/L2
        if brand_rule:
            filtered_scores = {}
            for path, score in candidate_scores.items():
                # Find path dict
                path_dict = None
                for kw in sku_keywords:
                    if kw in self.taxonomy_index:
                        for pd in self.taxonomy_index[kw]:
                            if pd['path'] == path:
                                path_dict = pd
                                break
                
                if path_dict:
                    # Check if path matches brand L1 and L2
                    if (path_dict['L1'] == brand_rule['L1'] and 
                        path_dict['L2'] == brand_rule['L2']):
                        filtered_scores[path] = score
            
            # Use filtered scores if any match brand rule
            if filtered_scores:
                candidate_scores = Counter(filtered_scores)
        
        # 6b. If product_group hint exists, boost matching paths
        # (but don't make it deterministic - verify with keywords)
        if product_group_hint and candidate_scores:
            pg_path = f"{product_group_hint['L1']} > {product_group_hint['L2']} > {product_group_hint['L3']}"
            # If the product_group path is in our candidates, boost its score
            if pg_path in candidate_scores:
                candidate_scores[pg_path] += 5  # Significant boost but not definitive
        
        # 7. Get top candidate
        if not candidate_scores:
            # No keyword matches, return low confidence
            return {
                'sku_id': sku_id,
                'L1': None,
                'L2': None,
                'L3': None,
                'confidence': 0.0,
                'classified_by': 'layer1_rules',
                'method': 'no_match',
                'matched_keywords': [],
                'applied_rules': []
            }
        
        # Get top candidate path
        top_path, top_score = candidate_scores.most_common(1)[0]
        
        # Find the full path dict
        top_path_dict = None
        for kw in sku_keywords:
            if kw in self.taxonomy_index:
                for pd in self.taxonomy_index[kw]:
                    if pd['path'] == top_path:
                        top_path_dict = pd
                        break
        
        if not top_path_dict:
            return {
                'sku_id': sku_id,
                'L1': None,
                'L2': None,
                'L3': None,
                'confidence': 0.0,
                'classified_by': 'layer1_rules',
                'method': 'no_valid_path',
                'matched_keywords': [],
                'applied_rules': []
            }
        
        # 8. Check exclusion rules
        if self._check_exclusions(sku_data, top_path_dict):
            # Path is excluded, return low confidence
            return {
                'sku_id': sku_id,
                'L1': None,
                'L2': None,
                'L3': None,
                'confidence': 0.0,
                'classified_by': 'layer1_rules',
                'method': 'excluded',
                'matched_keywords': matched_keywords_per_path.get(top_path, []),
                'applied_rules': ['exclusion_rule_violated']
            }
        
        # 9. Match category-specific keywords
        category_keyword_matches = self._match_category_keywords(combined_text, top_path_dict['L3'])
        
        # 10. Calculate confidence
        matched_keywords = matched_keywords_per_path.get(top_path, [])
        total_taxonomy_keywords = len(self._extract_keywords(top_path))
        
        confidence = self._calculate_confidence(
            sku_data=sku_data,
            matched_keywords=matched_keywords,
            total_taxonomy_keywords=total_taxonomy_keywords,
            field_contributions=field_contributions,
            brand_rule=brand_rule,
            product_group_rule=None,  # Already handled above
            category_keyword_matches=category_keyword_matches
        )
        
        # 11. Collect applied rules
        applied_rules = []
        if brand_rule:
            applied_rules.append(f"brand: {sku_data.get('brand')}")
        if category_keyword_matches > 0:
            applied_rules.append(f"category_keywords: {category_keyword_matches} matches")
        if product_group_hint:
            # Check if final classification matches product_group hint
            if (top_path_dict['L1'] == product_group_hint['L1'] and
                top_path_dict['L2'] == product_group_hint['L2'] and
                top_path_dict['L3'] == product_group_hint['L3']):
                applied_rules.append(f"product_group_hint: {sku_data.get('product_group')} (matched)")
                confidence = min(1.0, confidence + 0.15)  # Boost if keyword matching agrees with hint
            else:
                applied_rules.append(f"product_group_hint: {sku_data.get('product_group')} (ignored - keywords suggest different category)")
        
        # 12. Return classification result
        return {
            'sku_id': sku_id,
            'L1': top_path_dict['L1'],
            'L2': top_path_dict['L2'],
            'L3': top_path_dict['L3'],
            'confidence': confidence,
            'classified_by': 'layer1_rules',
            'method': 'keyword_matching',
            'matched_keywords': list(set(matched_keywords)),
            'applied_rules': applied_rules,
            'category_keyword_matches': category_keyword_matches
        }
    
    def classify_batch(self, skus: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """
        Classify a batch of SKUs
        
        Args:
            skus: List of SKU data dictionaries
            
        Returns:
            Tuple of (accepted_classifications, rejected_skus)
        """
        accepted = []
        rejected = []
        
        for sku_data in skus:
            result = self.classify_sku(sku_data)
            
            # Check if confidence meets threshold
            if result['confidence'] >= self.confidence_threshold:
                accepted.append(result)
            else:
                # Pass to next layer with classification attempt
                sku_data['layer1_result'] = result
                rejected.append(sku_data)
        
        return accepted, rejected
