"""
Batch Classification with Progress Tracking and Internet Resilience

⚠️ IMPORTANT: This is the MVP version using simple Python loops.
   For production deployment, migrate to LangGraph orchestration.
   See LANGGRAPH_MIGRATION_REMINDER.md for details.

Implements all improvements:
1. Full reasoning columns (no truncation)
2. source_sku_id included
3. BigBasket URL column
4. Batch processing (50 items) with pause/resume on internet failure
5. Real-time progress in terminal
6. Rework loop (Layer 3 ↔ Layer 4, up to 3 attempts)

Current Limitations (will be fixed with LangGraph):
- No checkpointing (can't resume from crash)
- Sequential processing (no parallelization)
- Manual state management
"""

import pandas as pd
import time
import os
import requests
from datetime import datetime
from classifiers import RuleBasedClassifier, EmbeddingClassifier, LLMEvaluator, LLMJudge
from config import settings

# Configuration
BATCH_SIZE = 50  # Process 50 SKUs at a time
TEST_SIZE = 1000  # Total SKUs to process (set to None for all)
RANDOM_SEED = 42
MAX_INTERNET_RETRIES = 3
RETRY_DELAY = 30  # seconds

print("=" * 80)
print("BATCH CLASSIFICATION SYSTEM - IMPROVED")
print("=" * 80)

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"\n📊 Configuration:")
print(f"   Total SKUs: {TEST_SIZE if TEST_SIZE else 'ALL (8,087)'}")
print(f"   Batch Size: {BATCH_SIZE}")
print(f"   Random Seed: {RANDOM_SEED}")
print(f"   Max Internet Retries: {MAX_INTERNET_RETRIES}")
print(f"   Timestamp: {timestamp}")


def check_internet_connection(test_url="https://www.google.com", timeout=5):
    """
    Check if internet connection is available
    """
    try:
        response = requests.get(test_url, timeout=timeout)
        return response.status_code == 200
    except:
        return False


def wait_for_internet():
    """
    Wait for internet connection to resume
    """
    print("\n   ⚠️  No internet connection detected!")
    print("   Waiting for connection to resume...")
    
    retry_count = 0
    while retry_count < MAX_INTERNET_RETRIES:
        print(f"   Retry {retry_count + 1}/{MAX_INTERNET_RETRIES} in {RETRY_DELAY} seconds...")
        time.sleep(RETRY_DELAY)
        
        if check_internet_connection():
            print("   ✅ Internet connection restored!")
            return True
        
        retry_count += 1
    
    print(f"   ❌ Failed to restore internet after {MAX_INTERNET_RETRIES} attempts")
    return False


# Create output directory
os.makedirs("output", exist_ok=True)

# Load data
print("\n" + "=" * 80)
print("LOADING DATA")
print("=" * 80)

taxonomy_df = pd.read_csv(settings.TAXONOMY_FILE)
skus_df = pd.read_csv(settings.INCOMING_SKUS_FILE)

print(f"   Total available SKUs: {len(skus_df):,}")
print(f"   Taxonomy paths: {len(taxonomy_df)}")

# Select SKUs
if TEST_SIZE:
    sample_skus_df = skus_df.sample(n=TEST_SIZE, random_state=RANDOM_SEED)
    print(f"   ✅ Randomly selected {TEST_SIZE} SKUs")
else:
    sample_skus_df = skus_df
    print(f"   ✅ Processing ALL {len(skus_df)} SKUs")

# Initialize layers
print("\n" + "=" * 80)
print("INITIALIZING LAYERS")
print("=" * 80)

layer1 = RuleBasedClassifier(taxonomy_df)
layer2 = EmbeddingClassifier(taxonomy_df)
layer3 = LLMEvaluator()
layer4 = LLMJudge()

# Prepare for batch processing
skus_list = sample_skus_df.to_dict('records')
total_skus = len(skus_list)
num_batches = (total_skus + BATCH_SIZE - 1) // BATCH_SIZE

print(f"\n   Total SKUs: {total_skus}")
print(f"   Batch Size: {BATCH_SIZE}")
print(f"   Number of Batches: {num_batches}")

# Storage for results
all_results = []
batch_stats = []

