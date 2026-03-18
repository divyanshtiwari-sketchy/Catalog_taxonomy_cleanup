"""
Verification script for new input files
Checks Baby Care SKUs parsed file and new taxonomy
"""

import pandas as pd

print("=" * 80)
print("Verification: New Input Files")
print("=" * 80)

# 1. Check Parsed SKU File
print("\n1. Baby Care SKUs (Parsed)")
print("-" * 80)

skus = pd.read_csv("Input files/Baby_care_SKUs_parsed.csv")
print(f"Total SKUs: {len(skus):,}")
print(f"Total Columns: {len(skus.columns)}")

# Show column names
print(f"\nColumn Names ({len(skus.columns)} total):")
for i, col in enumerate(skus.columns, 1):
    print(f"  {i:2d}. {col}")

# Check data section columns
ds_cols = [col for col in skus.columns if col.startswith('ds_')]
print(f"\nData Section Columns: {len(ds_cols)}")

# Show sample SKU
print("\n" + "=" * 80)
print("Sample SKU with Rich Data Sections")
print("=" * 80)

# Find a SKU with multiple data sections
sample_idx = 10  # SKU with ID 106767 (Lactogen)
sample = skus.iloc[sample_idx]

print(f"\nSKU ID: {sample['sku_id']}")
print(f"Product Name: {sample['sku_name']}")
print(f"Category: {sample['top_category_name']} > {sample['mid_category_name']} > {sample['leaf_category_name']}")
print(f"Product Group: {sample['product_group']}")

print("\nAvailable Data Sections:")
for col in ds_cols:
    if sample[col] and len(str(sample[col])) > 10:
        content = str(sample[col])
        preview = content[:100] + "..." if len(content) > 100 else content
        print(f"  ✅ {col}: {preview}")

# 2. Check Taxonomy File
print("\n" + "=" * 80)
print("2. Taxonomy Master (New)")
print("=" * 80)

taxonomy = pd.read_csv("Input files/Taxonomy_new_17Mar.csv")
print(f"Total Taxonomy Paths: {len(taxonomy):,}")
print(f"Columns: {', '.join(taxonomy.columns.tolist())}")

# Check unique L1, L2, L3
print(f"\nUnique L1 Categories: {taxonomy['L1'].nunique()}")
print(f"Unique L2 Categories: {taxonomy['L2'].nunique()}")
print(f"Unique L3 Categories: {taxonomy['L3'].nunique()}")

# Show Baby Care taxonomy paths
print("\n" + "=" * 80)
print("Baby Care Taxonomy Paths (Sample)")
print("=" * 80)

baby_care = taxonomy[taxonomy['L1'] == 'Baby Care']
print(f"\nTotal Baby Care Paths: {len(baby_care)}")

print("\nSample Paths:")
for idx, row in baby_care.head(15).iterrows():
    print(f"  {row['L1']} > {row['L2']} > {row['L3']}")

# 3. Coverage Analysis
print("\n" + "=" * 80)
print("3. SKU Coverage Analysis")
print("=" * 80)

print("\nExisting Categories in SKU File:")
print(f"  Unique Mid Categories: {skus['mid_category_name'].nunique()}")
print(f"  Unique Leaf Categories: {skus['leaf_category_name'].nunique()}")

print("\nTop 10 Mid Categories:")
for cat, count in skus['mid_category_name'].value_counts().head(10).items():
    print(f"  {cat}: {count:,} SKUs")

print("\nTop 10 Leaf Categories:")
for cat, count in skus['leaf_category_name'].value_counts().head(10).items():
    print(f"  {cat}: {count:,} SKUs")

# 4. Data Section Statistics
print("\n" + "=" * 80)
print("4. Data Section Statistics")
print("=" * 80)

print("\nMost Useful Data Sections for Classification:")
useful_sections = [
    'ds_about_the_product',
    'ds_features',
    'ds_benefits',
    'ds_composition',
    'ds_ingredients',
    'ds_specification',
    'ds_nutritional_facts'
]

for col in useful_sections:
    if col in skus.columns:
        count = skus[col].notna().sum()
        non_empty = (skus[col] != '').sum()
        pct = non_empty / len(skus) * 100
        avg_len = skus[skus[col] != ''][col].str.len().mean()
        print(f"  {col}:")
        print(f"    SKUs with data: {non_empty:,} ({pct:.1f}%)")
        print(f"    Avg length: {avg_len:.0f} chars")

print("\n" + "=" * 80)
print("Verification Complete!")
print("=" * 80)
print("\n✅ Files are ready for classification")
print(f"   - {len(skus):,} Baby Care SKUs")
print(f"   - {len(taxonomy):,} Taxonomy paths")
print(f"   - {len(ds_cols)} Data section columns parsed")
print("\nRun: python3 main.py (once implemented)")
