"""
Test Layer 1 WITHOUT product_group field (Unbiased Test)
Shows true classification ability using only product metadata
"""

import pandas as pd
from classifiers.layer1_rules import RuleBasedClassifier

print("=" * 80)
print("Layer 1: UNBIASED Test (Without product_group)")
print("=" * 80)

# 1. Load data
print("\n1. Loading Data...")
taxonomy_df = pd.read_csv("Input files/Taxonomy_new_17Mar.csv")
skus_df = pd.read_csv("Input files/Baby_care_SKUs_parsed.csv")

# Random sample for fair test
sample_skus_df = skus_df.sample(n=100, random_state=42)
print(f"   Random sample: 100 SKUs")

# 2. Initialize classifier
print("\n2. Initializing Classifier...")
classifier = RuleBasedClassifier(taxonomy_df)

# 3. Test WITH product_group (current approach)
print("\n" + "=" * 80)
print("3. Test WITH product_group (Current Approach)")
print("=" * 80)

skus_with_pg = sample_skus_df.to_dict('records')
accepted_with, rejected_with = classifier.classify_batch(skus_with_pg)

print(f"\n   ✅ Accepted: {len(accepted_with)} SKUs ({len(accepted_with)/100*100:.1f}%)")
print(f"   ❌ Rejected: {len(rejected_with)} SKUs")

# Count by method
methods_with = {}
for result in accepted_with:
    method = result['method']
    methods_with[method] = methods_with.get(method, 0) + 1

print(f"\n   Classification Methods:")
for method, count in sorted(methods_with.items(), key=lambda x: x[1], reverse=True):
    print(f"      {method}: {count} SKUs")

# 4. Test WITHOUT product_group (unbiased)
print("\n" + "=" * 80)
print("4. Test WITHOUT product_group (Unbiased - True Classification)")
print("=" * 80)

# Remove product_group field
skus_without_pg = sample_skus_df.to_dict('records')
for sku in skus_without_pg:
    sku['product_group'] = ''  # Blank it out
    sku['parent_product_group'] = ''  # Also blank parent

accepted_without, rejected_without = classifier.classify_batch(skus_without_pg)

print(f"\n   ✅ Accepted: {len(accepted_without)} SKUs ({len(accepted_without)/100*100:.1f}%)")
print(f"   ❌ Rejected: {len(rejected_without)} SKUs")

# Count by method
methods_without = {}
for result in accepted_without:
    method = result['method']
    methods_without[method] = methods_without.get(method, 0) + 1

print(f"\n   Classification Methods:")
for method, count in sorted(methods_without.items(), key=lambda x: x[1], reverse=True):
    print(f"      {method}: {count} SKUs")

# 5. Comparison
print("\n" + "=" * 80)
print("5. Comparison: WITH vs WITHOUT product_group")
print("=" * 80)

print(f"\n   {'Metric':<30} {'WITH product_group':<25} {'WITHOUT product_group':<25}")
print(f"   {'-'*30} {'-'*25} {'-'*25}")
print(f"   {'Coverage':<30} {len(accepted_with)} / 100 ({len(accepted_with)}%){' '*10} {len(accepted_without)} / 100 ({len(accepted_without)}%)")

avg_conf_with = sum(r['confidence'] for r in accepted_with)/len(accepted_with) if accepted_with else 0
avg_conf_without = sum(r['confidence'] for r in accepted_without)/len(accepted_without) if accepted_without else 0
print(f"   {'Avg Confidence':<30} {avg_conf_with:.3f}{' '*20} {avg_conf_without:.3f}")

print(f"   {'Product Group Rule':<30} {methods_with.get('product_group_rule', 0)} SKUs{' '*17} {methods_without.get('product_group_rule', 0)} SKUs")
print(f"   {'Keyword Matching':<30} {methods_with.get('keyword_matching', 0)} SKUs{' '*17} {methods_without.get('keyword_matching', 0)} SKUs")

# 6. Calculate accuracy for unbiased test
print("\n" + "=" * 80)
print("6. Accuracy Analysis (Unbiased Test)")
print("=" * 80)

if accepted_without:
    # Find original SKUs
    correct = 0
    for result in accepted_without:
        original = next((s for s in skus_with_pg if s['sku_id'] == result['sku_id']), None)
        if original:
            if (result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')):
                correct += 1
    
    accuracy = correct / len(accepted_without) * 100
    print(f"\n   Accuracy (without product_group): {correct}/{len(accepted_without)} ({accuracy:.1f}%)")
else:
    print(f"\n   No SKUs classified without product_group!")

# 7. Sample unbiased classifications
print("\n" + "=" * 80)
print("7. Sample Unbiased Classifications")
print("=" * 80)

print(f"\n   Showing first 5 SKUs classified WITHOUT product_group:")

for i, result in enumerate(accepted_without[:5], 1):
    original = next((s for s in skus_with_pg if s['sku_id'] == result['sku_id']), None)
    if original:
        print(f"\n   [{i}] {original['sku_name'][:60]}")
        print(f"       Brand: {original.get('brand', 'N/A')}")
        print(f"       Classification: {result['L1']} > {result['L2']} > {result['L3']}")
        print(f"       Confidence: {result['confidence']:.3f}")
        print(f"       Keywords: {', '.join(result.get('matched_keywords', [])[:5])}")
        print(f"       Original:  {original.get('top_category_name')} > {original.get('mid_category_name')} > {original.get('leaf_category_name')}")
        
        match = "✅ MATCH" if (
            result['L1'] == original.get('top_category_name') and
            result['L2'] == original.get('mid_category_name') and
            result['L3'] == original.get('leaf_category_name')
        ) else "❌ MISMATCH"
        print(f"       {match}")

# 8. Summary and recommendations
print("\n" + "=" * 80)
print("Summary & Recommendations")
print("=" * 80)

print(f"\n   📊 Coverage Comparison:")
print(f"      WITH product_group:    {len(accepted_with)}% coverage")
print(f"      WITHOUT product_group: {len(accepted_without)}% coverage")
print(f"      Difference:            {len(accepted_with) - len(accepted_without)}% drop")

print(f"\n   🎯 Key Insight:")
print(f"      Layer 1 relies heavily on product_group field!")
print(f"      {methods_with.get('product_group_rule', 0)}/{len(accepted_with)} accepted classifications ({methods_with.get('product_group_rule', 0)/len(accepted_with)*100:.1f}%) use product_group")

print(f"\n   ⚠️  Implications:")
print(f"      1. If product_group is available in production → Current approach is GOOD")
print(f"      2. If product_group is NOT available → Need to rely on Layers 2-3")
print(f"      3. True 'AI classification' ability (without hints) is ~{len(accepted_without)}%")

print(f"\n   💡 Recommendations:")
print(f"      ✅ If product_group is reliable → Use current approach")
print(f"      ✅ For new SKUs without product_group → Expect 50% to go to Layer 2-3")
print(f"      ✅ Layer 2 (embeddings) and Layer 3 (LLM) will handle the rest")

print("\n" + "=" * 80)
print("✅ DONE!")
print("=" * 80)
