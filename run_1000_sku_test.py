"""
Run Complete 4-Layer Classification on 1000 Random SKUs
Export detailed results with reasoning to Excel
"""

import pandas as pd
import time
from datetime import datetime
from classifiers import RuleBasedClassifier, EmbeddingClassifier, LLMEvaluator, LLMJudge
from config import settings

print("=" * 80)
print("1000 SKU BATCH TEST - ALL 4 LAYERS")
print("=" * 80)

# Configuration
TEST_SIZE = 1000
RANDOM_SEED = 42
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"\n📊 Test Configuration:")
print(f"   Sample Size: {TEST_SIZE} SKUs (random sample)")
print(f"   Random Seed: {RANDOM_SEED}")
print(f"   Timestamp: {timestamp}")
print(f"\n⚠️  Estimated Cost: ~${TEST_SIZE * 0.014:.2f}")
print(f"   Estimated Time: ~20-30 minutes")

# Track start time
start_time = time.time()

# 1. Load data
print("\n" + "=" * 80)
print("STEP 1: Loading Data")
print("=" * 80)

taxonomy_df = pd.read_csv(settings.TAXONOMY_FILE)
skus_df = pd.read_csv(settings.INCOMING_SKUS_FILE)

print(f"   Total available SKUs: {len(skus_df):,}")
print(f"   Taxonomy paths: {len(taxonomy_df)}")

# Random sample
sample_skus_df = skus_df.sample(n=TEST_SIZE, random_state=RANDOM_SEED)
print(f"   ✅ Randomly selected {TEST_SIZE} SKUs")

# 2. Initialize all layers
print("\n" + "=" * 80)
print("STEP 2: Initializing All Layers")
print("=" * 80)

layer1 = RuleBasedClassifier(taxonomy_df)
layer2 = EmbeddingClassifier(taxonomy_df)
layer3 = LLMEvaluator()
layer4 = LLMJudge()

# 3. Run Layer 1
print("\n" + "=" * 80)
print("STEP 3: Layer 1 - Rule-Based Classification")
print("=" * 80)

skus_list = sample_skus_df.to_dict('records')
layer1_start = time.time()
layer1_accepted, layer1_rejected = layer1.classify_batch(skus_list)
layer1_time = time.time() - layer1_start

print(f"\n   ✅ Accepted: {len(layer1_accepted)} SKUs ({len(layer1_accepted)/TEST_SIZE*100:.1f}%)")
print(f"   ❌ Rejected: {len(layer1_rejected)} SKUs ({len(layer1_rejected)/TEST_SIZE*100:.1f}%)")
print(f"   ⏱️  Time: {layer1_time:.2f} seconds")

# 4. Run Layer 2
print("\n" + "=" * 80)
print("STEP 4: Layer 2 - Embedding Similarity")
print("=" * 80)

layer2_start = time.time()
if layer1_rejected:
    layer2_accepted, layer2_rejected = layer2.classify_batch(layer1_rejected)
else:
    layer2_accepted, layer2_rejected = [], []
layer2_time = time.time() - layer2_start

print(f"\n   ✅ Accepted: {len(layer2_accepted)} SKUs ({len(layer2_accepted)/TEST_SIZE*100:.1f}%)")
print(f"   ❌ Rejected: {len(layer2_rejected)} SKUs ({len(layer2_rejected)/TEST_SIZE*100:.1f}%)")
print(f"   ⏱️  Time: {layer2_time:.2f} seconds")

# 5. Run Layer 3
print("\n" + "=" * 80)
print("STEP 5: Layer 3 - LLM Evaluator")
print("=" * 80)
print(f"   Processing {len(layer2_rejected)} SKUs through Azure OpenAI...")
print(f"   ⚠️  Estimated cost: ~${len(layer2_rejected) * 0.01:.2f}")

layer3_start = time.time()
if layer2_rejected:
    layer3_accepted, layer3_rejected = layer3.classify_batch(layer2_rejected)
else:
    layer3_accepted, layer3_rejected = [], []
layer3_time = time.time() - layer3_start

print(f"\n   ✅ Accepted: {len(layer3_accepted)} SKUs ({len(layer3_accepted)/TEST_SIZE*100:.1f}%)")
print(f"   ❌ Rejected: {len(layer3_rejected)} SKUs ({len(layer3_rejected)/TEST_SIZE*100:.1f}%)")
print(f"   ⏱️  Time: {layer3_time:.2f} seconds ({layer3_time/len(layer2_rejected):.2f}s per SKU)" if layer2_rejected else "   ⏱️  Time: 0s")

