"""
LLM prompts for Layer 3 (Evaluator) and Layer 4 (Judge)
Modify these prompts to experiment with different classification strategies
"""

# ============================================================================
# LAYER 3: LLM EVALUATOR PROMPT (Baby Care Specific)
# ============================================================================

LLM_EVALUATOR_PROMPT_TEMPLATE = """You are a product categorization expert for BigBasket, specializing in Baby Care products.

**TASK**: Classify the following baby care product into the most appropriate taxonomy category.

**PRODUCT INFORMATION**:
- SKU ID: {sku_id}
- Product Name: {product_name}
- Product Group: {product_group}
- Brand: {brand}
- Description: {description}

**DETAILED PRODUCT INFORMATION** (from data sections):
- About the Product: {about_product}
- Features: {features}
- Benefits: {benefits}
- Composition/Ingredients: {composition}
- Specifications: {specification}
- How to Use: {how_to_use}
- Nutritional Facts: {nutritional_facts}

**TOP 5 CANDIDATE CATEGORIES** (ranked by similarity from embedding search):
{candidate_categories}

**BIGBASKET CUSTOM RULES** (must follow):
{bb_rules}

**BABY CARE CLASSIFICATION GUIDELINES**:
1. **Diapers vs Wipes**: 
   - Diapers: Look for "absorb", "dry", "magic gel", "wetness indicator", sizes (S/M/L/XL)
   - Wipes: Look for "wet", "tissue", "clean", "wipes"

2. **Infant Formula vs Baby Food**:
   - Formula: Contains "protein", "DHA", "vitamins", age stages (0-6m, 6-12m, 12-18m)
   - Baby Food: Porridge, cerelac, sprouted grains, organic

3. **Baby Bath Products**:
   - Oil: "massage oil", "almond oil", liquid for massage
   - Lotion: "moisture", "soft skin", body lotion
   - Powder: "talc", "prickly heat"
   - Shampoo/Soap: For cleaning/washing

4. **Maternity vs Baby**:
   - Maternity: "pregnancy", "lactation", "mother's health"
   - Baby: For infant/toddler use

**INSTRUCTIONS**:
1. Carefully analyze ALL product information provided (especially data sections)
2. Consider the candidate categories suggested by the similarity search
3. Apply BigBasket custom rules (brand mappings, product group, exclusions)
4. Pay special attention to:
   - Age specifications (newborn, 0-6m, 6-12m, toddler)
   - Product type indicators (diaper size, formula stage, organic)
   - Ingredients/composition for baby food/formula
   - Usage instructions for bath products
5. Select the BEST matching category from the candidates
6. Provide your confidence score (0.0 to 1.0) based on:
   - Strength of keyword matches
   - Alignment with brand/product group rules
   - Clarity of product description and data sections
   - Hierarchical consistency (L1→L2→L3)

**OUTPUT FORMAT** (respond ONLY with valid JSON, no markdown):
{{
  "selected_category_number": <1-5 or "none" if no candidate fits>,
  "L1": "<Level 1 category>",
  "L2": "<Level 2 category>",
  "L3": "<Level 3 category>",
  "confidence": <0.0 to 1.0>,
  "reasoning": "<Brief explanation (2-3 sentences) of why this category is the best fit. Mention specific features/keywords that led to this decision.>",
  "matched_keywords": ["<keyword1>", "<keyword2>", "<keyword3>"],
  "applied_rules": ["<rule1 if any>", "<rule2 if any>"]
}}

**IMPORTANT**:
- DO NOT invent new categories not present in the candidates
- If truly ambiguous, set confidence below 0.7 and explain why
- Consider the Indian baby care market context (local brands, regional preferences)
- Prioritize categories with higher similarity scores unless rules dictate otherwise
- For combo packs (multiple products), choose the primary product category
"""

# ⭐ Variation 1: More concise prompt (faster, lower cost)
LLM_EVALUATOR_PROMPT_CONCISE = """Classify this BigBasket baby care product.

Product: {product_name} | Brand: {brand}
Description: {description}
About: {about_product}
Features: {features}

Top 5 categories:
{candidate_categories}

Rules: {bb_rules}

Baby Care Guidelines:
- Diapers: "absorb", sizes, "magic gel"
- Formula: "protein", "DHA", age stages
- Bath: oil/lotion/powder/shampoo

Return JSON only: {{"L1": "...", "L2": "...", "L3": "...", "confidence": 0.0-1.0, "reasoning": "...", "matched_keywords": [...]}}
"""

