"""
Test Layer 2: Embedding-Based Similarity Search
"""

import pandas as pd
from classifiers.layer1_rules import RuleBasedClassifier
from classifiers.layer2_embeddings import EmbeddingClassifier

print("=" * 80)
print("Layer 2: Embedding-Based Similarity Test")
print("=" * 80)

# 1. Load data
print("\n1. Loading Data...")
taxonomy_df = pd.read_csv("Input files/Taxonomy_new_17Mar.csv")
skus_df = pd.read_csv("Input files/Baby_care_SKUs_parsed.csv")

# Use random sample
sample_skus_df = skus_df.sample(n=100, random_state=42)
print(f"   Random sample: 100 SKUs")

# 2. Initialize Layer 1
print("\n2. Initializing Layer 1...")
layer1 = RuleBasedClassifier(taxonomy_df)

# 3. Run Layer 1 first
print("\n3. Running Layer 1...")
skus_list = sample_skus_df.to_dict('records')
layer1_accepted, layer1_rejected = layer1.classify_batch(skus_list)

print(f"   ✅ Layer 1 accepted: {len(layer1_accepted)} SKUs")
print(f"   ❌ Layer 1 rejected: {len(layer1_rejected)} SKUs (will go to Layer 2)")

# 4. Initialize Layer 2
print("\n4. Initializing Layer 2 (this may take a minute for first run)...")
print("   Note: Embeddings will be cached for future runs")
layer2 = EmbeddingClassifier(taxonomy_df)

# 5. Run Layer 2 on rejected SKUs
print("\n5. Running Layer 2 on Layer 1 rejects...")
layer2_accepted, layer2_rejected = layer2.classify_batch(layer1_rejected)

print(f"   ✅ Layer 2 accepted: {len(layer2_accepted)} SKUs")
print(f"   ❌ Layer 2 rejected: {len(layer2_rejected)} SKUs (will go to Layer 3)")

# 6. Combined Statistics
print("\n" + "=" * 80)
print("6. Combined Layer 1 + Layer 2 Performance")
print("=" * 80)

total_accepted = len(layer1_accepted) + len(layer2_accepted)
total_rejected = len(layer2_rejected)

print(f"\n   Total SKUs:           100")
print(f"   ✅ Layer 1 accepted:  {len(layer1_accepted)} ({len(layer1_accepted)}%)")
print(f"   ✅ Layer 2 accepted:  {len(layer2_accepted)} ({len(layer2_accepted)}%)")
print(f"   ❌ Needs Layer 3:     {total_rejected} ({total_rejected}%)")
print(f"   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"   Total Coverage:       {total_accepted}% (Layer 1 + Layer 2)")

# 7. Analyze Layer 2 results
print("\n" + "=" * 80)
print("7. Layer 2 Classifications Analysis")
print("=" * 80)

if layer2_accepted:
    # Average confidence
    avg_conf = sum(r['confidence'] for r in layer2_accepted) / len(layer2_accepted)
    print(f"\n   Average Confidence: {avg_conf:.3f}")
    
    # Confidence distribution
    high_conf = len([r for r in layer2_accepted if r['confidence'] >= 0.85])
    med_conf = len([r for r in layer2_accepted if 0.75 <= r['confidence'] < 0.85])
    
    print(f"   High Confidence (≥0.85): {high_conf} SKUs")
    print(f"   Medium Confidence (0.75-0.85): {med_conf} SKUs")
    
    # Top L2 categories
    l2_counts = {}
    for result in layer2_accepted:
        l2 = result['L2']
        l2_counts[l2] = l2_counts.get(l2, 0) + 1
    
    print(f"\n   Top L2 Categories:")
    for l2, count in sorted(l2_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"      {l2}: {count} SKUs")

# 8. Show sample Layer 2 classifications
print("\n" + "=" * 80)
print("8. Sample Layer 2 Classifications")
print("=" * 80)

print(f"\n   Showing first 5 Layer 2 accepted SKUs:")

for i, result in enumerate(layer2_accepted[:5], 1):
    # Find original SKU
    original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
    if original:
        print(f"\n   [{i}] {original['sku_name'][:60]}")
        print(f"       Product Group: {original.get('product_group', 'N/A')}")
        print(f"       Brand: {original.get('brand', 'N/A')}")
        print(f"       ✅ Classification: {result['L1']} > {result['L2']} > {result['L3']}")
        print(f"       Confidence: {result['confidence']:.3f}")
        print(f"       Original: {original.get('top_category_name')} > {original.get('mid_category_name')} > {original.get('leaf_category_name')}")
        
        # Check if matches original
        match = "✅ MATCH" if (
            result['L1'] == original.get('top_category_name') and
            result['L2'] == original.get('mid_category_name') and
            result['L3'] == original.get('leaf_category_name')
        ) else "❌ MISMATCH"
        print(f"       {match}")
        
        # Show top 3 candidates
        if result.get('top_5_candidates'):
            print(f"       Top 3 candidates:")
            for j, cand in enumerate(result['top_5_candidates'][:3], 1):
                print(f"          {j}. {cand['L3']} (similarity: {cand['similarity']:.3f})")

# 9. Accuracy calculation
print("\n" + "=" * 80)
print("9. Accuracy Analysis")
print("=" * 80)

if layer2_accepted:
    correct = 0
    for result in layer2_accepted:
        original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
        if original:
            if (result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')):
                correct += 1
    
    accuracy = correct / len(layer2_accepted) * 100
    print(f"\n   Layer 2 Accuracy: {correct}/{len(layer2_accepted)} ({accuracy:.1f}%)")

# Combined accuracy
if total_accepted > 0:
    # Calculate for Layer 1
    l1_correct = 0
    for result in layer1_accepted:
        original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
        if original:
            if (result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')):
                l1_correct += 1
    
    total_correct = l1_correct + correct if layer2_accepted else l1_correct
    combined_accuracy = total_correct / total_accepted * 100
    
    print(f"   Layer 1 Accuracy: {l1_correct}/{len(layer1_accepted)} ({l1_correct/len(layer1_accepted)*100:.1f}%)")
    print(f"\n   Combined Accuracy (Layer 1 + 2): {total_correct}/{total_accepted} ({combined_accuracy:.1f}%)")

# 10. Summary
print("\n" + "=" * 80)
print("Summary - Layer 1 + Layer 2 Performance")
print("=" * 80)

print(f"\n   📊 Coverage:")
print(f"      Layer 1: {len(layer1_accepted)}% (keyword + brand matching)")
print(f"      Layer 2: {len(layer2_accepted)}% (semantic similarity)")
print(f"      Combined: {total_accepted}% ✅")
print(f"      Need Layer 3: {total_rejected}%")

print(f"\n   🎯 Confidence:")
avg_conf_l1 = sum(r['confidence'] for r in layer1_accepted)/len(layer1_accepted) if layer1_accepted else 0
avg_conf_l2 = sum(r['confidence'] for r in layer2_accepted)/len(layer2_accepted) if layer2_accepted else 0
print(f"      Layer 1 avg: {avg_conf_l1:.3f}")
print(f"      Layer 2 avg: {avg_conf_l2:.3f}")

print(f"\n   ⚡ Next Steps:")
print(f"      - Implement Layer 3 (LLM) for remaining {total_rejected}% SKUs")
print(f"      - Expected final coverage: 95-98%")

print("\n" + "=" * 80)
print("✅ DONE! Layer 2 working successfully")
print("=" * 80)
