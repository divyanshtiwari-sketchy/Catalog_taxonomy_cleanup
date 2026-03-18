# Configuration Files Summary

**Date:** March 17, 2026  
**Status:** ✅ Complete and Tested  
**Files Created:** `config/bb_rules.py`, `config/prompts.py`, `.env.template`

---

## Overview

The configuration system has been completed with Baby Care specific rules, LLM prompts, and field weights. All configuration is externalized for easy tuning and experimentation.

---

## Files Created

### 1. `config/bb_rules.py` ✅

BigBasket custom rules for Baby Care classification

**Components:**

#### A. Brand → Category Mappings (21 brands)

Maps well-known baby care brands to their typical categories.

**Examples:**
```python
"Pampers" → Baby Care > Diapers & Wipes (boost: +0.4)
"Johnson's Baby" → Baby Care > Baby Bath & Hygiene (boost: +0.3)
"Lactogen" → Baby Care > Baby Food & Formula > Infant Formula (boost: +0.4)
"Horlicks Mother's Plus" → Baby Care > Mothers & Maternity (boost: +0.4)
```

**Brands Covered:**
- **Diapers:** Pampers, Huggies, MamyPoko, Libero, Bella, Super Cute's, Little's
- **Bath & Hygiene:** Johnson's Baby, Himalaya Baby, Chicco, Mamaearth
- **Food & Formula:** Nestle, Lactogen, Cerelac, Happa
- **Feeding:** Princy
- **Maternity:** Horlicks Mother's, Horlicks Mother's Plus

#### B. Product Group → Category Mappings (24 groups)

Maps product group codes to exact L1/L2/L3 categories.

**Examples:**
```python
"diapers" → Baby Care > Diapers & Wipes > Diapers (boost: +0.5)
"baby-wipes" → Baby Care > Diapers & Wipes > Baby Wipes (boost: +0.5)
"infant-formula" → Baby Care > Baby Food & Formula > Infant Formula (boost: +0.5)
"baby_body_lotion" → Baby Care > Baby Bath & Hygiene > Baby Creams & Lotions (boost: +0.5)
```

**Groups Covered:**
- Diaper types: diapers, small_diapers, medium_diapers, pant_style_diapers, taped_diapers
- Bath products: baby-bath, baby-creams-lotions, baby-oil-shampoo, baby-powder
- Food products: infant-formula, baby-food, organic-baby-food
- Formula stages: stage_3, regular_popular_infant_formula
- Maternity: maternity-health-supplements

#### C. Exclusion Rules (18 keywords)

Prevents misclassification by excluding incompatible categories.

**Examples:**
```python
"wipes" → EXCLUDE: Diapers, Nappies & Rash Cream
"formula" → EXCLUDE: Baby Food, Organic Baby Food
"toothpaste" → EXCLUDE: Baby Bath, Baby Creams & Lotions
"oil" → EXCLUDE: Baby Creams & Lotions, Baby Powder
"pregnancy" → EXCLUDE L2: Baby Food & Formula, Baby Bath & Hygiene, Diapers & Wipes
```

**Key Exclusions:**
- Diaper vs Wipes distinction
- Formula vs Food separation
- Oil vs Lotion vs Powder differentiation
- Maternity vs Baby product separation

#### D. Special Case Rules (6 rules)

Handles edge cases and special product types.

**Examples:**
```python
organic_baby_products: If "organic" in description → Priority: Organic Baby Food (+0.2)
toddler_formula: If "12 months" or "stage 3" → Infant Formula, tag: toddler_stage
newborn_specific: If "newborn" or "0-3 months" → tag: newborn
combo_pack: If "combo" or "multipack" → tag: combo_pack, penalty: -0.05
lactose_free: If "lactose free" → Priority: Lactose Free Baby Food & Formula (+0.3)
```

#### E. Category Keywords (11 categories)

Keyword sets for each major L3 category.