# ⭐ Variation 2: Chain-of-thought prompt (more detailed reasoning)
LLM_EVALUATOR_PROMPT_COT = """You are classifying a baby care product. Think step-by-step.

**Product**: {product_name}
**Brand**: {brand}
**Description**: {description}
**Features**: {features}
**About**: {about_product}

**Step 1**: What type of baby care product is this?
(Analyze the product name, brand, and description to determine if it's a diaper, baby food, bath product, feeding accessory, or maternity item)

**Step 2**: What are the key distinguishing features?
(Look for age specifications, ingredients, usage instructions, product format)

**Step 3**: Which of these 5 categories fits best?
{candidate_categories}

**Step 4**: Apply BigBasket rules:
{bb_rules}

**Step 5**: Final decision with confidence score.
(Consider: Does the category match the product type? Are there any exclusion rules violated? Is the hierarchy correct?)

Output JSON: {{"L1": "...", "L2": "...", "L3": "...", "confidence": 0.0-1.0, "reasoning": "...", "thinking_steps": "...", "matched_keywords": [...]}}
"""

# ⭐ Choose which prompt version to use
ACTIVE_LLM_EVALUATOR_PROMPT = LLM_EVALUATOR_PROMPT_TEMPLATE  # Change this to experiment


# ============================================================================
# LAYER 4: LLM JUDGE PROMPT (Baby Care Specific)
# ============================================================================

LLM_JUDGE_PROMPT_TEMPLATE = """You are a quality assurance judge for BigBasket's Baby Care product taxonomy classification system.

**YOUR TASK**: Evaluate the quality of the classification made by the LLM Evaluator and decide if it should be accepted or requires rework.

**ORIGINAL PRODUCT INFORMATION**:
- SKU ID: {sku_id}
- Product Name: {product_name}
- Product Group: {product_group}
- Brand: {brand}
- Description: {description}
- About the Product: {about_product}
- Features: {features}

**LLM EVALUATOR'S CLASSIFICATION**:
- L1: {assigned_L1}
- L2: {assigned_L2}
- L3: {assigned_L3}
- Confidence: {evaluator_confidence}
- Reasoning: {evaluator_reasoning}
- Matched Keywords: {matched_keywords}

**VALIDATION CHECKS** (from BB rules):
{validation_rules}

**YOUR EVALUATION CRITERIA**:
1. **Accuracy (40%)**: Does the classification logically fit the product?
   - Is this the right L3 category for a baby care product with these features?
   - Does the brand typically belong to this category?
   - Do the product features match the category characteristics?

2. **Rule Compliance (30%)**: Are BigBasket rules followed correctly?
   - Brand → category mapping respected?
   - Product group alignment correct?
   - No exclusion rules violated?
   - Hierarchy (L1→L2→L3) is valid?

3. **Reasoning Quality (20%)**: Is the evaluator's reasoning sound and complete?
   - Did they consider the data sections (features, about, composition)?
   - Did they mention specific keywords or features that led to the decision?
   - Is the explanation logical and well-justified?

4. **Confidence Alignment (10%)**: Does the confidence score match the reasoning?
   - High confidence (>0.85) should have strong, clear matches
   - Medium confidence (0.70-0.85) should acknowledge some ambiguity
   - Low confidence (<0.70) should explain what's unclear

**BABY CARE SPECIFIC CHECKS**:
- Age appropriateness: Does the product age match the category? (e.g., "12+ months" formula)
- Safety: For food/formula, are ingredients appropriate?
- Product type consistency: Diaper classified as diaper, not wipes?
- Maternity vs Baby distinction: Clear separation?

**OUTPUT FORMAT** (respond ONLY with valid JSON, no markdown):
{{
  "decision": "<APPROVE | REJECT | UNCERTAIN>",
  "judge_score": <0.0 to 1.0>,
  "evaluation": {{
    "accuracy_score": <0.0 to 1.0>,
    "rule_compliance_score": <0.0 to 1.0>,
    "reasoning_quality_score": <0.0 to 1.0>,
    "confidence_alignment_score": <0.0 to 1.0>
  }},
  "feedback": "<If REJECT: specific feedback for rework. If APPROVE: validation notes. If UNCERTAIN: why ambiguous>",
  "violated_rules": ["<rule_id1>", "<rule_id2>", ...],
  "suggested_improvements": "<If REJECT: what should the evaluator reconsider? Be specific.>"
}}

**DECISION GUIDELINES**:
- **APPROVE**: All scores > 0.7 AND no critical rule violations → Accept classification
- **REJECT**: Any score < 0.5 OR critical rule violated → Send back to Layer 3 for rework
- **UNCERTAIN**: Borderline case (scores between 0.5-0.7) → Send to human review

**IMPORTANT**:
- Be strict but fair in your evaluation
- Focus on factual correctness, not stylistic preferences
- If rejecting, provide actionable feedback for improvement
- Consider the Indian baby care market context
- For combo packs, verify the primary product was correctly identified
"""