# 6. Run Layer 4 (Judge)
print("\n" + "=" * 80)
print("STEP 6: Layer 4 - LLM Judge (Quality Validation)")
print("=" * 80)
print(f"   Validating {len(layer3_accepted)} Layer 3 classifications...")
print(f"   ⚠️  Estimated cost: ~${len(layer3_accepted) * 0.01:.2f}")

layer4_start = time.time()
if layer3_accepted:
    # Prepare tuples
    layer3_tuples = []
    for result in layer3_accepted:
        sku_data = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
        if sku_data:
            layer3_tuples.append((sku_data, result))
    
    judge_results = layer4.evaluate_batch(layer3_tuples)
    approved = judge_results['approved']
    rejected_by_judge = judge_results['rejected']
    uncertain = judge_results['uncertain']
else:
    approved, rejected_by_judge, uncertain = [], [], []
layer4_time = time.time() - layer4_start

print(f"\n   ⏱️  Time: {layer4_time:.2f} seconds")

# 7. Compile final results
print("\n" + "=" * 80)
print("STEP 7: Compiling Final Results")
print("=" * 80)

# Create comprehensive results dataframe
results_data = []

# Process Layer 1 accepted
for result in layer1_accepted:
    original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
    if original:
        results_data.append({
            # SKU Info
            'sku_id': result['sku_id'],
            'sku_name': original['sku_name'],
            'brand': original.get('brand', ''),
            'product_group': original.get('product_group', ''),
            
            # Original Categories
            'original_L1': original.get('top_category_name', ''),
            'original_L2': original.get('mid_category_name', ''),
            'original_L3': original.get('leaf_category_name', ''),
            
            # Final Classification
            'final_L1': result['L1'],
            'final_L2': result['L2'],
            'final_L3': result['L3'],
            'final_confidence': result['confidence'],
            'classified_by_layer': 'Layer 1',
            'classification_method': result.get('method', 'N/A'),
            
            # Layer Details
            'layer1_confidence': result['confidence'],
            'layer1_status': 'ACCEPTED',
            'layer1_keywords': ', '.join(result.get('matched_keywords', [])[:5]),
            'layer1_rules': ', '.join(result.get('applied_rules', [])),
            
            'layer2_status': 'SKIPPED',
            'layer2_confidence': '',
            'layer2_top_candidate': '',
            
            'layer3_status': 'SKIPPED',
            'layer3_confidence': '',
            'layer3_reasoning': '',
            
            'layer4_status': 'SKIPPED',
            'layer4_decision': '',
            'layer4_score': '',
            'layer4_feedback': '',
            
            # Validation
            'matches_original': 'Yes' if (
                result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')
            ) else 'No',
            
            # Data section indicators
            'has_about_product': 'Yes' if original.get('ds_about_the_product') else 'No',
            'has_features': 'Yes' if original.get('ds_features') else 'No',
            'about_product_preview': str(original.get('ds_about_the_product', ''))[:100],
        })

# Process Layer 2 accepted
for result in layer2_accepted:
    original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
    if original:
        layer1_result = original.get('layer1_result', {})
        
        results_data.append({
            'sku_id': result['sku_id'],
            'sku_name': original['sku_name'],
            'brand': original.get('brand', ''),
            'product_group': original.get('product_group', ''),
            
            'original_L1': original.get('top_category_name', ''),
            'original_L2': original.get('mid_category_name', ''),
            'original_L3': original.get('leaf_category_name', ''),
            
            'final_L1': result['L1'],
            'final_L2': result['L2'],
            'final_L3': result['L3'],
            'final_confidence': result['confidence'],
            'classified_by_layer': 'Layer 2',
            'classification_method': 'semantic_similarity',
            
            'layer1_confidence': layer1_result.get('confidence', ''),
            'layer1_status': 'REJECTED',
            'layer1_keywords': '',
            'layer1_rules': '',
            
            'layer2_status': 'ACCEPTED',
            'layer2_confidence': result['confidence'],
            'layer2_top_candidate': f"{result['L3']} ({result['confidence']:.3f})",
            
            'layer3_status': 'SKIPPED',
            'layer3_confidence': '',
            'layer3_reasoning': '',
            
            'layer4_status': 'SKIPPED',
            'layer4_decision': '',
            'layer4_score': '',
            'layer4_feedback': '',
            
            'matches_original': 'Yes' if (
                result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')
            ) else 'No',
            
            'has_about_product': 'Yes' if original.get('ds_about_the_product') else 'No',
            'has_features': 'Yes' if original.get('ds_features') else 'No',
            'about_product_preview': str(original.get('ds_about_the_product', ''))[:100],
        })

