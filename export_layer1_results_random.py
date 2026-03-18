"""
Export Layer 1 Classification Results with RANDOM Sampling
Creates a detailed spreadsheet with random sample of SKUs
"""

import pandas as pd
from classifiers.layer1_rules import RuleBasedClassifier
from config import settings

print("=" * 80)
print("Layer 1 Results Export (RANDOM SAMPLING)")
print("=" * 80)

# Configuration
SAMPLE_SIZE = 100  # Number of SKUs to randomly sample
RANDOM_SEED = 42   # For reproducibility (same random sample each run)

# 1. Load data
print("\n1. Loading Data...")
taxonomy_df = pd.read_csv(settings.TAXONOMY_FILE)
print(f"   Taxonomy: {len(taxonomy_df)} paths")

skus_df = pd.read_csv(settings.INCOMING_SKUS_FILE)
print(f"   Total SKUs Available: {len(skus_df)}")

# 2. Random sampling
print(f"\n2. Random Sampling...")
print(f"   Sample Size: {SAMPLE_SIZE}")
print(f"   Random Seed: {RANDOM_SEED} (for reproducibility)")

selected_skus_df = skus_df.sample(n=SAMPLE_SIZE, random_state=RANDOM_SEED)
print(f"   ✅ Randomly selected {len(selected_skus_df)} SKUs")

# Show sample distribution by category
print(f"\n   Sample Distribution (Original Categories):")
mid_cat_dist = selected_skus_df['mid_category_name'].value_counts()
for cat, count in mid_cat_dist.head(5).items():
    print(f"      {cat}: {count} SKUs")

# 3. Initialize classifier
print("\n3. Initializing Layer 1 Classifier...")
classifier = RuleBasedClassifier(taxonomy_df)

# 4. Classify
print("\n4. Classifying Random Sample...")
skus_list = selected_skus_df.to_dict('records')
accepted, rejected = classifier.classify_batch(skus_list)

print(f"   ✅ Accepted: {len(accepted)} SKUs ({len(accepted)/len(skus_list)*100:.1f}%)")
print(f"   ❌ Rejected: {len(rejected)} SKUs ({len(rejected)/len(skus_list)*100:.1f}%)")

# 5. Create results dataframe
print("\n5. Creating Results DataFrame...")

results_data = []

# Add accepted classifications
for result in accepted:
    original_sku = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
    
    results_data.append({
        # SKU Info
        'sku_id': result['sku_id'],
        'sku_name': original_sku['sku_name'] if original_sku else '',
        'sku_description': original_sku.get('sku_description', ''),
        'brand': original_sku.get('brand', ''),
        'product_group': original_sku.get('product_group', ''),
        
        # Original Categories
        'original_L1': original_sku.get('top_category_name', ''),
        'original_L2': original_sku.get('mid_category_name', ''),
        'original_L3': original_sku.get('leaf_category_name', ''),
        
        # Layer 1 Classification
        'layer1_L1': result['L1'],
        'layer1_L2': result['L2'],
        'layer1_L3': result['L3'],
        'layer1_confidence': round(result['confidence'], 3),
        'layer1_status': 'ACCEPTED',
        'layer1_method': result['method'],
        
        # Comparison
        'L1_match': '✓' if result['L1'] == original_sku.get('top_category_name') else '✗',
        'L2_match': '✓' if result['L2'] == original_sku.get('mid_category_name') else '✗',
        'L3_match': '✓' if result['L3'] == original_sku.get('leaf_category_name') else '✗',
        'full_match': '✓' if (
            result['L1'] == original_sku.get('top_category_name') and
            result['L2'] == original_sku.get('mid_category_name') and
            result['L3'] == original_sku.get('leaf_category_name')
        ) else '✗',
        
        # Match Details
        'matched_keywords': ', '.join(result.get('matched_keywords', [])[:5]),
        'applied_rules': ', '.join(result.get('applied_rules', [])),
        'category_keyword_matches': result.get('category_keyword_matches', 0),
        
        # Data Section Preview (first 100 chars)
        'about_product_preview': str(original_sku.get('ds_about_the_product', ''))[:100],
        'features_preview': str(original_sku.get('ds_features', ''))[:100],
    })

# Add rejected
for sku in rejected:
    layer1_result = sku.get('layer1_result', {})
    
    results_data.append({
        'sku_id': sku['sku_id'],
        'sku_name': sku['sku_name'],
        'sku_description': sku.get('sku_description', ''),
        'brand': sku.get('brand', ''),
        'product_group': sku.get('product_group', ''),
        
        'original_L1': sku.get('top_category_name', ''),
        'original_L2': sku.get('mid_category_name', ''),
        'original_L3': sku.get('leaf_category_name', ''),
        
        'layer1_L1': layer1_result.get('L1', ''),
        'layer1_L2': layer1_result.get('L2', ''),
        'layer1_L3': layer1_result.get('L3', ''),
        'layer1_confidence': round(layer1_result.get('confidence', 0), 3),
        'layer1_status': 'REJECTED',
        'layer1_method': layer1_result.get('method', ''),
        
        'L1_match': '',
        'L2_match': '',
        'L3_match': '',
        'full_match': '',
        
        'matched_keywords': ', '.join(layer1_result.get('matched_keywords', [])[:5]),
        'applied_rules': ', '.join(layer1_result.get('applied_rules', [])),
        'category_keyword_matches': layer1_result.get('category_keyword_matches', 0),
        
        'about_product_preview': str(sku.get('ds_about_the_product', ''))[:100],
        'features_preview': str(sku.get('ds_features', ''))[:100],
    })

results_df = pd.DataFrame(results_data)

