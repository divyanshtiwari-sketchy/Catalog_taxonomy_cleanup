"""
Test Layer 1: Rule-Based Classifier
"""

import pandas as pd
from classifiers.layer1_rules import RuleBasedClassifier

print("=" * 80)
print("Layer 1: Rule-Based Classifier Test")
print("=" * 80)

# 1. Load taxonomy
print("\n1. Loading Taxonomy...")
taxonomy_df = pd.read_csv("Input files/Taxonomy_new_17Mar.csv")
print(f"   Loaded {len(taxonomy_df)} taxonomy paths")

# 2. Initialize classifier
print("\n2. Initializing Classifier...")
classifier = RuleBasedClassifier(taxonomy_df)

# 3. Load sample SKUs
print("\n3. Loading Sample SKUs...")
skus_df = pd.read_csv("Input files/Baby_care_SKUs_parsed.csv")
print(f"   Loaded {len(skus_df)} SKUs")

# Take first 10 SKUs for testing
sample_skus = skus_df.head(10).to_dict('records')

# 4. Test individual classifications
print("\n" + "=" * 80)
print("4. Testing Individual Classifications")
print("=" * 80)

for i, sku in enumerate(sample_skus, 1):
    result = classifier.classify_sku(sku)
    
    print(f"\n[{i}] SKU: {sku['sku_id']} - {sku['sku_name'][:50]}")
    print(f"    Product Group: {sku.get('product_group', 'N/A')}")
    print(f"    Brand: {sku.get('brand', 'N/A')}")
    
    if result['L1']:
        print(f"    ✅ Classification: {result['L1']} > {result['L2']} > {result['L3']}")
        print(f"    Confidence: {result['confidence']:.3f}")
        print(f"    Method: {result['method']}")
        if result.get('matched_keywords'):
            print(f"    Keywords: {', '.join(result['matched_keywords'][:5])}")
        if result.get('applied_rules'):
            print(f"    Rules: {', '.join(result['applied_rules'])}")
    else:
        print(f"    ❌ No classification (confidence: {result['confidence']:.3f})")
        print(f"    Method: {result['method']}")

# 5. Test batch classification
print("\n" + "=" * 80)
print("5. Testing Batch Classification (100 SKUs)")
print("=" * 80)

batch_skus = skus_df.head(100).to_dict('records')
accepted, rejected = classifier.classify_batch(batch_skus)

print(f"\n   Total SKUs: {len(batch_skus)}")
print(f"   ✅ Accepted (conf >= {classifier.confidence_threshold}): {len(accepted)}")
print(f"   ❌ Rejected (conf < {classifier.confidence_threshold}): {len(rejected)}")
print(f"   Coverage: {len(accepted)/len(batch_skus)*100:.1f}%")

# 6. Analyze accepted classifications
print("\n" + "=" * 80)
print("6. Accepted Classifications Analysis")
print("=" * 80)

if accepted:
    # Group by method
    methods = {}
    for result in accepted:
        method = result['method']
        if method not in methods:
            methods[method] = 0
        methods[method] += 1
    
    print("\n   By Method:")
    for method, count in sorted(methods.items(), key=lambda x: x[1], reverse=True):
        print(f"     {method}: {count} SKUs")
    
    # Average confidence
    avg_conf = sum(r['confidence'] for r in accepted) / len(accepted)
    print(f"\n   Average Confidence: {avg_conf:.3f}")
    
    # Top L2 categories
    l2_counts = {}
    for result in accepted:
        l2 = result['L2']
        if l2 not in l2_counts:
            l2_counts[l2] = 0
        l2_counts[l2] += 1
    
    print("\n   Top L2 Categories:")
    for l2, count in sorted(l2_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"     {l2}: {count} SKUs")

# 7. Show high-confidence examples
print("\n" + "=" * 80)
print("7. High-Confidence Classifications (conf >= 0.95)")
print("=" * 80)

high_conf = [r for r in accepted if r['confidence'] >= 0.95]
print(f"\n   Found {len(high_conf)} high-confidence classifications")

for i, result in enumerate(high_conf[:5], 1):
    # Find original SKU
    original_sku = next((s for s in batch_skus if s['sku_id'] == result['sku_id']), None)
    if original_sku:
        print(f"\n   [{i}] {original_sku['sku_name'][:50]}")
        print(f"       Product Group: {original_sku.get('product_group', 'N/A')}")
        print(f"       → {result['L1']} > {result['L2']} > {result['L3']}")
        print(f"       Confidence: {result['confidence']:.3f}")
        print(f"       Method: {result['method']}")

# 8. Show low-confidence examples (rejected)
print("\n" + "=" * 80)
print("8. Low-Confidence Examples (rejected, need Layer 2)")
print("=" * 80)

print(f"\n   Found {len(rejected)} rejected SKUs")

for i, sku in enumerate(rejected[:5], 1):
    layer1_result = sku.get('layer1_result', {})
    print(f"\n   [{i}] {sku['sku_name'][:50]}")
    print(f"       Product Group: {sku.get('product_group', 'N/A')}")
    if layer1_result.get('L1'):
        print(f"       Attempted: {layer1_result['L1']} > {layer1_result['L2']} > {layer1_result['L3']}")
    print(f"       Confidence: {layer1_result.get('confidence', 0):.3f}")
    print(f"       Method: {layer1_result.get('method', 'unknown')}")

# Summary
print("\n" + "=" * 80)
print("Test Summary")
print("=" * 80)

print(f"\n✅ Layer 1 Classifier Working!")
print(f"   Coverage: {len(accepted)/len(batch_skus)*100:.1f}%")
print(f"   Average Confidence: {avg_conf:.3f}")
print(f"   High Confidence (>=0.95): {len(high_conf)} SKUs")
print(f"\n❌ {len(rejected)} SKUs need Layer 2 (embedding similarity)")