**Examples:**
```python
"Diapers": ["diaper", "absorb", "dry", "wetness", "magic gel", "baby dry"]
"Infant Formula": ["formula", "lactogen", "protein", "stage 1", "0-6 months"]
"Baby Creams & Lotions": ["lotion", "cream", "moisture", "soft skin"]
```

#### F. Judge Validation Rules (8 rules)

Rules checked by the LLM Judge in Layer 4.

**Rules:**
1. Brand consistency (medium severity)
2. Product group alignment (high severity)
3. Keyword presence (high severity)
4. Exclusion compliance (high severity)
5. Hierarchical validity (critical severity)
6. Age appropriateness (medium severity)
7. Nutritional info check (medium severity)
8. Ingredient safety (low severity)

---

### 2. `config/prompts.py` ✅

LLM prompts for classification and validation

**Components:**

#### A. Layer 3: LLM Evaluator Prompts (3 variations)

**Main Template** (3,208 characters):
- Detailed Baby Care classification guidelines
- Distinguishes: Diapers vs Wipes, Formula vs Food, Bath products
- Uses all data sections (about, features, benefits, composition, etc.)
- Requires JSON output with confidence, reasoning, matched keywords

**Variations:**
- **Concise:** Faster, cheaper (~800 chars)
- **Chain-of-Thought (CoT):** More detailed reasoning (~1,200 chars)

**Key Features:**
- Baby Care specific examples (age ranges, product types)
- Data section utilization (features, composition, nutritional facts)
- Indian market context
- Clear output format requirements

#### B. Layer 4: LLM Judge Prompts (3 variations)

**Main Template** (3,305 characters):
- Evaluates classification quality across 4 dimensions:
  - Accuracy (40% weight)
  - Rule Compliance (30% weight)
  - Reasoning Quality (20% weight)
  - Confidence Alignment (10% weight)
- Baby Care specific checks (age, safety, product type)
- Decision: APPROVE / REJECT / UNCERTAIN

**Variations:**
- **Concise:** Faster validation (~600 chars)
- **Strict:** Rule-based rejection criteria (~900 chars)

**Key Features:**
- Weighted scoring system
- Baby Care safety checks
- Actionable feedback for rework
- Clear decision guidelines

#### C. Layer 3: Rework Prompt (2,689 characters)

Used when Judge REJECTS a classification.

**Features:**
- Shows previous (rejected) classification
- Includes judge's feedback and violated rules
- Guides evaluator to fix specific issues
- Requires explanation of changes made

#### D. Helper Functions

**`format_candidate_categories()`**
- Formats top 5 candidate categories for prompts
- Shows L1/L2/L3 with similarity scores

**`format_bb_rules_summary()`**
- Extracts relevant BB rules for a specific SKU
- Checks brand, product group, and exclusions
- Returns formatted summary for prompt inclusion

**`format_validation_rules()`**
- Formats validation rules for judge prompt
- Shows rule ID, description, and severity

---

### 3. `config/settings.py` (Updated)

Main configuration with all thresholds and paths.

**Key Settings:**

```python
# Processing
NUM_SKUS_TO_PROCESS = 100  # Test batch size

# Thresholds
LAYER1_CONFIDENCE_THRESHOLD = 0.85
LAYER2_CONFIDENCE_THRESHOLD = 0.75
LAYER3_CONFIDENCE_THRESHOLD = 0.70
JUDGE_APPROVAL_THRESHOLD = 0.80

# Files
TAXONOMY_FILE = "Input files/Taxonomy_new_17Mar.csv"
INCOMING_SKUS_FILE = "Input files/Baby_care_SKUs_parsed.csv"

# Field Weights (for Layer 1)
FIELD_WEIGHTS = {
    'sku_name': 3.0,
    'product_group': 2.5,
    'ds_about_the_product': 2.0,
    'ds_features': 1.8,
    'ds_benefits': 1.5,
    # ... more
}

# Data Sections Used
USE_DATA_SECTIONS_FOR_CLASSIFICATION = [
    'ds_about_the_product',
    'ds_features',
    'ds_benefits',
    'ds_composition',
    'ds_ingredients',
    'ds_specification',
    'ds_nutritional_facts',
    'ds_how_to_use'
]
```