# Start processing
print("\n" + "=" * 80)
print("BATCH PROCESSING STARTED")
print("=" * 80)

start_time = time.time()

for batch_num in range(num_batches):
    batch_start_idx = batch_num * BATCH_SIZE
    batch_end_idx = min((batch_num + 1) * BATCH_SIZE, total_skus)
    batch_skus = skus_list[batch_start_idx:batch_end_idx]
    batch_size = len(batch_skus)
    
    print(f"\n{'='*80}")
    print(f"BATCH {batch_num + 1}/{num_batches} - SKUs {batch_start_idx + 1} to {batch_end_idx}")
    print(f"{'='*80}")
    
    batch_start_time = time.time()
    
    # Layer 1
    print(f"\n   🔄 Layer 1: Processing {batch_size} SKUs...")
    l1_accepted, l1_rejected = layer1.classify_batch(batch_skus)
    print(f"      ✅ Accepted: {len(l1_accepted)} | ❌ Rejected: {len(l1_rejected)}")
    
    # Layer 2
    if l1_rejected:
        print(f"\n   🔄 Layer 2: Processing {len(l1_rejected)} SKUs...")
        l2_accepted, l2_rejected = layer2.classify_batch(l1_rejected)
        print(f"      ✅ Accepted: {len(l2_accepted)} | ❌ Rejected: {len(l2_rejected)}")
    else:
        l2_accepted, l2_rejected = [], []
    
    # Layer 3 (with internet check before LLM calls)
    if l2_rejected:
        print(f"\n   🔄 Layer 3: Processing {len(l2_rejected)} SKUs via Azure OpenAI...")
        
        # Check internet before calling LLM
        if not check_internet_connection():
            if not wait_for_internet():
                print(f"   ❌ Skipping Layer 3 for this batch (no internet)")
                l3_accepted, l3_rejected = [], l2_rejected
            else:
                l3_accepted, l3_rejected = layer3.classify_batch(l2_rejected)
        else:
            l3_accepted, l3_rejected = layer3.classify_batch(l2_rejected)
        
        if l3_accepted or l3_rejected:
            print(f"      ✅ Accepted: {len(l3_accepted)} | ❌ Rejected: {len(l3_rejected)}")
    else:
        l3_accepted, l3_rejected = [], []
    
    # Layer 4 (with internet check and rework loop)
    if l3_accepted:
        print(f"\n   🔄 Layer 4: Judging {len(l3_accepted)} classifications...")
        
        # Check internet
        if not check_internet_connection():
            if not wait_for_internet():
                print(f"   ❌ Skipping Layer 4 for this batch (no internet)")
                approved, rejected_by_judge, uncertain = [], [], l3_accepted
            else:
                # Prepare tuples for judging
                layer3_tuples = [(next((s for s in skus_list if s['sku_id'] == r['sku_id']), None), r) 
                                for r in l3_accepted]
                layer3_tuples = [(s, r) for s, r in layer3_tuples if s is not None]
                
                # Initial judge evaluation
                judge_results = layer4.evaluate_batch(layer3_tuples)
                approved = judge_results['approved']
                rejected_by_judge = judge_results['rejected']
                uncertain = judge_results['uncertain']
                
                # 🔄 REWORK LOOP (up to 3 attempts)
                if rejected_by_judge and settings.ENABLE_REWORK_LOOP:
                    print(f"\n   🔄 Rework Loop: {len(rejected_by_judge)} SKUs rejected by judge")
                    
                    for max_attempt in range(1, settings.MAX_REWORK_ATTEMPTS + 1):
                        if not rejected_by_judge:
                            break  # All fixed!
                        
                        print(f"      Rework Attempt {max_attempt}/{settings.MAX_REWORK_ATTEMPTS}:")
                        
                        # Check internet before rework
                        if not check_internet_connection():
                            if not wait_for_internet():
                                print(f"         ❌ No internet - skipping rework")
                                break
                        
                        reworked_results = []
                        still_rejected = []
                        
                        for rejected_result in rejected_by_judge:
                            sku_data = next((s for s in skus_list if s['sku_id'] == rejected_result['sku_id']), None)
                            if not sku_data:
                                still_rejected.append(rejected_result)
                                continue
                            
                            # Rework with judge feedback
                            reworked = layer3.classify_with_feedback(
                                sku_data=sku_data,
                                previous_result=rejected_result,
                                judge_feedback=rejected_result.get('judge_feedback', ''),
                                violated_rules=rejected_result.get('violated_rules', []),
                                suggested_improvements=rejected_result.get('suggested_improvements', ''),
                                rework_attempt=max_attempt
                            )
                            
                            # Re-evaluate with judge
                            judge_result = layer4.evaluate(sku_data, reworked)
                            
                            if judge_result['decision'] == 'APPROVE' and judge_result['judge_score'] >= settings.JUDGE_APPROVAL_THRESHOLD:
                                # Success! Add to approved
                                reworked['judge_decision'] = judge_result['decision']
                                reworked['judge_score'] = judge_result['judge_score']
                                reworked['judge_feedback'] = judge_result['feedback']
                                reworked['judge_evaluation'] = judge_result.get('evaluation', {})
                                reworked['rework_success'] = True
                                reworked_results.append(reworked)
                            else:
                                # Still rejected or uncertain
                                reworked['judge_decision'] = judge_result['decision']
                                reworked['judge_score'] = judge_result['judge_score']
                                reworked['judge_feedback'] = judge_result['feedback']
                                reworked['violated_rules'] = judge_result.get('violated_rules', [])
                                reworked['suggested_improvements'] = judge_result.get('suggested_improvements', '')
                                still_rejected.append(reworked)
                        
                        # Update lists
                        if reworked_results:
                            approved.extend(reworked_results)
                            print(f"         ✅ Fixed: {len(reworked_results)} SKUs")
                        
                        rejected_by_judge = still_rejected
                        
                        if still_rejected:
                            print(f"         ❌ Still rejected: {len(still_rejected)} SKUs")
                        else:
                            print(f"         🎉 All SKUs approved after rework!")
                            break
                    
                    # After all rework attempts
                    if rejected_by_judge:
                        print(f"      ⚠️  {len(rejected_by_judge)} SKUs still rejected after {settings.MAX_REWORK_ATTEMPTS} attempts → Human review")
        else:
            layer3_tuples = [(next((s for s in skus_list if s['sku_id'] == r['sku_id']), None), r) 
                            for r in l3_accepted]
            layer3_tuples = [(s, r) for s, r in layer3_tuples if s is not None]
            
            # Initial judge evaluation
            judge_results = layer4.evaluate_batch(layer3_tuples)
            approved = judge_results['approved']
            rejected_by_judge = judge_results['rejected']
            uncertain = judge_results['uncertain']
            
            # 🔄 REWORK LOOP (up to 3 attempts)
            if rejected_by_judge and settings.ENABLE_REWORK_LOOP:
                print(f"\n   🔄 Rework Loop: {len(rejected_by_judge)} SKUs rejected by judge")
                
                for max_attempt in range(1, settings.MAX_REWORK_ATTEMPTS + 1):
                    if not rejected_by_judge:
                        break  # All fixed!
                    
                    print(f"      Rework Attempt {max_attempt}/{settings.MAX_REWORK_ATTEMPTS}:")
                    
                    # Check internet before rework
                    if not check_internet_connection():
                        if not wait_for_internet():
                            print(f"         ❌ No internet - skipping rework")
                            break
                    
                    reworked_results = []
                    still_rejected = []
                    
                    for rejected_result in rejected_by_judge:
                        sku_data_item = next((s for s in skus_list if s['sku_id'] == rejected_result['sku_id']), None)
                        if not sku_data_item:
                            still_rejected.append(rejected_result)
                            continue
                        
                        # Rework with judge feedback
                        reworked = layer3.classify_with_feedback(
                            sku_data=sku_data_item,
                            previous_result=rejected_result,
                            judge_feedback=rejected_result.get('judge_feedback', ''),
                            violated_rules=rejected_result.get('violated_rules', []),
                            suggested_improvements=rejected_result.get('suggested_improvements', ''),
                            rework_attempt=max_attempt
                        )
                        
                        # Re-evaluate with judge
                        judge_result = layer4.evaluate(sku_data_item, reworked)
                        
                        if judge_result['decision'] == 'APPROVE' and judge_result['judge_score'] >= settings.JUDGE_APPROVAL_THRESHOLD:
                            # Success! Add to approved
                            reworked['judge_decision'] = judge_result['decision']
                            reworked['judge_score'] = judge_result['judge_score']
                            reworked['judge_feedback'] = judge_result['feedback']
                            reworked['judge_evaluation'] = judge_result.get('evaluation', {})
                            reworked['rework_success'] = True
                            reworked_results.append(reworked)
                        else:
                            # Still rejected or uncertain
                            reworked['judge_decision'] = judge_result['decision']
                            reworked['judge_score'] = judge_result['judge_score']
                            reworked['judge_feedback'] = judge_result['feedback']
                            reworked['violated_rules'] = judge_result.get('violated_rules', [])
                            reworked['suggested_improvements'] = judge_result.get('suggested_improvements', '')
                            still_rejected.append(reworked)
                    
                    # Update lists
                    if reworked_results:
                        approved.extend(reworked_results)
                        print(f"         ✅ Fixed: {len(reworked_results)} SKUs")
                    
                    rejected_by_judge = still_rejected
                    
                    if still_rejected:
                        print(f"         ❌ Still rejected: {len(still_rejected)} SKUs")
                    else:
                        print(f"         🎉 All SKUs approved after rework!")
                        break
                
                # After all rework attempts
                if rejected_by_judge:
                    print(f"      ⚠️  {len(rejected_by_judge)} SKUs still rejected after {settings.MAX_REWORK_ATTEMPTS} attempts → Human review")
        
        if approved or rejected_by_judge or uncertain:
            print(f"      ✅ Final: Approved: {len(approved)} | Rejected: {len(rejected_by_judge)} | Uncertain: {len(uncertain)}")
    else:
        approved, rejected_by_judge, uncertain = [], [], []
    
    # Compile batch results
    batch_classified = len(l1_accepted) + len(l2_accepted) + len(approved)
    batch_human_review = len(l3_rejected) + len(rejected_by_judge) + len(uncertain)
    batch_time = time.time() - batch_start_time
    
    batch_stats.append({
        'batch_num': batch_num + 1,
        'batch_size': batch_size,
        'layer1': len(l1_accepted),
        'layer2': len(l2_accepted),
        'layer3': len(approved),
        'human_review': batch_human_review,
        'time': batch_time
    })
    
    # Create results for this batch
    for result in l1_accepted + l2_accepted + approved:
        original = next((s for s in batch_skus if s['sku_id'] == result['sku_id']), None)
        if original:
            # Build BigBasket URL
            source_sku_id = original.get('source_sku_id', '')
            bb_url = f"https://www.bigbasket.com/pd/{source_sku_id}" if source_sku_id else "N/A"
            
            all_results.append({
                # SKU Identifiers
                'sku_id': result['sku_id'],
                'source_sku_id': source_sku_id,  # ⭐ ADDED
                'bigbasket_url': bb_url,  # ⭐ ADDED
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
                'final_confidence': round(result['confidence'], 4),
                'classified_by_layer': result.get('classified_by', 'Unknown'),
                
                # Layer 1 Details
                'layer1_status': 'ACCEPTED' if result in l1_accepted else 'REJECTED',
                'layer1_confidence': round(result.get('confidence', 0), 4) if result in l1_accepted else '',
                'layer1_keywords': ', '.join(result.get('matched_keywords', [])[:10]) if result in l1_accepted else '',
                'layer1_rules_applied': ', '.join(result.get('applied_rules', [])) if result in l1_accepted else '',
                
                # Layer 2 Details  
                'layer2_status': 'ACCEPTED' if result in l2_accepted else ('REJECTED' if result not in l1_accepted else 'SKIPPED'),
                'layer2_confidence': round(result.get('confidence', 0), 4) if result in l2_accepted else '',
                'layer2_top_candidate': f"{result.get('L3', '')} ({result.get('confidence', 0):.3f})" if result in l2_accepted else '',
                
                # Layer 3 Details (FULL reasoning - no truncation) ⭐ FIXED
                'layer3_status': 'ACCEPTED' if result in approved else ('REJECTED' if result not in l1_accepted + l2_accepted else 'SKIPPED'),
                'layer3_confidence': round(result.get('confidence', 0), 4) if result in approved else '',
                'layer3_reasoning_full': result.get('reasoning', '') if result in approved else '',  # ⭐ FULL TEXT
                'layer3_keywords': ', '.join(result.get('matched_keywords', [])[:10]) if result in approved else '',
                'layer3_selected_candidate': result.get('selected_candidate_number', '') if result in approved else '',
                
                # Layer 4 Details (FULL feedback - no truncation) ⭐ FIXED
                'layer4_status': 'APPROVED' if result in approved else 'SKIPPED',
                'layer4_decision': result.get('judge_decision', '') if result in approved else '',
                'layer4_score': round(result.get('judge_score', 0), 4) if result in approved else '',
                'layer4_feedback_full': result.get('judge_feedback', '') if result in approved else '',  # ⭐ FULL TEXT
                'layer4_accuracy_score': result.get('judge_evaluation', {}).get('accuracy_score', '') if result in approved else '',
                'layer4_rule_compliance': result.get('judge_evaluation', {}).get('rule_compliance_score', '') if result in approved else '',
                'layer4_reasoning_quality': result.get('judge_evaluation', {}).get('reasoning_quality_score', '') if result in approved else '',
                
                # Rework tracking
                'rework_attempts': result.get('rework_attempt', 0),
                'rework_success': 'Yes' if result.get('rework_success') else 'No',
                'changes_made_in_rework': result.get('changes_made', '') if result.get('rework_attempt') else '',
                
                # Validation
                'matches_original': 'Yes' if (
                    result['L1'] == original.get('top_category_name') and
                    result['L2'] == original.get('mid_category_name') and
                    result['L3'] == original.get('leaf_category_name')
                ) else 'No',
                
                # Data Quality Indicators
                'has_about_product': 'Yes' if original.get('ds_about_the_product') else 'No',
                'has_features': 'Yes' if original.get('ds_features') else 'No',
                'has_composition': 'Yes' if original.get('ds_composition') else 'No',
                'about_product_preview': str(original.get('ds_about_the_product', ''))[:150],
            })
    
    # Process human review cases
    for result in l3_rejected + rejected_by_judge + uncertain:
        sku_id = result.get('sku_id')
        original = next((s for s in batch_skus if s['sku_id'] == sku_id), None)
        
        if original:
            # Determine review reason
            if result in l3_rejected:
                review_reason = 'Low Layer 3 Confidence'
                layer4_status = 'SKIPPED'
            elif result in rejected_by_judge:
                review_reason = 'Rejected by Judge'
                layer4_status = 'REJECTED'
            else:
                review_reason = 'Judge Uncertain'
                layer4_status = 'UNCERTAIN'
            
            source_sku_id = original.get('source_sku_id', '')
            bb_url = f"https://www.bigbasket.com/pd/{source_sku_id}" if source_sku_id else "N/A"
            
            all_results.append({
                'sku_id': sku_id,
                'source_sku_id': source_sku_id,
                'bigbasket_url': bb_url,
                'sku_name': original['sku_name'],
                'brand': original.get('brand', ''),
                'product_group': original.get('product_group', ''),
                
                'original_L1': original.get('top_category_name', ''),
                'original_L2': original.get('mid_category_name', ''),
                'original_L3': original.get('leaf_category_name', ''),
                
                'final_L1': result.get('L1', ''),
                'final_L2': result.get('L2', ''),
                'final_L3': result.get('L3', ''),
                'final_confidence': round(result.get('confidence', 0), 4),
                'classified_by_layer': 'HUMAN REVIEW NEEDED',
                
                'layer1_status': 'REJECTED',
                'layer1_confidence': '',
                'layer1_keywords': '',
                'layer1_rules_applied': '',
                
                'layer2_status': 'REJECTED',
                'layer2_confidence': '',
                'layer2_top_candidate': '',
                
                'layer3_status': 'PROCESSED' if result not in l3_rejected else 'REJECTED',
                'layer3_confidence': round(result.get('confidence', 0), 4),
                'layer3_reasoning_full': result.get('reasoning', ''),  # FULL
                'layer3_keywords': ', '.join(result.get('matched_keywords', [])[:10]),
                'layer3_selected_candidate': result.get('selected_candidate_number', ''),
                
                'layer4_status': layer4_status,
                'layer4_decision': result.get('judge_decision', ''),
                'layer4_score': round(result.get('judge_score', 0), 4) if result.get('judge_score') else '',
                'layer4_feedback_full': result.get('judge_feedback', ''),  # FULL
                'layer4_accuracy_score': result.get('judge_evaluation', {}).get('accuracy_score', ''),
                'layer4_rule_compliance': result.get('judge_evaluation', {}).get('rule_compliance_score', ''),
                'layer4_reasoning_quality': result.get('judge_evaluation', {}).get('reasoning_quality_score', ''),
                
                # Rework tracking
                'rework_attempts': result.get('rework_attempt', 0),
                'rework_success': 'No' if result in rejected_by_judge else 'N/A',
                'changes_made_in_rework': result.get('changes_made', ''),
                
                'matches_original': '',
                'has_about_product': 'Yes' if original.get('ds_about_the_product') else 'No',
                'has_features': 'Yes' if original.get('ds_features') else 'No',
                'has_composition': 'Yes' if original.get('ds_composition') else 'No',
                'about_product_preview': str(original.get('ds_about_the_product', ''))[:150],
            })
    
    # Batch summary
    batch_time = time.time() - batch_start_time
    elapsed_time = time.time() - start_time
    
    print(f"\n   📊 Batch {batch_num + 1} Summary:")
    print(f"      Classified: {batch_classified}")
    print(f"      Human Review: {batch_human_review}")
    print(f"      Batch Time: {batch_time:.1f}s")
    print(f"      Elapsed Total: {elapsed_time/60:.1f} min")
    print(f"      Progress: {batch_end_idx}/{total_skus} SKUs ({batch_end_idx/total_skus*100:.1f}%)")
    
    # ETA calculation
    avg_time_per_sku = elapsed_time / batch_end_idx
    remaining_skus = total_skus - batch_end_idx
    eta_seconds = remaining_skus * avg_time_per_sku
    print(f"      ETA: {eta_seconds/60:.1f} minutes remaining")

