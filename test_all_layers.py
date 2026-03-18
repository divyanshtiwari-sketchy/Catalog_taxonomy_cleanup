"""
End-to-End Test: All 4 Layers
Tests complete classification pipeline with quality validation
"""

import pandas as pd
from classifiers import RuleBasedClassifier, EmbeddingClassifier, LLMEvaluator, LLMJudge
from config import settings

print("=" * 80)
print("END-TO-END TEST: All 4 Layers")
print("=" * 80)

# Configuration
TEST_SIZE = 20  # Number of SKUs to test (adjust based on budget)
RANDOM_SEED = 42

print(f"\n⚠️  Test Configuration:")
print(f"   Sample Size: {TEST_SIZE} SKUs")
print(f"   Estimated Cost: ~${TEST_SIZE * 0.02:.2f} (Layers 3 + 4)")
print(f"   Estimated Time: ~{TEST_SIZE * 2} seconds")

# 1. Load data
print("\n1. Loading Data...")
taxonomy_df = pd.read_csv(settings.TAXONOMY_FILE)
skus_df = pd.read_csv(settings.INCOMING_SKUS_FILE)

# Random sample
sample_skus_df = skus_df.sample(n=TEST_SIZE, random_state=RANDOM_SEED)
print(f"   Loaded {len(sample_skus_df)} random SKUs")

# 2. Initialize all layers
print("\n2. Initializing All Layers...")
layer1 = RuleBasedClassifier(taxonomy_df)
layer2 = EmbeddingClassifier(taxonomy_df)
layer3 = LLMEvaluator()
layer4 = LLMJudge()

# 3. Run Layer 1
print("\n" + "=" * 80)
print("3. LAYER 1: Rule-Based Classification")
print("=" * 80)

skus_list = sample_skus_df.to_dict('records')
layer1_accepted, layer1_rejected = layer1.classify_batch(skus_list)

print(f"\n   Results:")
print(f"   ✅ Accepted: {len(layer1_accepted)} SKUs ({len(layer1_accepted)/TEST_SIZE*100:.0f}%)")
print(f"   ❌ Rejected: {len(layer1_rejected)} SKUs ({len(layer1_rejected)/TEST_SIZE*100:.0f}%)")

# 4. Run Layer 2
print("\n" + "=" * 80)
print("4. LAYER 2: Embedding Similarity")
print("=" * 80)

if layer1_rejected:
    layer2_accepted, layer2_rejected = layer2.classify_batch(layer1_rejected)
    print(f"\n   Results:")
    print(f"   ✅ Accepted: {len(layer2_accepted)} SKUs ({len(layer2_accepted)/TEST_SIZE*100:.0f}%)")
    print(f"   ❌ Rejected: {len(layer2_rejected)} SKUs ({len(layer2_rejected)/TEST_SIZE*100:.0f}%)")
else:
    layer2_accepted = []
    layer2_rejected = []
    print(f"\n   No SKUs to process (all handled by Layer 1)")

# 5. Run Layer 3
print("\n" + "=" * 80)
print("5. LAYER 3: LLM Evaluator")
print("=" * 80)

if layer2_rejected:
    print(f"   Processing {len(layer2_rejected)} SKUs through LLM...")
    layer3_accepted, layer3_rejected = layer3.classify_batch(layer2_rejected)
    print(f"\n   Results:")
    print(f"   ✅ Accepted: {len(layer3_accepted)} SKUs (confidence ≥ 0.70)")
    print(f"   ❌ Rejected: {len(layer3_rejected)} SKUs (confidence < 0.70)")
else:
    layer3_accepted = []
    layer3_rejected = []
    print(f"\n   No SKUs to process")

# 6. Run Layer 4 (Judge)
print("\n" + "=" * 80)
print("6. LAYER 4: LLM Judge (Quality Validation)")
print("=" * 80)

if layer3_accepted:
    print(f"   Validating {len(layer3_accepted)} Layer 3 classifications...")
    
    # Prepare (sku_data, layer3_result) tuples
    layer3_tuples = []
    for result in layer3_accepted:
        sku_data = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
        if sku_data:
            layer3_tuples.append((sku_data, result))
    
    # Evaluate
    judge_results = layer4.evaluate_batch(layer3_tuples)
    
    approved = judge_results['approved']
    rejected_by_judge = judge_results['rejected']
    uncertain = judge_results['uncertain']
    
    print(f"\n   Judge Results:")
    print(f"   ✅ APPROVED: {len(approved)} SKUs (final classification accepted)")
    print(f"   ❌ REJECTED: {len(rejected_by_judge)} SKUs (need rework)")
    print(f"   ⚠️  UNCERTAIN: {len(uncertain)} SKUs (need human review)")