---

### 4. `.env.template` ✅

Template for environment variables (API keys).

```bash
# OpenAI API Key (for GPT-4)
OPENAI_API_KEY=your-openai-api-key-here

# Google Gemini API Key (for Gemini Pro)
GEMINI_API_KEY=your-gemini-api-key-here
```

**Usage:**
1. Copy `.env.template` to `.env`
2. Fill in actual API keys
3. `.env` is git-ignored for security

---

## Configuration Statistics

| Component | Count | Details |
|-----------|-------|---------|
| **Brand Rules** | 21 | Pampers, Johnson's Baby, Nestle, etc. |
| **Product Group Rules** | 24 | diapers, baby-wipes, infant-formula, etc. |
| **Exclusion Rules** | 18 | wipes, formula, toothpaste, oil, etc. |
| **Special Cases** | 6 | organic, toddler, newborn, combo, lactose-free |
| **Category Keywords** | 11 | Diapers, Formula, Wipes, Lotions, etc. |
| **Judge Validation Rules** | 8 | brand, product_group, keywords, hierarchy, etc. |
| **Prompt Variations** | 6 | 3 evaluator + 3 judge |
| **Field Weights** | 12 | sku_name, product_group, data sections |
| **Data Sections Used** | 8 | about, features, benefits, composition, etc. |

---

## Baby Care Specific Features

### 1. Age-Based Classification

**Infant Formula Stages:**
- Stage 1 (0-6 months)
- Stage 2 (6-12 months)
- Stage 3 (12-18 months)
- Follow-up formula

**Detection:**
- Keywords: "0-6 months", "stage 1", "newborn"
- Data sections: `ds_about_the_product`, `ds_feeding_instructions`

### 2. Product Type Disambiguation

**Diapers vs Wipes:**
- Diapers: "absorb", "dry", "magic gel", size indicators
- Wipes: "wet", "tissue", "clean"
- Exclusion: If "wipes" → NOT Diapers

**Formula vs Baby Food:**
- Formula: "protein", "DHA", "lactogen", stages
- Baby Food: "cerelac", "porridge", "sprouted", "ragi"
- Exclusion: If "formula" → NOT Baby Food

**Oil vs Lotion vs Powder:**
- Oil: "massage oil", liquid consistency
- Lotion: "moisture", "body lotion"
- Powder: "talc", "prickly heat"
- Exclusions prevent cross-classification

### 3. Brand Strength Signals

**Strong Brand Indicators:**
- Pampers → 95% Diapers (boost: +0.4)
- Lactogen → 95% Infant Formula (boost: +0.4)
- Horlicks Mother's → 95% Maternity Supplements (boost: +0.4)

**Moderate Brand Indicators:**
- Johnson's Baby → Baby Bath & Hygiene (boost: +0.3)
- Nestle → Baby Food & Formula (boost: +0.3)

### 4. Safety & Compliance Checks

**Judge validates:**
- Age appropriateness (formula stage matches product)
- Ingredient safety (for food/formula)
- Nutritional info presence (should have `ds_nutritional_facts`)
- Usage instructions clarity (for baby products)

---

## Prompt Design Philosophy

### Evaluator Prompt (Layer 3)

**Goals:**
1. Provide rich context (all data sections)
2. Give clear Baby Care guidelines
3. Leverage candidate categories from Layer 2
4. Apply BB rules strictly
5. Require detailed reasoning

**Structure:**
1. Product information (core + data sections)
2. Top 5 candidates (with similarity scores)
3. BB custom rules (brand, product group, exclusions)
4. Baby Care specific guidelines
5. Output format (JSON schema)

**Baby Care Specifics:**
- Age range detection
- Product type disambiguation
- Ingredient analysis
- Brand context

### Judge Prompt (Layer 4)