# Final statistics
print("\n" + "=" * 80)
print("COMPILATION & EXPORT")
print("=" * 80)

results_df = pd.DataFrame(all_results)

# Calculate final statistics
final_classified = results_df[results_df['classified_by_layer'] != 'HUMAN REVIEW NEEDED']
human_review = results_df[results_df['classified_by_layer'] == 'HUMAN REVIEW NEEDED']

layer1_count = len(results_df[results_df['classified_by_layer'].str.contains('Layer 1', na=False)])
layer2_count = len(results_df[results_df['classified_by_layer'].str.contains('Layer 2', na=False)])
layer3_count = len(results_df[results_df['classified_by_layer'].str.contains('Layer 3', na=False)])

# Accuracy
correct = len(final_classified[final_classified['matches_original'] == 'Yes'])
total_classified = len(final_classified)
accuracy = correct / total_classified * 100 if total_classified > 0 else 0

total_time = time.time() - start_time

print(f"\n   ✅ Results compiled: {len(results_df)} SKUs")
print(f"   📊 Coverage: {total_classified}/{total_skus} ({total_classified/total_skus*100:.1f}%)")
print(f"   🎯 Accuracy: {correct}/{total_classified} ({accuracy:.1f}%)")
print(f"   ⏱️  Total Time: {total_time/60:.1f} minutes")