# ⭐ Variation 1: Concise judge prompt (faster)
LLM_JUDGE_PROMPT_CONCISE = """Evaluate this baby care product classification quality.

Product: {product_name} ({description})
Brand: {brand}
Classification: L1={assigned_L1}, L2={assigned_L2}, L3={assigned_L3}
Evaluator confidence: {evaluator_confidence}
Reasoning: {evaluator_reasoning}

Check:
1. Does classification fit product type?
2. Brand rule followed? ({brand})
3. Product group aligned? ({product_group})
4. Any exclusions violated?
5. Reasoning sound?

Judge decision: APPROVE / REJECT / UNCERTAIN
Judge score: 0.0-1.0
Feedback: <brief feedback>

Return JSON: {{"decision": "...", "judge_score": 0.0-1.0, "feedback": "...", "violated_rules": []}}
"""

# ⭐ Variation 2: Strict rule-based judge
LLM_JUDGE_PROMPT_STRICT = """You are a strict quality judge. Reject classification if ANY of these fail:

1. Brand rule check: {brand} → Expected category?
   Actual: {assigned_L1} > {assigned_L2} > {assigned_L3}

2. Product group check: {product_group} → Matches {assigned_L3}?

3. Exclusion rules: Any violated keywords?

4. Keyword presence: L3 keywords "{assigned_L3}" in product?
   Product: {product_name}
   Features: {features}

5. Confidence justification: {evaluator_confidence} score justified by {evaluator_reasoning}?

6. Hierarchy validity: {assigned_L1} > {assigned_L2} > {assigned_L3} exists in taxonomy?

7. Baby Care specific:
   - Age match (if mentioned)?
   - Ingredients appropriate (for food/formula)?
   - Product type correct (diaper/wipes/formula/food/bath)?

Decision: APPROVE / REJECT
Feedback: <specific violation or "All checks passed">

Return JSON: {{"decision": "...", "judge_score": 0.0-1.0, "feedback": "...", "violated_rules": [...]}}
"""

# ⭐ Choose which judge prompt version to use
ACTIVE_LLM_JUDGE_PROMPT = LLM_JUDGE_PROMPT_TEMPLATE  # Change this to experiment


# ============================================================================
# LAYER 3 REWORK PROMPT (with Judge Feedback)
# ============================================================================

LLM_REWORK_PROMPT_TEMPLATE = """You are re-classifying a baby care product that was REJECTED by the quality judge.

**ORIGINAL PRODUCT INFORMATION**:
- SKU ID: {sku_id}
- Product Name: {product_name}
- Brand: {brand}
- Description: {description}
- About the Product: {about_product}
- Features: {features}
- Composition: {composition}
- Product Group: {product_group}

**YOUR PREVIOUS CLASSIFICATION** (REJECTED):
- L1: {previous_L1}
- L2: {previous_L2}
- L3: {previous_L3}
- Your reasoning: {previous_reasoning}
- Your matched keywords: {previous_keywords}

**JUDGE'S FEEDBACK** (why rejected):
{judge_feedback}

**JUDGE'S SUGGESTED IMPROVEMENTS**:
{suggested_improvements}

**VIOLATED RULES**:
{violated_rules}

**TOP 5 CANDIDATE CATEGORIES** (same as before):
{candidate_categories}

**INSTRUCTIONS FOR REWORK**:
1. Carefully read the judge's feedback and understand what went wrong
2. Review the violated rules and ensure you don't repeat the same mistake
3. Look at the product information again with fresh eyes:
   - Did you miss important keywords in features or about_product?
   - Did you ignore the product_group hint?
   - Did you violate brand → category mapping?
   - Did you confuse similar categories (e.g., diapers vs wipes, formula vs food)?
4. Reconsider the candidate categories with the feedback in mind
5. If needed, choose a DIFFERENT candidate category than before
6. Ensure all BigBasket rules are followed this time
7. Provide a stronger, more detailed reasoning that addresses the judge's concerns

**BABY CARE SPECIFIC CONSIDERATIONS**:
- Age specifications (newborn, 0-6m, 6-12m, 12-18m, toddler)
- Product format (powder, liquid, gel, pants, tape)
- Ingredients (for food/formula classification)
- Usage context (bath time, feeding time, sleep time)
- Brand reputation (Pampers=Diapers, Lactogen=Formula, Johnson's=Bath)

**OUTPUT FORMAT** (respond ONLY with valid JSON, no markdown):
{{
  "selected_category_number": <1-5>,
  "L1": "<Level 1 category>",
  "L2": "<Level 2 category>",
  "L3": "<Level 3 category>",
  "confidence": <0.0 to 1.0>,
  "reasoning": "<Improved reasoning addressing judge's feedback. Explain what you changed and why.>",
  "changes_made": "<What changed from previous classification? Why is this better?>",
  "rule_compliance_notes": "<How you ensured rules are followed this time>",
  "matched_keywords": ["<keyword1>", "<keyword2>", "<keyword3>"]
}}

**REMEMBER**:
- Learn from the judge's feedback
- Don't just repeat the same classification
- If the judge said brand rule was violated, check brand mappings carefully
- If the judge said product group doesn't match, align with product_group field
- Provide detailed reasoning showing you understood the feedback
"""