**Goals:**
1. Validate classification accuracy
2. Check rule compliance
3. Assess reasoning quality
4. Ensure confidence alignment

**Weighted Scoring:**
- Accuracy: 40% (most important)
- Rule Compliance: 30% (prevent violations)
- Reasoning Quality: 20% (ensure explainability)
- Confidence Alignment: 10% (consistency check)

**Decision Logic:**
- APPROVE: All scores > 0.7, no critical violations
- REJECT: Any score < 0.5 OR critical rule violated
- UNCERTAIN: Borderline (0.5-0.7), needs human review

---

## How Rules Are Applied

### Layer 1: Rule-Based Classifier

1. **Extract Text:**
   ```python
   combined_text = (
       sku_name * 3.0 +
       product_group * 2.5 +
       ds_about_the_product * 2.0 +
       ds_features * 1.8 +
       # ... more weighted fields
   )
   ```

2. **Match Keywords:**
   - Check CATEGORY_KEYWORDS for each L3
   - Count matches, weight by field importance

3. **Apply Brand Boost:**
   - If brand in BRAND_CATEGORY_RULES → +0.3 to +0.4

4. **Apply Product Group Boost:**
   - If product_group in PRODUCT_GROUP_RULES → +0.5

5. **Check Exclusions:**
   - If keyword in EXCLUSION_RULES → Filter out excluded L3s

6. **Calculate Confidence:**
   ```python
   confidence = (
       base_score +
       brand_boost +
       product_group_boost +
       special_case_adjustments
   )
   ```

### Layer 3: LLM Evaluator

1. **Receive Top 5 Candidates** (from Layer 2 embeddings)

2. **Get BB Rules Summary:**
   - Brand rule (if applicable)
   - Product group rule (if applicable)
   - Relevant exclusions

3. **Prompt Construction:**
   - Fill template with SKU data
   - Include all 8 data sections
   - Add formatted candidates
   - Add BB rules summary

4. **LLM Processing:**
   - Analyze product holistically
   - Compare against candidates
   - Apply BB rules
   - Choose best match
   - Generate reasoning

### Layer 4: LLM Judge

1. **Receive Classification** from Layer 3

2. **Validate Against Rules:**
   - Check JUDGE_VALIDATION_RULES (8 rules)
   - Verify brand consistency
   - Verify product group alignment
   - Check exclusion compliance
   - Validate hierarchy

3. **Score 4 Dimensions:**
   - Accuracy (40%)
   - Rule Compliance (30%)
   - Reasoning Quality (20%)
   - Confidence Alignment (10%)

4. **Make Decision:**
   - Calculate weighted judge_score
   - Apply decision thresholds
   - Generate feedback (if REJECT)

---

## Example Classification Flow

**SKU:** Pampers Baby Dry Pants Medium

### Input Data:
```python
{
  "sku_name": "Baby Dry Pants - Medium",
  "brand": "Pampers",
  "product_group": "medium_diapers",
  "ds_about_the_product": "Magic gel absorbs wetness for 12 hours...",
  "ds_features": "Magic Gel layer, wetness indicator, 6-11 kg...",
  "ds_specification": "Size: Medium, Weight: 6-11 kg"
}
```

### Layer 1: Rule-Based
```python
# Keyword matches
keywords_found = ["diaper", "absorb", "dry", "magic gel", "wetness"]

# Brand boost
brand_rule = BRAND_CATEGORY_RULES["Pampers"]
# → Baby Care > Diapers & Wipes, boost: +0.4

# Product group boost
pg_rule = PRODUCT_GROUP_RULES["medium_diapers"]
# → Baby Care > Diapers & Wipes > Diapers, boost: +0.5

# Confidence
confidence = 0.3 (base) + 0.4 (brand) + 0.5 (pg) = 1.2 (capped at 1.0)

# Decision: ACCEPT (confidence 1.0 >= 0.85)
```

**Result:** Classified by Layer 1 ✅

---

### Alternative: Low Confidence Example

**SKU:** Generic Baby Product XYZ