# Export to Excel
print(f"\n   📝 Exporting to Excel...")

output_file = f"output/batch_classification_results_{timestamp}.xlsx"

with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
    # Sheet 1: All Results (with full reasoning columns)
    results_df.to_excel(writer, sheet_name='All_Results', index=False)
    
    # Sheet 2: Summary
    summary_df = pd.DataFrame({
        'Metric': [
            'Configuration',
            'Total SKUs Processed',
            'Batch Size',
            'Random Seed',
            'Timestamp',
            '',
            'Coverage by Layer',
            'Layer 1',
            'Layer 2',
            'Layer 3 (Judge Approved)',
            'Total Classified',
            'Human Review Needed',
            '',
            'Accuracy',
            'Overall',
            'Layer 1',
            'Layer 2',
            'Layer 3',
            '',
            'Performance',
            'Total Time',
            'Average per SKU',
            'Layer 3 LLM Calls',
            'Layer 4 Judge Calls',
            '',
            'Judge Results',
            'Approved (1st attempt)',
            'Approved after rework',
            'Total Approved',
            'Rejected (after all attempts)',
            'Uncertain',
            '',
            'Rework Statistics',
            'Rework enabled',
            'Max rework attempts',
            'Total rework attempts',
            'Rework success rate',
        ],
        'Value': [
            '',
            total_skus,
            BATCH_SIZE,
            RANDOM_SEED,
            timestamp,
            '',
            '',
            f"{layer1_count} ({layer1_count/total_skus*100:.1f}%)",
            f"{layer2_count} ({layer2_count/total_skus*100:.1f}%)",
            f"{layer3_count} ({layer3_count/total_skus*100:.1f}%)",
            f"{total_classified} ({total_classified/total_skus*100:.1f}%)",
            f"{len(human_review)} ({len(human_review)/total_skus*100:.1f}%)",
            '',
            '',
            f"{correct}/{total_classified} ({accuracy:.1f}%)",
            f"{len(final_classified[final_classified['classified_by_layer'].str.contains('Layer 1', na=False) & (final_classified['matches_original']=='Yes')])}/{layer1_count}" if layer1_count > 0 else 'N/A',
            f"{len(final_classified[final_classified['classified_by_layer'].str.contains('Layer 2', na=False) & (final_classified['matches_original']=='Yes')])}/{layer2_count}" if layer2_count > 0 else 'N/A',
            f"{len(final_classified[final_classified['classified_by_layer'].str.contains('Layer 3', na=False) & (final_classified['matches_original']=='Yes')])}/{layer3_count}" if layer3_count > 0 else 'N/A',
            '',
            '',
            f"{total_time/60:.1f} minutes",
            f"{total_time/total_skus:.2f} seconds",
            len(l2_rejected) if l2_rejected else 0,
            len(l3_accepted) if l3_accepted else 0,
            '',
            '',
            len([r for r in approved if r.get('rework_attempt', 0) == 0]) if approved else 0,
            len([r for r in approved if r.get('rework_attempt', 0) > 0]) if approved else 0,
            len(approved) if approved else 0,
            len(rejected_by_judge) if rejected_by_judge else 0,
            len(uncertain) if uncertain else 0,
            '',
            '',
            'Yes' if settings.ENABLE_REWORK_LOOP else 'No',
            settings.MAX_REWORK_ATTEMPTS,
            sum(r.get('rework_attempt', 0) for r in approved) if approved else 0,
            f"{len([r for r in approved if r.get('rework_success')])*100 / len([r for r in approved if r.get('rework_attempt', 0) > 0]):.1f}%" if approved and any(r.get('rework_attempt', 0) > 0 for r in approved) else 'N/A',
        ]
    })
    summary_df.to_excel(writer, sheet_name='Summary', index=False)
    
    # Sheet 3-5: By Layer
    results_df[results_df['classified_by_layer'].str.contains('Layer 1', na=False)].to_excel(writer, sheet_name='Layer1_Results', index=False)
    results_df[results_df['classified_by_layer'].str.contains('Layer 2', na=False)].to_excel(writer, sheet_name='Layer2_Results', index=False)
    results_df[results_df['classified_by_layer'].str.contains('Layer 3', na=False)].to_excel(writer, sheet_name='Layer3_Results', index=False)
    
    # Sheet 6: Human Review
    human_review.to_excel(writer, sheet_name='Human_Review_Queue', index=False)
    
    # Sheet 7: Batch Statistics
    pd.DataFrame(batch_stats).to_excel(writer, sheet_name='Batch_Statistics', index=False)
    
    # Sheet 8: Rework Statistics (NEW)
    if approved:
        rework_data = []
        
        for result in approved:
            if result.get('rework_attempt', 0) > 0:
                original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
                rework_data.append({
                    'sku_id': result['sku_id'],
                    'sku_name': original['sku_name'] if original else '',
                    'rework_attempts': result.get('rework_attempt', 0),
                    'final_L3': result['L3'],
                    'final_confidence': result['confidence'],
                    'rework_success': 'Yes',
                    'changes_made': result.get('changes_made', ''),
                    'final_judge_score': result.get('judge_score', ''),
                    'judge_feedback': result.get('judge_feedback', '')[:500]
                })
        
        if rework_data:
            rework_df = pd.DataFrame(rework_data)
            rework_df.to_excel(writer, sheet_name='Rework_Success_Cases', index=False)
    
    # Sheet 9: Failed Rework Cases (still rejected after 3 attempts)
    if rejected_by_judge:
        failed_rework_data = []
        
        for result in rejected_by_judge:
            if result.get('rework_attempt', 0) > 0:
                original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
                failed_rework_data.append({
                    'sku_id': result['sku_id'],
                    'sku_name': original['sku_name'] if original else '',
                    'rework_attempts': result.get('rework_attempt', 0),
                    'attempted_L3': result['L3'],
                    'final_confidence': result['confidence'],
                    'final_judge_score': result.get('judge_score', ''),
                    'judge_feedback': result.get('judge_feedback', ''),
                    'violated_rules': ', '.join(result.get('violated_rules', [])),
                    'suggested_improvements': result.get('suggested_improvements', '')
                })
        
        if failed_rework_data:
            failed_df = pd.DataFrame(failed_rework_data)
            failed_df.to_excel(writer, sheet_name='Failed_Rework_Cases', index=False)

