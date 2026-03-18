"""
Test Improved Layer 1 (product_group as weak hint only)
After expanding keywords and reducing product_group dependency
"""

import pandas as pd
from classifiers.layer1_rules import RuleBasedClassifier

print("=" * 80)
print("Layer 1: IMPROVED Test (product_group as weak hint)")
print("=" * 80)
print("\n⚠️  Changes made:")
print("   1. product_group weight reduced: 2.5 → 1.5")
print("   2. Data section weights increased (ds_about_the_product: 2.5, ds_features: 2.3)")
print("   3. Category keywords EXPANDED (11 → 20 categories, 3x more keywords)")
print("   4. Brand rules expanded (21 → 30 brands)")
print("   5. Confidence threshold lowered: 0.85 → 0.80")
print("   6. product_group used as HINT (boosts score if keywords agree)")

# 1. Load data
print("\n1. Loading Data...")
taxonomy_df = pd.read_csv("Input files/Taxonomy_new_17Mar.csv")
skus_df = pd.read_csv("Input files/Baby_care_SKUs_parsed.csv")

# Random sample
sample_skus_df = skus_df.sample(n=100, random_state=42)
print(f"   Random sample: 100 SKUs")

# 2. Initialize classifier
print("\n2. Initializing Improved Classifier...")
classifier = RuleBasedClassifier(taxonomy_df)

# 3. Test WITH product_group (as weak hint)
print("\n" + "=" * 80)
print("3. Test WITH product_group as Weak Hint (Improved Approach)")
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

# Check how many used product_group hint
pg_hint_used = sum(1 for r in accepted_with if any('product_group_hint' in rule for rule in r.get('applied_rules', [])))
print(f"\n   Product Group Hint Used: {pg_hint_used}/{len(accepted_with)} SKUs")

# 4. Test WITHOUT product_group
print("\n" + "=" * 80)
print("4. Test WITHOUT product_group (True Classification Ability)")
print("=" * 80)

skus_without_pg = sample_skus_df.to_dict('records')
for sku in skus_without_pg:
    sku['product_group'] = ''
    sku['parent_product_group'] = ''

accepted_without, rejected_without = classifier.classify_batch(skus_without_pg)

print(f"\n   ✅ Accepted: {len(accepted_without)} SKUs ({len(accepted_without)/100*100:.1f}%)")
print(f"   ❌ Rejected: {len(rejected_without)} SKUs")

methods_without = {}
for result in accepted_without:
    method = result['method']
    methods_without[method] = methods_without.get(method, 0) + 1

print(f"\n   Classification Methods:")
for method, count in sorted(methods_without.items(), key=lambda x: x[1], reverse=True):
    print(f"      {method}: {count} SKUs")

# 5. Comparison
print("\n" + "=" * 80)
print("5. Performance Comparison")
print("=" * 80)

print(f"\n   {'Metric':<35} {'WITH pg hint':<20} {'WITHOUT pg':<20} {'Improvement':<15}")
print(f"   {'-'*35} {'-'*20} {'-'*20} {'-'*15}")
print(f"   {'Coverage':<35} {len(accepted_with):<20} {len(accepted_without):<20} {(len(accepted_without)-3) if len(accepted_without) > 3 else 0:>15}")
print(f"   {'Keyword Matching':<35} {methods_with.get('keyword_matching', 0):<20} {methods_without.get('keyword_matching', 0):<20}")

avg_conf_with = sum(r['confidence'] for r in accepted_with)/len(accepted_with) if accepted_with else 0
avg_conf_without = sum(r['confidence'] for r in accepted_without)/len(accepted_without) if accepted_without else 0

print(f"   {'Avg Confidence':<35} {avg_conf_with:.3f}{' '*16} {avg_conf_without:.3f}")

# 6. Calculate accuracy
print("\n" + "=" * 80)
print("6. Accuracy Analysis")
print("=" * 80)

if accepted_without:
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
    
    # Show sample
    print(f"\n   Sample Classifications (first 10):")
    for i, result in enumerate(accepted_without[:10], 1):
        original = next((s for s in skus_with_pg if s['sku_id'] == result['sku_id']), None)
        if original:
            match = "✅" if (
                result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')
            ) else "❌"
            
            print(f"\n   [{i}] {match} {original['sku_name'][:50]}")
            print(f"       Classified: {result['L3']} (conf: {result['confidence']:.3f})")
            print(f"       Original:   {original.get('leaf_category_name')}")
            if result.get('matched_keywords'):
                print(f"       Keywords:   {', '.join(result['matched_keywords'][:5])}")

# Summary
print("\n" + "=" * 80)
print("Summary - Improved Layer 1")
print("=" * 80)

improvement = len(accepted_without) - 3  # Baseline was 3
improvement_pct = (len(accepted_without) / 3 - 1) * 100 if len(accepted_without) > 3 else 0

print(f"\n   📊 Coverage WITHOUT product_group:")
print(f"      Before improvements: 3% (3 SKUs)")
print(f"      After improvements:  {len(accepted_without)}% ({len(accepted_without)} SKUs)")
print(f"      Improvement:         +{improvement} SKUs (+{improvement_pct:.0f}%)")

print(f"\n   🎯 Key Insights:")
print(f"      1. Expanded category keywords (11 → 20 categories)")
print(f"      2. Added more brand rules (21 → 30 brands)")
print(f"      3. Reduced product_group dependency (weight 2.5 → 1.5)")
print(f"      4. Increased data section weights (more reliable)")
print(f"      5. Lowered threshold (0.85 → 0.80 for better coverage)")

print(f"\n   💡 Realistic Expectations:")
print(f"      - Layer 1 alone (no product_group): ~{len(accepted_without)}% coverage")
print(f"      - Layer 1 + Layer 2 (embeddings): ~70-80% coverage")
print(f"      - Layer 1 + Layer 2 + Layer 3 (LLM): ~95-98% coverage")

print(f"\n   💰 Cost Implications (8,087 SKUs):")
if len(accepted_without) > 0:
    layer1_skus = int(8087 * len(accepted_without) / 100)
    layer2_skus = int(8087 * 0.60)  # Estimated Layer 2
    layer3_skus = int(8087 * 0.25)  # Estimated Layer 3
    
    cost_layer3 = layer3_skus * 0.01
    cost_layer4 = layer3_skus * 0.01
    total_cost = cost_layer3 + cost_layer4
    
    print(f"      Layer 1: ~{layer1_skus:,} SKUs × $0 = $0")
    print(f"      Layer 2: ~{layer2_skus:,} SKUs × $0 = $0")
    print(f"      Layer 3: ~{layer3_skus:,} SKUs × $0.01 = ${cost_layer3:.0f}")
    print(f"      Layer 4: ~{layer3_skus:,} SKUs × $0.01 = ${cost_layer4:.0f}")
    print(f"      Total:   ~${total_cost:.0f}")

print("\n" + "=" * 80)
print("✅ DONE! Improved Layer 1 prioritizes keyword+brand over product_group")
print("=" * 80)