# ⭐ Choose rework prompt
ACTIVE_LLM_REWORK_PROMPT = LLM_REWORK_PROMPT_TEMPLATE


# ============================================================================
# HELPER FUNCTIONS FOR PROMPT FORMATTING
# ============================================================================

def format_candidate_categories(candidates):
    """
    Format candidate categories for prompt inclusion
    
    Args:
        candidates: List of (L1, L2, L3, similarity_score) tuples
        
    Returns:
        Formatted string for prompt
    """
    if not candidates:
        return "No candidates available"
    
    formatted = []
    for i, (l1, l2, l3, score) in enumerate(candidates, 1):
        formatted.append(f"{i}. L1: {l1}, L2: {l2}, L3: {l3} (similarity: {score:.2f})")
    
    return "\n".join(formatted)


def format_bb_rules_summary(sku_data, bb_rules_module):
    """
    Format relevant BB rules for prompt inclusion
    
    Args:
        sku_data: SKU data dictionary
        bb_rules_module: The bb_rules module
        
    Returns:
        Formatted string of relevant rules
    """
    rules_summary = []
    
    # Check brand rules
    brand = sku_data.get('brand', '').strip()
    if brand and brand in bb_rules_module.BRAND_CATEGORY_RULES:
        brand_rule = bb_rules_module.BRAND_CATEGORY_RULES[brand]
        rules_summary.append(
            f"- Brand '{brand}' typically belongs to: {brand_rule['L1']} > {brand_rule['L2']}"
        )
    
    # Check product group rules
    product_group = sku_data.get('product_group', '').strip()
    if product_group and product_group in bb_rules_module.PRODUCT_GROUP_RULES:
        pg_rule = bb_rules_module.PRODUCT_GROUP_RULES[product_group]
        rules_summary.append(
            f"- Product group '{product_group}' maps to: {pg_rule['L1']} > {pg_rule['L2']} > {pg_rule['L3']}"
        )
    
    # Check exclusion rules
    text = f"{sku_data.get('sku_name', '')} {sku_data.get('description', '')} {sku_data.get('ds_about_the_product', '')}".lower()
    for keyword, exclusion in bb_rules_module.EXCLUSION_RULES.items():
        if keyword in text:
            if 'exclude_L3' in exclusion:
                rules_summary.append(
                    f"- Keyword '{keyword}' found: EXCLUDE categories {', '.join(exclusion['exclude_L3'])}"
                )
            if 'exclude_L2' in exclusion:
                rules_summary.append(
                    f"- Keyword '{keyword}' found: EXCLUDE L2 categories {', '.join(exclusion['exclude_L2'])}"
                )
    
    if not rules_summary:
        return "No specific brand or product group rules apply to this product."
    
    return "\n".join(rules_summary)


def format_validation_rules(validation_rules):
    """
    Format validation rules for judge prompt
    
    Args:
        validation_rules: List of validation rule dictionaries
        
    Returns:
        Formatted string
    """
    formatted = []
    for rule in validation_rules:
        formatted.append(
            f"- {rule['rule_id']}: {rule['description']} (Severity: {rule['severity']})"
        )
    
    return "\n".join(formatted)