print(f"   ✅ Excel file created: {output_file}")
print(f"      Sheets: 7")
print(f"      Columns: {len(results_df.columns)}")

# Create explanation file
explanation_file = f"output/batch_classification_explanation_{timestamp}.md"
with open(explanation_file, 'w') as f:
    f.write(f"# Batch Classification Results - Explanation\n\n")
    f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"**Total SKUs:** {total_skus}\n")
    f.write(f"**Batch Size:** {BATCH_SIZE}\n")
    f.write(f"**Total Time:** {total_time/60:.1f} minutes\n\n")
    f.write(f"## Results Summary\n\n")
    f.write(f"- **Coverage:** {total_classified}/{total_skus} ({total_classified/total_skus*100:.1f}%)\n")
    f.write(f"- **Accuracy:** {correct}/{total_classified} ({accuracy:.1f}%)\n")
    f.write(f"- **Human Review:** {len(human_review)} SKUs ({len(human_review)/total_skus*100:.1f}%)\n\n")
    f.write(f"## Improvements Implemented\n\n")
    f.write(f"1. ✅ **Full reasoning columns** - No truncation in layer3_reasoning_full and layer4_feedback_full\n")
    f.write(f"2. ✅ **source_sku_id column** - Original SKU ID included\n")
    f.write(f"3. ✅ **BigBasket URL column** - Format: https://www.bigbasket.com/pd/{{source_sku_id}}\n")
    f.write(f"4. ✅ **Batch processing** - Processes {BATCH_SIZE} SKUs at a time\n")
    f.write(f"5. ✅ **Internet resilience** - Pauses and retries on connection loss\n")
    f.write(f"6. ✅ **Real-time progress** - Shows progress for each batch in terminal\n\n")

print(f"   ✅ Explanation created: {explanation_file}")

print("\n" + "=" * 80)
print("✅ BATCH CLASSIFICATION COMPLETE!")
print("=" * 80)

print(f"\n   📊 Final Statistics:")
print(f"      Total SKUs:       {total_skus}")
print(f"      Classified:       {total_classified} ({total_classified/total_skus*100:.1f}%)")
print(f"      Human Review:     {len(human_review)} ({len(human_review)/total_skus*100:.1f}%)")
print(f"      Accuracy:         {accuracy:.1f}%")
print(f"      Total Time:       {total_time/60:.1f} minutes")
print(f"\n   📁 Output Files:")
print(f"      {output_file}")
print(f"      {explanation_file}")
