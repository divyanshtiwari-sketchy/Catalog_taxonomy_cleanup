"""
Export Layer 1 Classification Results to Excel
Creates a detailed spreadsheet with all classification results and metadata
"""

import pandas as pd
from classifiers.layer1_rules import RuleBasedClassifier
from config import settings

print("=" * 80)
print("Layer 1 Results Export to Excel")
print("=" * 80)

# 1. Load data
print("\n1. Loading Data...")
taxonomy_df = pd.read_csv(settings.TAXONOMY_FILE)
print(f"   Taxonomy: {len(taxonomy_df)} paths")

skus_df = pd.read_csv(settings.INCOMING_SKUS_FILE)
print(f"   Total SKUs: {len(skus_df)}")

# 2. Initialize classifier
print("\n2. Initializing Layer 1 Classifier...")
classifier = RuleBasedClassifier(taxonomy_df)

# 3. Determine SKUs to process
num_skus = settings.NUM_SKUS_TO_PROCESS or len(skus_df)
offset = settings.START_ROW_OFFSET

print(f"\n3. Processing SKUs...")
print(f"   Offset: {offset}")
print(f"   Count: {num_skus}")
print(f"   Range: rows {offset} to {offset + num_skus}")
print(f"   Selection: {'SEQUENTIAL (first N rows)' if offset == 0 else 'SEQUENTIAL from offset'}")

# Select SKUs
selected_skus_df = skus_df.iloc[offset:offset + num_skus].copy()
print(f"   Selected: {len(selected_skus_df)} SKUs")

# 4. Classify all selected SKUs
print("\n4. Classifying SKUs...")
skus_list = selected_skus_df.to_dict('records')
accepted, rejected = classifier.classify_batch(skus_list)

print(f"   ✅ Accepted: {len(accepted)} SKUs ({len(accepted)/len(skus_list)*100:.1f}%)")
print(f"   ❌ Rejected: {len(rejected)} SKUs ({len(rejected)/len(skus_list)*100:.1f}%)")

# 5. Create results dataframe
print("\n5. Creating Results DataFrame...")

results_data = []

# Add accepted classifications
for result in accepted:
    # Find original SKU data
    original_sku = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
    
    results_data.append({
        # SKU Info
        'sku_id': result['sku_id'],
        'sku_name': original_sku['sku_name'] if original_sku else '',
        'sku_description': original_sku.get('sku_description', ''),
        'brand': original_sku.get('brand', ''),
        'product_group': original_sku.get('product_group', ''),
        'parent_product_group': original_sku.get('parent_product_group', ''),
        
        # Original Categories (from input file)
        'original_L1': original_sku.get('top_category_name', ''),
        'original_L2': original_sku.get('mid_category_name', ''),
        'original_L3': original_sku.get('leaf_category_name', ''),
        
        # Layer 1 Classification
        'layer1_L1': result['L1'],
        'layer1_L2': result['L2'],
        'layer1_L3': result['L3'],
        'layer1_confidence': result['confidence'],
        'layer1_status': 'ACCEPTED',
        'layer1_method': result['method'],
        
        # Match Details
        'matched_keywords': ', '.join(result.get('matched_keywords', [])),
        'applied_rules': ', '.join(result.get('applied_rules', [])),
        'category_keyword_matches': result.get('category_keyword_matches', 0),
        
        # Data Section Indicators
        'has_about_product': 'Yes' if original_sku.get('ds_about_the_product') else 'No',
        'has_features': 'Yes' if original_sku.get('ds_features') else 'No',
        'has_composition': 'Yes' if original_sku.get('ds_composition') else 'No',
        'has_nutritional_facts': 'Yes' if original_sku.get('ds_nutritional_facts') else 'No',
        
        # Validation
        'classification_matches_original': 'Yes' if (
            result['L1'] == original_sku.get('top_category_name') and
            result['L2'] == original_sku.get('mid_category_name') and
            result['L3'] == original_sku.get('leaf_category_name')
        ) else 'No',
    })

# Add rejected classifications
for sku in rejected:
    layer1_result = sku.get('layer1_result', {})
    
    results_data.append({
        # SKU Info
        'sku_id': sku['sku_id'],
        'sku_name': sku['sku_name'],
        'sku_description': sku.get('sku_description', ''),
        'brand': sku.get('brand', ''),
        'product_group': sku.get('product_group', ''),
        'parent_product_group': sku.get('parent_product_group', ''),
        
        # Original Categories
        'original_L1': sku.get('top_category_name', ''),
        'original_L2': sku.get('mid_category_name', ''),
        'original_L3': sku.get('leaf_category_name', ''),
        
        # Layer 1 Classification (attempted)
        'layer1_L1': layer1_result.get('L1', ''),
        'layer1_L2': layer1_result.get('L2', ''),
        'layer1_L3': layer1_result.get('L3', ''),
        'layer1_confidence': layer1_result.get('confidence', 0),
        'layer1_status': 'REJECTED (needs Layer 2)',
        'layer1_method': layer1_result.get('method', ''),
        
        # Match Details
        'matched_keywords': ', '.join(layer1_result.get('matched_keywords', [])),
        'applied_rules': ', '.join(layer1_result.get('applied_rules', [])),
        'category_keyword_matches': layer1_result.get('category_keyword_matches', 0),
        
        # Data Section Indicators
        'has_about_product': 'Yes' if sku.get('ds_about_the_product') else 'No',
        'has_features': 'Yes' if sku.get('ds_features') else 'No',
        'has_composition': 'Yes' if sku.get('ds_composition') else 'No',
        'has_nutritional_facts': 'Yes' if sku.get('ds_nutritional_facts') else 'No',
        
        # Validation
        'classification_matches_original': '',  # No classification yet
    })

results_df = pd.DataFrame(results_data)