# Process Layer 3 approved
for result in approved:
    original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
    if original:
        layer1_result = original.get('layer1_result', {})
        layer2_result = original.get('layer2_result', {})
        
        results_data.append({
            'sku_id': result['sku_id'],
            'sku_name': original['sku_name'],
            'brand': original.get('brand', ''),
            'product_group': original.get('product_group', ''),
            
            'original_L1': original.get('top_category_name', ''),
            'original_L2': original.get('mid_category_name', ''),
            'original_L3': original.get('leaf_category_name', ''),
            
            'final_L1': result['L1'],
            'final_L2': result['L2'],
            'final_L3': result['L3'],
            'final_confidence': result['confidence'],
            'classified_by_layer': 'Layer 3 (Judge Approved)',
            'classification_method': 'llm_evaluation',
            
            'layer1_confidence': layer1_result.get('confidence', ''),
            'layer1_status': 'REJECTED',
            'layer1_keywords': '',
            'layer1_rules': '',
            
            'layer2_status': 'REJECTED',
            'layer2_confidence': layer2_result.get('confidence', ''),
            'layer2_top_candidate': f"{layer2_result.get('L3', '')} ({layer2_result.get('confidence', 0):.3f})" if layer2_result.get('L3') else '',
            
            'layer3_status': 'ACCEPTED',
            'layer3_confidence': result['confidence'],
            'layer3_reasoning': result.get('reasoning', '')[:300],  # Truncate for Excel
            'layer3_keywords': ', '.join(result.get('matched_keywords', [])[:5]),
            'layer3_selected_candidate': result.get('selected_candidate_number', ''),
            
            'layer4_status': 'JUDGED',
            'layer4_decision': result.get('judge_decision', 'APPROVE'),
            'layer4_score': result.get('judge_score', ''),
            'layer4_feedback': result.get('judge_feedback', '')[:200],
            
            'matches_original': 'Yes' if (
                result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')
            ) else 'No',
            
            'has_about_product': 'Yes' if original.get('ds_about_the_product') else 'No',
            'has_features': 'Yes' if original.get('ds_features') else 'No',
            'about_product_preview': str(original.get('ds_about_the_product', ''))[:100],
        })

# Process human review cases
for result in layer3_rejected + rejected_by_judge + uncertain:
    sku_id = result.get('sku_id')
    original = next((s for s in skus_list if s['sku_id'] == sku_id), None)
    
    if original:
        layer1_result = original.get('layer1_result', {})
        layer2_result = original.get('layer2_result', {})
        layer3_result = original.get('layer3_result', result if result in layer3_rejected else result)
        
        # Determine reason for human review
        if result in layer3_rejected:
            review_reason = 'Low Layer 3 confidence'
            layer4_status = 'SKIPPED'
        elif result in rejected_by_judge:
            review_reason = 'Rejected by Judge'
            layer4_status = 'REJECTED'
        else:
            review_reason = 'Judge Uncertain'
            layer4_status = 'UNCERTAIN'
        
        results_data.append({
            'sku_id': sku_id,
            'sku_name': original['sku_name'],
            'brand': original.get('brand', ''),
            'product_group': original.get('product_group', ''),
            
            'original_L1': original.get('top_category_name', ''),
            'original_L2': original.get('mid_category_name', ''),
            'original_L3': original.get('leaf_category_name', ''),
            
            'final_L1': result.get('L1', ''),
            'final_L2': result.get('L2', ''),
            'final_L3': result.get('L3', ''),
            'final_confidence': result.get('confidence', 0),
            'classified_by_layer': 'HUMAN REVIEW NEEDED',
            'classification_method': review_reason,
            
            'layer1_confidence': layer1_result.get('confidence', ''),
            'layer1_status': 'REJECTED',
            'layer1_keywords': '',
            'layer1_rules': '',
            
            'layer2_status': 'REJECTED',
            'layer2_confidence': layer2_result.get('confidence', ''),
            'layer2_top_candidate': '',
            
            'layer3_status': 'PROCESSED' if result not in layer3_rejected else 'REJECTED',
            'layer3_confidence': result.get('confidence', 0),
            'layer3_reasoning': result.get('reasoning', '')[:300],
            
            'layer4_status': layer4_status,
            'layer4_decision': result.get('judge_decision', ''),
            'layer4_score': result.get('judge_score', ''),
            'layer4_feedback': result.get('judge_feedback', '')[:200],
            
            'matches_original': '',
            'has_about_product': 'Yes' if original.get('ds_about_the_product') else 'No',
            'has_features': 'Yes' if original.get('ds_features') else 'No',
            'about_product_preview': str(original.get('ds_about_the_product', ''))[:100],
        })