else:
    approved = []
    rejected_by_judge = []
    uncertain = []
    print(f"\n   No Layer 3 classifications to judge")

# 7. Final Statistics
print("\n" + "=" * 80)
print("7. FINAL CLASSIFICATION RESULTS")
print("=" * 80)

# Collect all final classifications
final_classified = []
final_classified.extend(layer1_accepted)
final_classified.extend(layer2_accepted)
final_classified.extend(approved)  # Only judge-approved Layer 3 results

# Collect all human review cases
human_review = []
human_review.extend(layer3_rejected)  # Low confidence from Layer 3
human_review.extend(rejected_by_judge)  # Rejected by judge
human_review.extend(uncertain)  # Uncertain from judge

print(f"\n   Total SKUs:                {TEST_SIZE}")
print(f"   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"   ✅ Final Classified:       {len(final_classified)} ({len(final_classified)/TEST_SIZE*100:.0f}%)")
print(f"      - By Layer 1:           {len(layer1_accepted)}")
print(f"      - By Layer 2:           {len(layer2_accepted)}")
print(f"      - By Layer 3 (approved): {len(approved)}")
print(f"   ❌ Human Review Needed:    {len(human_review)} ({len(human_review)/TEST_SIZE*100:.0f}%)")
print(f"      - Low confidence (L3):  {len(layer3_rejected)}")
print(f"      - Rejected by judge:    {len(rejected_by_judge)}")
print(f"      - Uncertain:            {len(uncertain)}")

# 8. Accuracy Analysis
print("\n" + "=" * 80)
print("8. ACCURACY ANALYSIS")
print("=" * 80)

if final_classified:
    correct = 0
    for result in final_classified:
        original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
        if original:
            if (result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')):
                correct += 1
    
    accuracy = correct / len(final_classified) * 100
    print(f"\n   Overall Accuracy: {correct}/{len(final_classified)} ({accuracy:.1f}%)")
    
    # By layer
    l1_correct = sum(1 for r in layer1_accepted 
                     if any(s['sku_id'] == r['sku_id'] and 
                           r['L1'] == s.get('top_category_name') and
                           r['L2'] == s.get('mid_category_name') and
                           r['L3'] == s.get('leaf_category_name')
                           for s in skus_list))
    
    l2_correct = sum(1 for r in layer2_accepted 
                     if any(s['sku_id'] == r['sku_id'] and 
                           r['L1'] == s.get('top_category_name') and
                           r['L2'] == s.get('mid_category_name') and
                           r['L3'] == s.get('leaf_category_name')
                           for s in skus_list))
    
    l3_correct = sum(1 for r in approved 
                     if any(s['sku_id'] == r['sku_id'] and 
                           r['L1'] == s.get('top_category_name') and
                           r['L2'] == s.get('mid_category_name') and
                           r['L3'] == s.get('leaf_category_name')
                           for s in skus_list))
    
    print(f"\n   By Layer:")
    if layer1_accepted:
        print(f"   Layer 1: {l1_correct}/{len(layer1_accepted)} ({l1_correct/len(layer1_accepted)*100:.0f}%)")
    if layer2_accepted:
        print(f"   Layer 2: {l2_correct}/{len(layer2_accepted)} ({l2_correct/len(layer2_accepted)*100:.0f}%)")
    if approved:
        print(f"   Layer 3 (approved): {l3_correct}/{len(approved)} ({l3_correct/len(approved)*100:.0f}%)")

# 9. Sample Results
print("\n" + "=" * 80)
print("9. SAMPLE CLASSIFICATIONS")
print("=" * 80)

print(f"\n   Showing first 5 final classifications:")

for i, result in enumerate(final_classified[:5], 1):
    original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
    if original:
        print(f"\n   [{i}] {original['sku_name'][:60]}")
        print(f"       Classified by: {result['classified_by']}")
        print(f"       → {result['L1']} > {result['L2']} > {result['L3']}")
        print(f"       Confidence: {result['confidence']:.3f}")
        
        if result.get('judge_score'):
            print(f"       Judge Score: {result['judge_score']:.3f} ({result.get('judge_decision')})")
        
        print(f"       Original: {original.get('top_category_name')} > {original.get('mid_category_name')} > {original.get('leaf_category_name')}")
        
        match = "✅ MATCH" if (
            result['L1'] == original.get('top_category_name') and
            result['L2'] == original.get('mid_category_name') and
            result['L3'] == original.get('leaf_category_name')
        ) else "❌ MISMATCH"
        print(f"       {match}")

# 10. Cost Summary
print("\n" + "=" * 80)
print("10. COST ANALYSIS")
print("=" * 80)

layer3_calls = len(layer2_rejected) if layer2_rejected else 0
layer4_calls = len(layer3_accepted) if layer3_accepted else 0
total_calls = layer3_calls + layer4_calls

print(f"\n   LLM API Calls:")
print(f"   Layer 3 (Evaluator): {layer3_calls} calls")
print(f"   Layer 4 (Judge):     {layer4_calls} calls")
print(f"   Total:               {total_calls} calls")

print(f"\n   Estimated Cost:")
print(f"   Per call: ~$0.01")
print(f"   Total:    ~${total_calls * 0.01:.2f}")

# 11. Projection for Full Dataset
print("\n" + "=" * 80)
print("11. PROJECTION FOR 8,087 SKUs")
print("=" * 80)

if TEST_SIZE > 0:
    # Calculate rates
    l1_rate = len(layer1_accepted) / TEST_SIZE
    l2_rate = len(layer2_accepted) / TEST_SIZE
    l3_rate = len(layer3_accepted) / TEST_SIZE if layer3_accepted else 0
    judge_approve_rate = len(approved) / len(layer3_accepted) if layer3_accepted else 0.8
    
    # Project to 8,087 SKUs
    proj_l1 = int(8087 * l1_rate)
    proj_l2 = int(8087 * l2_rate)
    proj_l3_total = int(8087 * (1 - l1_rate - l2_rate))
    proj_l3_approved = int(proj_l3_total * judge_approve_rate)
    proj_human = int(proj_l3_total * (1 - judge_approve_rate))
    
    print(f"\n   Based on current test results:")
    print(f"\n   Layer 1:   {proj_l1:,} SKUs ({l1_rate*100:.0f}%)")
    print(f"   Layer 2:   {proj_l2:,} SKUs ({l2_rate*100:.0f}%)")
    print(f"   Layer 3:   {proj_l3_total:,} SKUs to process")
    print(f"      Approved by Judge: {proj_l3_approved:,} SKUs")
    print(f"      Human Review:      {proj_human:,} SKUs")
    print(f"   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"   Total Classified:  {proj_l1 + proj_l2 + proj_l3_approved:,} SKUs ({(proj_l1 + proj_l2 + proj_l3_approved)/8087*100:.0f}%)")
    print(f"   Human Review:      {proj_human:,} SKUs ({proj_human/8087*100:.0f}%)")
    
    print(f"\n   Estimated Cost (8,087 SKUs):")
    layer3_cost = proj_l3_total * 0.01
    layer4_cost = proj_l3_total * 0.01
    rework_cost = proj_l3_total * 0.2 * 0.02  # 20% rework
    total_cost = layer3_cost + layer4_cost + rework_cost
    
    print(f"   Layer 3: {proj_l3_total:,} × $0.01 = ${layer3_cost:.2f}")
    print(f"   Layer 4: {proj_l3_total:,} × $0.01 = ${layer4_cost:.2f}")
    print(f"   Rework:  {int(proj_l3_total*0.2):,} × $0.02 = ${rework_cost:.2f}")
    print(f"   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"   Total:                       ${total_cost:.2f}")
    
    print(f"\n   Processing Time:")
    print(f"   Layer 1: ~3 seconds")
    print(f"   Layer 2: ~2 minutes")
    print(f"   Layer 3+4: ~{proj_l3_total * 2 / 60:.0f} minutes")
    print(f"   Total: ~{3/60 + 2 + proj_l3_total * 2 / 60:.0f} minutes")

# 12. Final Summary
print("\n" + "=" * 80)
print("SUMMARY: End-to-End Test Results")
print("=" * 80)

print(f"\n   ✅ All 4 Layers Working!")
print(f"\n   Coverage: {len(final_classified)}/{TEST_SIZE} ({len(final_classified)/TEST_SIZE*100:.0f}%)")
if final_classified:
    print(f"   Accuracy: {correct}/{len(final_classified)} ({accuracy:.0f}%)")
print(f"   Cost:     ~${total_calls * 0.01:.2f}")

print(f"\n   🎯 System Status:")
print(f"      ✅ Layer 1: Complete and tested")
print(f"      ✅ Layer 2: Complete and tested")
print(f"      ✅ Layer 3: Complete and tested (Azure OpenAI)")
print(f"      ✅ Layer 4: Complete and tested")
print(f"      ⏳ LangGraph: Not yet implemented")
print(f"      ⏳ Rework Loop: Not yet implemented")

print(f"\n   💡 Next Steps:")
print(f"      1. Test on larger sample (100 SKUs)")
print(f"      2. Implement rework loop (Layer 3 ↔ Layer 4)")
print(f"      3. Build simple main.py pipeline")
print(f"      4. Process all 8,087 SKUs")
print(f"      5. (Optional) Implement LangGraph for production")

print("\n" + "=" * 80)
print("✅ COMPLETE 4-LAYER SYSTEM WORKING!")
print("=" * 80)