# 6. Create summary sheet
print("\n6. Creating Summary Statistics...")

summary_data = {
    'Metric': [
        'Total SKUs Processed',
        'Accepted by Layer 1',
        'Rejected by Layer 1',
        'Layer 1 Coverage',
        'Average Confidence (Accepted)',
        'High Confidence (>= 0.95)',
        'Medium Confidence (0.85-0.95)',
        'Low Confidence (< 0.85)',
        '',
        'Classification by Method',
        '  - Product Group Rule',
        '  - Keyword Matching',
        '',
        'Top L2 Categories',
    ],
    'Value': [
        len(skus_list),
        len(accepted),
        len(rejected),
        f"{len(accepted)/len(skus_list)*100:.1f}%",
        f"{sum(r['confidence'] for r in accepted) / len(accepted):.3f}" if accepted else "N/A",
        len([r for r in accepted if r['confidence'] >= 0.95]),
        len([r for r in accepted if 0.85 <= r['confidence'] < 0.95]),
        len(rejected),
        '',
        '',
        len([r for r in accepted if r['method'] == 'product_group_rule']),
        len([r for r in accepted if r['method'] == 'keyword_matching']),
        '',
        '',
    ]
}

# Add top L2 categories to summary
if accepted:
    l2_counts = {}
    for result in accepted:
        l2 = result['L2']
        l2_counts[l2] = l2_counts.get(l2, 0) + 1
    
    for l2, count in sorted(l2_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
        summary_data['Metric'].append(f'  - {l2}')
        summary_data['Value'].append(count)

summary_df = pd.DataFrame(summary_data)

# 7. Create distribution sheet
print("\n7. Creating Distribution Analysis...")

distribution_data = []

# By L2 category
l2_distribution = results_df[results_df['layer1_status'] == 'ACCEPTED']['layer1_L2'].value_counts()
for l2, count in l2_distribution.items():
    distribution_data.append({
        'Category_Level': 'L2',
        'Category_Name': l2,
        'Count': count,
        'Percentage': f"{count/len(accepted)*100:.1f}%"
    })

# By L3 category
l3_distribution = results_df[results_df['layer1_status'] == 'ACCEPTED']['layer1_L3'].value_counts()
for l3, count in l3_distribution.head(15).items():
    distribution_data.append({
        'Category_Level': 'L3',
        'Category_Name': l3,
        'Count': count,
        'Percentage': f"{count/len(accepted)*100:.1f}%"
    })

distribution_df = pd.DataFrame(distribution_data)

# 8. Export to Excel
print("\n8. Exporting to Excel...")

output_file = "output/layer1_results.xlsx"

# Create output directory if it doesn't exist
import os
os.makedirs("output", exist_ok=True)

with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
    # Sheet 1: Detailed Results
    results_df.to_excel(writer, sheet_name='Layer1_Results', index=False)
    
    # Sheet 2: Summary
    summary_df.to_excel(writer, sheet_name='Summary', index=False)
    
    # Sheet 3: Distribution
    distribution_df.to_excel(writer, sheet_name='Distribution', index=False)
    
    # Sheet 4: Accepted Only
    accepted_df = results_df[results_df['layer1_status'] == 'ACCEPTED']
    accepted_df.to_excel(writer, sheet_name='Accepted', index=False)
    
    # Sheet 5: Rejected Only
    rejected_df = results_df[results_df['layer1_status'].str.contains('REJECTED')]
    rejected_df.to_excel(writer, sheet_name='Rejected_Need_Layer2', index=False)

print(f"   ✅ Exported to: {output_file}")

# 9. Print summary
print("\n" + "=" * 80)
print("Export Summary")
print("=" * 80)

print(f"\n📊 Results exported to: {output_file}")
print(f"\n   Sheets created:")
print(f"   1. Layer1_Results       - All {len(results_df)} SKUs with detailed info")
print(f"   2. Summary              - Statistics and metrics")
print(f"   3. Distribution         - L2/L3 category breakdown")
print(f"   4. Accepted             - {len(accepted)} accepted classifications")
print(f"   5. Rejected_Need_Layer2 - {len(rejected)} SKUs for Layer 2")

print(f"\n   Columns in results:")
print(f"   - SKU information (6 columns)")
print(f"   - Original categories (3 columns)")
print(f"   - Layer 1 classification (6 columns)")
print(f"   - Match details (3 columns)")
print(f"   - Data section indicators (4 columns)")
print(f"   - Validation (1 column)")
print(f"   Total: {len(results_df.columns)} columns")

print("\n" + "=" * 80)
print("Selection Method Analysis")
print("=" * 80)

print(f"\n⚠️  IMPORTANT: SKU Selection is SEQUENTIAL, not random")
print(f"\n   Current selection:")
print(f"   - Offset: {offset} (START_ROW_OFFSET in config/settings.py)")
print(f"   - Count: {num_skus} (NUM_SKUS_TO_PROCESS in config/settings.py)")
print(f"   - Method: First {num_skus} rows from the CSV (rows {offset}-{offset+num_skus})")

print(f"\n   To use random sampling:")
print(f"   1. Modify the script to use: skus_df.sample(n=100, random_state=42)")
print(f"   2. Or set random row indices in settings")

print(f"\n   To process different batches:")
print(f"   - First 100:  START_ROW_OFFSET=0,    NUM_SKUS_TO_PROCESS=100")
print(f"   - Next 100:   START_ROW_OFFSET=100,  NUM_SKUS_TO_PROCESS=100")
print(f"   - Random 100: Use random sampling instead")
print(f"   - All SKUs:   NUM_SKUS_TO_PROCESS=None")

print("\n" + "=" * 80)
print("✅ DONE! Open the Excel file to view results:")
print(f"   {output_file}")
print("=" * 80)