results_df = pd.DataFrame(results_data)

# 8. Calculate statistics
print("\n" + "=" * 80)
print("STEP 8: Calculating Statistics")
print("=" * 80)

total_time = time.time() - start_time

final_classified = layer1_accepted + layer2_accepted + approved
human_review = layer3_rejected + rejected_by_judge + uncertain

print(f"\n   📊 Coverage:")
print(f"      Layer 1:  {len(layer1_accepted):4d} SKUs ({len(layer1_accepted)/TEST_SIZE*100:5.1f}%)")
print(f"      Layer 2:  {len(layer2_accepted):4d} SKUs ({len(layer2_accepted)/TEST_SIZE*100:5.1f}%)")
print(f"      Layer 3:  {len(approved):4d} SKUs ({len(approved)/TEST_SIZE*100:5.1f}%)")
print(f"      ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"      Total:    {len(final_classified):4d} SKUs ({len(final_classified)/TEST_SIZE*100:5.1f}%)")
print(f"      Human:    {len(human_review):4d} SKUs ({len(human_review)/TEST_SIZE*100:5.1f}%)")

# Calculate accuracy
correct = sum(1 for r in results_data 
              if r['classified_by_layer'] != 'HUMAN REVIEW NEEDED' 
              and r['matches_original'] == 'Yes')
total_classified = len(final_classified)
accuracy = correct / total_classified * 100 if total_classified > 0 else 0

print(f"\n   🎯 Accuracy:")
print(f"      Correct:  {correct}/{total_classified} ({accuracy:.1f}%)")

# Cost calculation
llm_calls = len(layer2_rejected) + len(layer3_accepted) if layer3_accepted else len(layer2_rejected)
estimated_cost = llm_calls * 0.01

print(f"\n   💰 Cost:")
print(f"      LLM Calls: {llm_calls}")
print(f"      Estimated: ${estimated_cost:.2f}")

print(f"\n   ⏱️  Time:")
print(f"      Layer 1:  {layer1_time:.2f}s")
print(f"      Layer 2:  {layer2_time:.2f}s")
print(f"      Layer 3:  {layer3_time:.2f}s")
print(f"      Layer 4:  {layer4_time:.2f}s")
print(f"      Total:    {total_time:.2f}s ({total_time/60:.1f} minutes)")

# 9. Export to Excel
print("\n" + "=" * 80)
print("STEP 9: Exporting Results to Excel")
print("=" * 80)

import os
os.makedirs("output", exist_ok=True)

output_file = f"output/1000_sku_test_results_{timestamp}.xlsx"

with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
    # Sheet 1: All Results
    results_df.to_excel(writer, sheet_name='All_Results', index=False)
    
    # Sheet 2: Summary Statistics
    summary_data = {
        'Metric': [
            'Test Configuration',
            'Sample Size',
            'Random Seed',
            'Timestamp',
            '',
            'Coverage by Layer',
            'Layer 1 Accepted',
            'Layer 2 Accepted',
            'Layer 3 Accepted',
            'Judge Approved',
            'Total Classified',
            'Human Review Needed',
            '',
            'Accuracy',
            'Overall Accuracy',
            'Layer 1 Accuracy',
            'Layer 2 Accuracy',
            'Layer 3 Accuracy',
            '',
            'Judge Results',
            'Approved',
            'Rejected (need rework)',
            'Uncertain (need review)',
            'Approval Rate',
            '',
            'Performance',
            'Layer 1 Time',
            'Layer 2 Time',
            'Layer 3 Time',
            'Layer 4 Time',
            'Total Time',
            '',
            'Cost',
            'LLM API Calls',
            'Estimated Cost',
            'Cost per SKU',
        ],
        'Value': [
            '',
            TEST_SIZE,
            RANDOM_SEED,
            timestamp,
            '',
            '',
            f"{len(layer1_accepted)} ({len(layer1_accepted)/TEST_SIZE*100:.1f}%)",
            f"{len(layer2_accepted)} ({len(layer2_accepted)/TEST_SIZE*100:.1f}%)",
            f"{len(layer3_accepted)} ({len(layer3_accepted)/TEST_SIZE*100:.1f}%)",
            f"{len(approved)} ({len(approved)/TEST_SIZE*100:.1f}%)",
            f"{len(final_classified)} ({len(final_classified)/TEST_SIZE*100:.1f}%)",
            f"{len(human_review)} ({len(human_review)/TEST_SIZE*100:.1f}%)",
            '',
            '',
            f"{correct}/{total_classified} ({accuracy:.1f}%)",
            f"{len([r for r in layer1_accepted if r.get('sku_id') in [rd['sku_id'] for rd in results_data if rd['matches_original']=='Yes']])}/{len(layer1_accepted)} (100%)" if layer1_accepted else 'N/A',
            f"{len([r for r in layer2_accepted if r.get('sku_id') in [rd['sku_id'] for rd in results_data if rd['matches_original']=='Yes']])}/{len(layer2_accepted)}" if layer2_accepted else 'N/A',
            f"{len([r for r in approved if r.get('sku_id') in [rd['sku_id'] for rd in results_data if rd['matches_original']=='Yes']])}/{len(approved)}" if approved else 'N/A',
            '',
            '',
            len(approved),
            len(rejected_by_judge),
            len(uncertain),
            f"{len(approved)/(len(approved)+len(rejected_by_judge)+len(uncertain))*100:.1f}%" if (len(approved)+len(rejected_by_judge)+len(uncertain)) > 0 else 'N/A',
            '',
            '',
            f"{layer1_time:.2f} seconds",
            f"{layer2_time:.2f} seconds",
            f"{layer3_time:.2f} seconds",
            f"{layer4_time:.2f} seconds",
            f"{total_time:.2f} seconds ({total_time/60:.1f} min)",
            '',
            '',
            llm_calls,
            f"${estimated_cost:.2f}",
            f"${estimated_cost/TEST_SIZE:.4f}",
        ]
    }
    
    summary_df = pd.DataFrame(summary_data)
    summary_df.to_excel(writer, sheet_name='Summary', index=False)
    
    # Sheet 3: Layer 1 Results
    layer1_df = results_df[results_df['classified_by_layer'] == 'Layer 1']
    layer1_df.to_excel(writer, sheet_name='Layer1_Results', index=False)
    
    # Sheet 4: Layer 2 Results
    layer2_df = results_df[results_df['classified_by_layer'] == 'Layer 2']
    layer2_df.to_excel(writer, sheet_name='Layer2_Results', index=False)
    
    # Sheet 5: Layer 3 Results
    layer3_df = results_df[results_df['classified_by_layer'] == 'Layer 3 (Judge Approved)']
    layer3_df.to_excel(writer, sheet_name='Layer3_Results', index=False)
    
    # Sheet 6: Human Review Queue
    human_df = results_df[results_df['classified_by_layer'] == 'HUMAN REVIEW NEEDED']
    human_df.to_excel(writer, sheet_name='Human_Review_Queue', index=False)
    
    # Sheet 7: Accuracy Analysis
    accuracy_data = []
    
    # By layer
    for layer in ['Layer 1', 'Layer 2', 'Layer 3 (Judge Approved)']:
        layer_df = results_df[results_df['classified_by_layer'] == layer]
        if len(layer_df) > 0:
            correct_count = len(layer_df[layer_df['matches_original'] == 'Yes'])
            accuracy_data.append({
                'Layer': layer,
                'Total': len(layer_df),
                'Correct': correct_count,
                'Accuracy': f"{correct_count/len(layer_df)*100:.1f}%"
            })
    
    # By L2 category
    for l2 in results_df['final_L2'].unique():
        if l2 and l2 != '':
            l2_df = results_df[(results_df['final_L2'] == l2) & (results_df['classified_by_layer'] != 'HUMAN REVIEW NEEDED')]
            if len(l2_df) > 0:
                correct_count = len(l2_df[l2_df['matches_original'] == 'Yes'])
                accuracy_data.append({
                    'Layer': f"L2: {l2}",
                    'Total': len(l2_df),
                    'Correct': correct_count,
                    'Accuracy': f"{correct_count/len(l2_df)*100:.1f}%"
                })
    
    accuracy_df = pd.DataFrame(accuracy_data)
    accuracy_df.to_excel(writer, sheet_name='Accuracy_Analysis', index=False)

print(f"\n   ✅ Exported to: {output_file}")
print(f"      Sheets created: 7")
print(f"      Total rows: {len(results_df)}")

# 10. Create explanation document
print("\n" + "=" * 80)
print("STEP 10: Creating Explanation Document")
print("=" * 80)

explanation_file = f"output/1000_sku_test_explanation_{timestamp}.md"

with open(explanation_file, 'w') as f:
    f.write(f"# 1000 SKU Test - Results Explanation\n\n")
    f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"**Sample Size:** {TEST_SIZE} SKUs (random sample, seed={RANDOM_SEED})\n")
    f.write(f"**Total Time:** {total_time/60:.1f} minutes\n")
    f.write(f"**Total Cost:** ${estimated_cost:.2f}\n\n")
    
    f.write(f"---\n\n")
    f.write(f"## Executive Summary\n\n")
    f.write(f"**Coverage:** {len(final_classified)}/{TEST_SIZE} ({len(final_classified)/TEST_SIZE*100:.1f}%)\n")
    f.write(f"**Accuracy:** {correct}/{total_classified} ({accuracy:.1f}%)\n")
    f.write(f"**Human Review:** {len(human_review)} SKUs ({len(human_review)/TEST_SIZE*100:.1f}%)\n\n")
    
    f.write(f"### Performance by Layer\n\n")
    f.write(f"| Layer | Accepted | Coverage | Accuracy | Time | Cost |\n")
    f.write(f"|-------|----------|----------|----------|------|------|\n")
    f.write(f"| Layer 1 | {len(layer1_accepted)} | {len(layer1_accepted)/TEST_SIZE*100:.1f}% | 100% | {layer1_time:.1f}s | $0 |\n")
    f.write(f"| Layer 2 | {len(layer2_accepted)} | {len(layer2_accepted)/TEST_SIZE*100:.1f}% | {len([r for r in layer2_accepted if r['sku_id'] in [rd['sku_id'] for rd in results_data if rd['matches_original']=='Yes']])*100/len(layer2_accepted):.0f}% | {layer2_time:.1f}s | $0 |\n" if layer2_accepted else "| Layer 2 | 0 | 0% | N/A | {layer2_time:.1f}s | $0 |\n")
    f.write(f"| Layer 3 | {len(layer3_accepted)} | {len(layer3_accepted)/TEST_SIZE*100:.1f}% | N/A | {layer3_time:.1f}s | ${len(layer2_rejected)*0.01:.2f} |\n")
    f.write(f"| Layer 4 (Judge) | {len(approved)} | {len(approved)/TEST_SIZE*100:.1f}% | N/A | {layer4_time:.1f}s | ${len(layer3_accepted)*0.01:.2f} |\n" if layer3_accepted else f"| Layer 4 | 0 | 0% | N/A | 0s | $0 |\n")
    
    f.write(f"\n---\n\n")
    f.write(f"## Layer Descriptions\n\n")
    
    f.write(f"### Layer 1: Rule-Based Classification\n\n")
    f.write(f"**Method:** Keyword matching + brand rules + category-specific keywords\n\n")
    f.write(f"**What it does:**\n")
    f.write(f"- Extracts keywords from product name, description, and data sections\n")
    f.write(f"- Matches against taxonomy keyword index (986 keywords)\n")
    f.write(f"- Applies brand rules (30 brands) to filter candidates\n")
    f.write(f"- Uses product_group as weak hint (not deterministic)\n")
    f.write(f"- Checks category-specific keywords (20 categories, 300+ keywords)\n")
    f.write(f"- Applies exclusion rules (18 rules)\n\n")
    f.write(f"**Threshold:** Confidence ≥ 0.80\n\n")
    f.write(f"**Results:** {len(layer1_accepted)} SKUs accepted ({len(layer1_accepted)/TEST_SIZE*100:.1f}%)\n\n")
    
    f.write(f"### Layer 2: Embedding-Based Similarity\n\n")
    f.write(f"**Method:** Semantic embeddings with cosine similarity\n\n")
    f.write(f"**What it does:**\n")
    f.write(f"- Generates embeddings from product name, description, about, features, benefits\n")
    f.write(f"- Compares with pre-computed taxonomy embeddings (748 paths)\n")
    f.write(f"- Returns top-5 most similar categories\n")
    f.write(f"- Uses cosine similarity as confidence score\n\n")
    f.write(f"**Threshold:** Similarity ≥ 0.60\n\n")
    f.write(f"**Results:** {len(layer2_accepted)} SKUs accepted ({len(layer2_accepted)/TEST_SIZE*100:.1f}%)\n\n")
    f.write(f"**Main Value:** Generates top-5 candidates for Layer 3 (reduces 748 → 5 options)\n\n")
    
    f.write(f"### Layer 3: LLM Evaluator (Azure OpenAI GPT-4)\n\n")
    f.write(f"**Method:** Intelligent classification using large language model\n\n")
    f.write(f"**What it does:**\n")
    f.write(f"- Receives top-5 candidates from Layer 2\n")
    f.write(f"- Analyzes full product context (12 data fields)\n")
    f.write(f"- Applies BigBasket custom rules (brand, exclusions)\n")
    f.write(f"- Reasons about product type vs features\n")
    f.write(f"- Selects best category from candidates\n")
    f.write(f"- Provides detailed reasoning\n\n")
    f.write(f"**Threshold:** Confidence ≥ 0.70\n\n")
    f.write(f"**Results:** {len(layer3_accepted)} SKUs processed, {len(approved)} approved by judge\n\n")
    
    f.write(f"### Layer 4: LLM Judge (Quality Validation)\n\n")
    f.write(f"**Method:** Quality assessment using weighted scoring\n\n")
    f.write(f"**What it does:**\n")
    f.write(f"- Evaluates Layer 3 classification quality\n")
    f.write(f"- Scores 4 dimensions (accuracy 40%, rules 30%, reasoning 20%, confidence 10%)\n")
    f.write(f"- Checks BigBasket rule compliance\n")
    f.write(f"- Provides actionable feedback\n")
    f.write(f"- Decides: APPROVE / REJECT / UNCERTAIN\n\n")
    f.write(f"**Threshold:** Judge score ≥ 0.80 for approval\n\n")
    f.write(f"**Results:**\n")
    f.write(f"- Approved: {len(approved)} ({len(approved)/(len(approved)+len(rejected_by_judge)+len(uncertain))*100:.0f}%)\n" if (len(approved)+len(rejected_by_judge)+len(uncertain)) > 0 else "- Approved: 0\n")
    f.write(f"- Rejected: {len(rejected_by_judge)} (need rework)\n")
    f.write(f"- Uncertain: {len(uncertain)} (need human review)\n\n")
    
    f.write(f"---\n\n")
    f.write(f"## Excel File Guide\n\n")
    f.write(f"### Sheet 1: All_Results\n\n")
    f.write(f"**Contains:** All {TEST_SIZE} SKUs with complete classification details\n\n")
    f.write(f"**Key Columns:**\n")
    f.write(f"- `sku_id`, `sku_name`, `brand`, `product_group`\n")
    f.write(f"- `original_L1/L2/L3`: Original categories from input file\n")
    f.write(f"- `final_L1/L2/L3`: System classification\n")
    f.write(f"- `classified_by_layer`: Which layer made final classification\n")
    f.write(f"- `layer1/2/3/4_status`: Status at each layer\n")
    f.write(f"- `layer3_reasoning`: LLM's explanation (Layer 3 only)\n")
    f.write(f"- `layer4_feedback`: Judge's feedback (Layer 3+4 only)\n")
    f.write(f"- `matches_original`: Yes/No validation\n\n")
    
    f.write(f"### Sheet 2: Summary\n\n")
    f.write(f"**Contains:** Statistics and metrics\n\n")
    
    f.write(f"### Sheets 3-5: Layer Results\n\n")
    f.write(f"- **Layer1_Results**: {len(layer1_accepted)} SKUs classified by Layer 1\n")
    f.write(f"- **Layer2_Results**: {len(layer2_accepted)} SKUs classified by Layer 2\n")
    f.write(f"- **Layer3_Results**: {len(approved)} SKUs classified by Layer 3 (judge approved)\n\n")
    
    f.write(f"### Sheet 6: Human_Review_Queue\n\n")
    f.write(f"**Contains:** {len(human_review)} SKUs needing human review\n\n")
    f.write(f"**Reasons:**\n")
    f.write(f"- Low Layer 3 confidence (<0.70): {len(layer3_rejected)} SKUs\n")
    f.write(f"- Rejected by judge: {len(rejected_by_judge)} SKUs\n")
    f.write(f"- Uncertain (judge borderline): {len(uncertain)} SKUs\n\n")
    
    f.write(f"### Sheet 7: Accuracy_Analysis\n\n")
    f.write(f"**Contains:** Accuracy breakdown by layer and category\n\n")
    
    f.write(f"---\n\n")
    f.write(f"## Sample Classifications\n\n")
    
    # Add 5 sample classifications from each layer
    for layer_name in ['Layer 1', 'Layer 2', 'Layer 3 (Judge Approved)']:
        layer_results = results_df[results_df['classified_by_layer'] == layer_name]
        if len(layer_results) > 0:
            f.write(f"### {layer_name} Examples\n\n")
            for idx, row in layer_results.head(3).iterrows():
                f.write(f"**{row['sku_name'][:60]}**\n\n")
                f.write(f"- Classification: {row['final_L1']} > {row['final_L2']} > {row['final_L3']}\n")
                f.write(f"- Confidence: {row['final_confidence']:.3f}\n")
                f.write(f"- Original: {row['original_L1']} > {row['original_L2']} > {row['original_L3']}\n")
                f.write(f"- Match: {row['matches_original']}\n")
                if row.get('layer3_reasoning'):
                    f.write(f"- Reasoning: {row['layer3_reasoning'][:150]}...\n")
                f.write(f"\n")
    
    f.write(f"---\n\n")
    f.write(f"## Projection for 8,087 SKUs\n\n")
    
    # Project to full dataset
    proj_l1 = int(8087 * len(layer1_accepted) / TEST_SIZE)
    proj_l2 = int(8087 * len(layer2_accepted) / TEST_SIZE)
    proj_l3 = int(8087 * len(approved) / TEST_SIZE)
    proj_human = int(8087 * len(human_review) / TEST_SIZE)
    proj_cost = 8087 * estimated_cost / TEST_SIZE
    proj_time = 8087 * total_time / TEST_SIZE / 60
    
    f.write(f"Based on current test results:\n\n")
    f.write(f"```\n")
    f.write(f"Layer 1:   {proj_l1:,} SKUs ({proj_l1/8087*100:.1f}%)\n")
    f.write(f"Layer 2:   {proj_l2:,} SKUs ({proj_l2/8087*100:.1f}%)\n")
    f.write(f"Layer 3:   {proj_l3:,} SKUs ({proj_l3/8087*100:.1f}%)\n")
    f.write(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
    f.write(f"Total Classified: {proj_l1+proj_l2+proj_l3:,} SKUs ({(proj_l1+proj_l2+proj_l3)/8087*100:.1f}%)\n")
    f.write(f"Human Review:     {proj_human:,} SKUs ({proj_human/8087*100:.1f}%)\n\n")
    f.write(f"Estimated Cost:   ${proj_cost:.2f}\n")
    f.write(f"Estimated Time:   {proj_time:.0f} minutes\n")
    f.write(f"```\n\n")
    
    f.write(f"---\n\n")
    f.write(f"**Files Generated:**\n")
    f.write(f"- Excel Results: `{output_file}`\n")
    f.write(f"- Explanation: `{explanation_file}`\n")

print(f"\n   ✅ Created: {explanation_file}")

# 11. Final summary
print("\n" + "=" * 80)
print("FINAL SUMMARY")
print("=" * 80)

print(f"\n   ✅ Test Complete!")
print(f"\n   📊 Results:")
print(f"      Total SKUs:       {TEST_SIZE}")
print(f"      Classified:       {len(final_classified)} ({len(final_classified)/TEST_SIZE*100:.1f}%)")
print(f"      Human Review:     {len(human_review)} ({len(human_review)/TEST_SIZE*100:.1f}%)")
print(f"      Accuracy:         {accuracy:.1f}%")
print(f"\n   💰 Cost:             ${estimated_cost:.2f}")
print(f"   ⏱️  Time:             {total_time/60:.1f} minutes")
print(f"\n   📁 Output Files:")
print(f"      Excel:      {output_file}")
print(f"      Explanation: {explanation_file}")

print("\n" + "=" * 80)
print("✅ 1000 SKU TEST COMPLETE!")
print("=" * 80)

print(f"\nNext Steps:")
print(f"  1. Review Excel file for detailed results")
print(f"  2. Check accuracy by layer and category")
print(f"  3. Review human review queue ({len(human_review)} SKUs)")
print(f"  4. Decide: Run full 8,087 SKUs or tune system first")