# 6. Calculate accuracy
print("\n6. Calculating Accuracy...")

if accepted:
    # Compare Layer 1 classification vs original
    exact_matches = len([r for r in results_data 
                         if r['layer1_status'] == 'ACCEPTED' and r['full_match'] == '✓'])
    
    l1_matches = len([r for r in results_data 
                      if r['layer1_status'] == 'ACCEPTED' and r['L1_match'] == '✓'])
    l2_matches = len([r for r in results_data 
                      if r['layer1_status'] == 'ACCEPTED' and r['L2_match'] == '✓'])
    l3_matches = len([r for r in results_data 
                      if r['layer1_status'] == 'ACCEPTED' and r['L3_match'] == '✓'])
    
    print(f"   L1 Accuracy: {l1_matches}/{len(accepted)} ({l1_matches/len(accepted)*100:.1f}%)")
    print(f"   L2 Accuracy: {l2_matches}/{len(accepted)} ({l2_matches/len(accepted)*100:.1f}%)")
    print(f"   L3 Accuracy: {l3_matches}/{len(accepted)} ({l3_matches/len(accepted)*100:.1f}%)")
    print(f"   Full Match:  {exact_matches}/{len(accepted)} ({exact_matches/len(accepted)*100:.1f}%)")

# 7. Export to Excel (with random sampling note)
print("\n7. Exporting to Excel...")

output_file = "output/layer1_results_random_sample.xlsx"

with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
    # Sheet 1: Detailed Results
    results_df.to_excel(writer, sheet_name='Layer1_Results', index=False)
    
    # Sheet 2: Summary
    summary_data = {
        'Metric': [
            '⚠️ SAMPLING METHOD',
            'Random Seed',
            'Sample Size',
            'Population Size',
            '',
            'Total SKUs Processed',
            'Accepted by Layer 1',
            'Rejected by Layer 1',
            'Layer 1 Coverage',
            '',
            'Accuracy (vs Original)',
            'L1 Accuracy',
            'L2 Accuracy',
            'L3 Accuracy',
            'Full Path Match',
            '',
            'Average Confidence',
            'High Confidence (>= 0.95)',
        ],
        'Value': [
            'RANDOM SAMPLING',
            RANDOM_SEED,
            SAMPLE_SIZE,
            len(skus_df),
            '',
            len(skus_list),
            len(accepted),
            len(rejected),
            f"{len(accepted)/len(skus_list)*100:.1f}%",
            '',
            '',
            f"{l1_matches}/{len(accepted)} ({l1_matches/len(accepted)*100:.1f}%)" if accepted else 'N/A',
            f"{l2_matches}/{len(accepted)} ({l2_matches/len(accepted)*100:.1f}%)" if accepted else 'N/A',
            f"{l3_matches}/{len(accepted)} ({l3_matches/len(accepted)*100:.1f}%)" if accepted else 'N/A',
            f"{exact_matches}/{len(accepted)} ({exact_matches/len(accepted)*100:.1f}%)" if accepted else 'N/A',
            '',
            f"{sum(r['confidence'] for r in accepted) / len(accepted):.3f}" if accepted else "N/A",
            len([r for r in accepted if r['confidence'] >= 0.95]),
        ]
    }
    
    summary_df = pd.DataFrame(summary_data)
    summary_df.to_excel(writer, sheet_name='Summary', index=False)
    
    # Sheet 3: Distribution
    distribution_data = []
    
    if accepted:
        l2_dist = results_df[results_df['layer1_status'] == 'ACCEPTED']['layer1_L2'].value_counts()
        for l2, count in l2_dist.items():
            distribution_data.append({
                'Level': 'L2',
                'Category': l2,
                'Count': count,
                'Percentage': f"{count/len(accepted)*100:.1f}%"
            })
        
        l3_dist = results_df[results_df['layer1_status'] == 'ACCEPTED']['layer1_L3'].value_counts()
        for l3, count in l3_dist.head(15).items():
            distribution_data.append({
                'Level': 'L3',
                'Category': l3,
                'Count': count,
                'Percentage': f"{count/len(accepted)*100:.1f}%"
            })
    
    distribution_df = pd.DataFrame(distribution_data)
    distribution_df.to_excel(writer, sheet_name='Distribution', index=False)
    
    # Sheet 4: Accepted
    accepted_df = results_df[results_df['layer1_status'] == 'ACCEPTED'].copy()
    accepted_df.to_excel(writer, sheet_name='Accepted', index=False)
    
    # Sheet 5: Rejected
    rejected_df = results_df[results_df['layer1_status'] == 'REJECTED'].copy()
    rejected_df.to_excel(writer, sheet_name='Rejected_Need_Layer2', index=False)
    
    # Sheet 6: Mismatches (where Layer 1 differs from original)
    if accepted:
        mismatches_df = accepted_df[accepted_df['full_match'] == '✗'].copy()
        mismatches_df.to_excel(writer, sheet_name='Mismatches', index=False)

print(f"   ✅ Exported to: {output_file}")

print("\n" + "=" * 80)
print("✅ DONE!")
print("=" * 80)
print(f"\n📊 Excel file created: {output_file}")
print(f"\n   Contains {len(results_df)} SKUs (RANDOM SAMPLE)")
print(f"   Random seed: {RANDOM_SEED} (change for different sample)")
print("\n   Sheets:")
print("   1. Layer1_Results       - All results with comparisons")
print("   2. Summary              - Accuracy and coverage metrics")
print("   3. Distribution         - Category breakdown")
print("   4. Accepted             - Successfully classified")
print("   5. Rejected_Need_Layer2 - Low confidence SKUs")
print("   6. Mismatches           - Where Layer 1 ≠ Original")