**Layer 1:** confidence 0.65 (< 0.85) → Pass to Layer 2

**Layer 2:**
- Embedding similarity: 0.78
- Top candidate: Baby Care > Baby Bath & Hygiene > Baby Creams & Lotions
- Decision: ACCEPT (0.78 >= 0.75)

**Result:** Classified by Layer 2 ✅

---

### Alternative: Ambiguous Example

**SKU:** Multi-product combo pack

**Layer 1:** confidence 0.55 → Layer 2  
**Layer 2:** similarity 0.68 (< 0.75) → Layer 3  
**Layer 3:**
- LLM classifies as: Baby Care > Feeding & Nursing > Sippers & Bottles
- Confidence: 0.75
- Reasoning: "Primary product is bottle, accessories included"
- → Pass to Layer 4

**Layer 4 (Judge):**
- Accuracy: 0.80 (reasonable)
- Rule Compliance: 0.85 (good)
- Reasoning Quality: 0.75 (adequate)
- Confidence Alignment: 0.70 (aligned)
- **Judge Score:** 0.78
- **Decision:** REJECT (< 0.80 threshold)
- **Feedback:** "Combo pack needs manual review to verify primary product"

**Rework:**
- Max attempts reached → **Human Review** ⏸️

---

## Testing Results

```bash
$ python3 test_config.py
```

**Output:**
```
✅ All configuration files loaded successfully
✅ 21 brand rules configured
✅ 24 product group rules configured
✅ 11 category keyword sets defined
✅ 3208 char evaluator prompt
✅ 3305 char judge prompt

🚀 Ready for implementation!
```

---

## Next Steps

### 1. Implement Classification Layers

**Layer 1:** `classifiers/layer1_rules.py`
- Keyword matching
- BB rules application
- Confidence calculation

**Layer 2:** `classifiers/layer2_embeddings.py`
- Taxonomy embedding pre-computation
- SKU embedding generation
- Cosine similarity search

**Layer 3:** `classifiers/layer3_llm_evaluator.py`
- LLM API integration
- Prompt construction
- JSON parsing

**Layer 4:** `classifiers/layer4_llm_judge.py`
- Classification validation
- Weighted scoring
- Feedback generation

### 2. Implement LangGraph Workflow

**Workflow:** `workflows/classification_graph.py`
- State schema definition
- Node implementations
- Conditional routing
- Rework loop

### 3. Main Orchestration

**Main:** `main.py`
- LangGraph app compilation
- Batch processing
- Output generation
- Metrics reporting

---

## Tuning Guide

### Adjusting Thresholds

**Layer 1 Threshold** (currently 0.85):
- Increase → Fewer Layer 1 classifications, higher precision
- Decrease → More Layer 1 classifications, lower precision

**Layer 2 Threshold** (currently 0.75):
- Increase → Fewer embedding matches, more go to LLM
- Decrease → More embedding matches, fewer LLM calls

**Judge Threshold** (currently 0.80):
- Increase → Stricter quality, more rework/human review
- Decrease → Accept more classifications, less human review

### Adding New Rules

**New Brand:**
```python
BRAND_CATEGORY_RULES["NewBrand"] = {
    "L1": "Baby Care",
    "L2": "...",
    "likely_L3": ["..."],
    "confidence_boost": 0.3
}
```

**New Exclusion:**
```python
EXCLUSION_RULES["new_keyword"] = {
    "exclude_L3": ["CategoryToExclude"]
}
```

### Testing Different Prompts

```python
# In config/prompts.py, change:
ACTIVE_LLM_EVALUATOR_PROMPT = LLM_EVALUATOR_PROMPT_CONCISE  # For speed
ACTIVE_LLM_JUDGE_PROMPT = LLM_JUDGE_PROMPT_STRICT  # For strictness
```

---

**Status:** ✅ Configuration Complete  
**Ready For:** Layer Implementation  
**Files Updated:** 5 (bb_rules.py, prompts.py, settings.py, .env.template, .env)
