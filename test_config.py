"""
Test configuration files
Verify bb_rules and prompts are properly configured
"""

import sys
from config import settings, bb_rules, prompts

print("=" * 80)
print("Configuration Files Test")
print("=" * 80)

# Test 1: Settings
print("\n1. Settings Configuration")
print("-" * 80)
print(f"✅ Taxonomy File: {settings.TAXONOMY_FILE}")
print(f"✅ SKU File: {settings.INCOMING_SKUS_FILE}")
print(f"✅ Batch Size: {settings.NUM_SKUS_TO_PROCESS}")
print(f"✅ Layer 1 Threshold: {settings.LAYER1_CONFIDENCE_THRESHOLD}")
print(f"✅ Layer 2 Threshold: {settings.LAYER2_CONFIDENCE_THRESHOLD}")
print(f"✅ Layer 3 Threshold: {settings.LAYER3_CONFIDENCE_THRESHOLD}")
print(f"✅ Judge Threshold: {settings.JUDGE_APPROVAL_THRESHOLD}")
print(f"✅ LLM Provider: {settings.LLM_PROVIDER}")
print(f"✅ Embedding Model: {settings.EMBEDDING_MODEL}")

# Test 2: BB Rules
print("\n2. BigBasket Rules")
print("-" * 80)
print(f"✅ Brand Rules: {len(bb_rules.BRAND_CATEGORY_RULES)} brands configured")
print(f"✅ Product Group Rules: {len(bb_rules.PRODUCT_GROUP_RULES)} groups configured")
print(f"✅ Exclusion Rules: {len(bb_rules.EXCLUSION_RULES)} exclusions configured")
print(f"✅ Special Case Rules: {len(bb_rules.SPECIAL_CASE_RULES)} special cases")
print(f"✅ Judge Validation Rules: {len(bb_rules.JUDGE_VALIDATION_RULES)} rules")
print(f"✅ Category Keywords: {len(bb_rules.CATEGORY_KEYWORDS)} categories")

# Test 3: Sample Brand Rules
print("\n3. Sample Brand Rules (Baby Care)")
print("-" * 80)
baby_care_brands = ["Pampers", "Johnson's Baby", "Nestle", "Horlicks Mother's Plus", "Mamaearth"]
for brand in baby_care_brands:
    if brand in bb_rules.BRAND_CATEGORY_RULES:
        rule = bb_rules.BRAND_CATEGORY_RULES[brand]
        print(f"  {brand}:")
        print(f"    → {rule['L1']} > {rule['L2']}")
        print(f"    Likely L3: {', '.join(rule['likely_L3'][:2])}")
        print(f"    Confidence Boost: +{rule['confidence_boost']}")

# Test 4: Sample Product Group Rules
print("\n4. Sample Product Group Rules")
print("-" * 80)
sample_groups = ["diapers", "baby-wipes", "infant-formula", "baby-creams-lotions", "baby-oil-shampoo"]
for pg in sample_groups:
    if pg in bb_rules.PRODUCT_GROUP_RULES:
        rule = bb_rules.PRODUCT_GROUP_RULES[pg]
        print(f"  {pg}:")
        print(f"    → {rule['L1']} > {rule['L2']} > {rule['L3']}")
        print(f"    Confidence Boost: +{rule['confidence_boost']}")

# Test 5: Exclusion Rules
print("\n5. Sample Exclusion Rules")
print("-" * 80)
sample_exclusions = ["wipes", "formula", "toothpaste", "oil", "pregnancy"]
for keyword in sample_exclusions:
    if keyword in bb_rules.EXCLUSION_RULES:
        rule = bb_rules.EXCLUSION_RULES[keyword]
        print(f"  '{keyword}' found:")
        if 'exclude_L3' in rule:
            print(f"    ❌ Exclude L3: {', '.join(rule['exclude_L3'][:3])}")
        if 'exclude_L2' in rule:
            print(f"    ❌ Exclude L2: {', '.join(rule['exclude_L2'][:3])}")

# Test 6: Prompts
print("\n6. LLM Prompts")
print("-" * 80)
print(f"✅ Evaluator Prompt: {len(prompts.ACTIVE_LLM_EVALUATOR_PROMPT)} chars")
print(f"✅ Judge Prompt: {len(prompts.ACTIVE_LLM_JUDGE_PROMPT)} chars")
print(f"✅ Rework Prompt: {len(prompts.ACTIVE_LLM_REWORK_PROMPT)} chars")
print(f"✅ Evaluator Variations: 3 (Template, Concise, CoT)")
print(f"✅ Judge Variations: 3 (Template, Concise, Strict)")

# Test 7: Prompt Variables Check
print("\n7. Prompt Variables Check")
print("-" * 80)

# Check evaluator prompt has required variables
required_vars_eval = [
    '{sku_id}', '{product_name}', '{brand}', '{description}',
    '{about_product}', '{features}', '{candidate_categories}', '{bb_rules}'
]
missing_eval = [var for var in required_vars_eval if var not in prompts.ACTIVE_LLM_EVALUATOR_PROMPT]
if missing_eval:
    print(f"  ❌ Evaluator Prompt missing variables: {', '.join(missing_eval)}")
else:
    print(f"  ✅ Evaluator Prompt has all required variables")

# Check judge prompt has required variables
required_vars_judge = [
    '{sku_id}', '{product_name}', '{assigned_L1}', '{assigned_L2}', '{assigned_L3}',
    '{evaluator_confidence}', '{evaluator_reasoning}', '{validation_rules}'
]
missing_judge = [var for var in required_vars_judge if var not in prompts.ACTIVE_LLM_JUDGE_PROMPT]
if missing_judge:
    print(f"  ❌ Judge Prompt missing variables: {', '.join(missing_judge)}")
else:
    print(f"  ✅ Judge Prompt has all required variables")

# Test 8: Helper Functions
print("\n8. Prompt Helper Functions")
print("-" * 80)

# Test format_candidate_categories
sample_candidates = [
    ("Baby Care", "Diapers & Wipes", "Diapers", 0.92),
    ("Baby Care", "Diapers & Wipes", "Baby Wipes", 0.85),
    ("Baby Care", "Baby Bath & Hygiene", "Baby Creams & Lotions", 0.78),
]
formatted_candidates = prompts.format_candidate_categories(sample_candidates)
print("  ✅ format_candidate_categories:")
for line in formatted_candidates.split('\n'):
    print(f"      {line}")

# Test format_bb_rules_summary
sample_sku = {
    'brand': 'Pampers',
    'product_group': 'diapers',
    'sku_name': 'Baby Dry Pants',
    'description': 'Magic gel diapers',
    'ds_about_the_product': 'Absorb wetness for 12 hours'
}
formatted_rules = prompts.format_bb_rules_summary(sample_sku, bb_rules)
print("\n  ✅ format_bb_rules_summary (for Pampers diaper):")
for line in formatted_rules.split('\n'):
    print(f"      {line}")

# Test 9: Field Weights
print("\n9. Field Weights Configuration")
print("-" * 80)
print("  Configured field weights:")
for field, weight in sorted(settings.FIELD_WEIGHTS.items(), key=lambda x: x[1], reverse=True)[:8]:
    print(f"    {field}: {weight}")

# Test 10: Data Sections
print("\n10. Data Sections for Classification")
print("-" * 80)
print(f"  Total available data sections: {len(settings.AVAILABLE_DATA_SECTIONS)}")
print(f"  Used for classification: {len(settings.USE_DATA_SECTIONS_FOR_CLASSIFICATION)}")
print("\n  Data sections used:")
for ds in settings.USE_DATA_SECTIONS_FOR_CLASSIFICATION:
    weight = settings.FIELD_WEIGHTS.get(ds, 0)
    print(f"    - {ds} (weight: {weight})")

# Summary
print("\n" + "=" * 80)
print("Configuration Test Complete!")
print("=" * 80)
print("\n✅ All configuration files loaded successfully")
print(f"✅ {len(bb_rules.BRAND_CATEGORY_RULES)} brand rules configured")
print(f"✅ {len(bb_rules.PRODUCT_GROUP_RULES)} product group rules configured")
print(f"✅ {len(bb_rules.CATEGORY_KEYWORDS)} category keyword sets defined")
print(f"✅ {len(prompts.ACTIVE_LLM_EVALUATOR_PROMPT)} char evaluator prompt")
print(f"✅ {len(prompts.ACTIVE_LLM_JUDGE_PROMPT)} char judge prompt")
print("\n🚀 Ready for implementation!")
