"""
Analyze Layer 2 similarity scores to understand threshold
"""

import pandas as pd
from classifiers.layer1_rules import RuleBasedClassifier
from classifiers.layer2_embeddings import EmbeddingClassifier

print("=" * 80)
print("Layer 2: Similarity Score Analysis")
print("=" * 80)

# Load data
taxonomy_df = pd.read_csv("Input files/Taxonomy_new_17Mar.csv")
skus_df = pd.read_csv("Input files/Baby_care_SKUs_parsed.csv")
sample_skus_df = skus_df.sample(n=100, random_state=42)

# Initialize
layer1 = RuleBasedClassifier(taxonomy_df)
layer2 = EmbeddingClassifier(taxonomy_df)

# Run Layer 1
skus_list = sample_skus_df.to_dict('records')
layer1_accepted, layer1_rejected = layer1.classify_batch(skus_list)

print(f"\nLayer 1 rejected {len(layer1_rejected)} SKUs")
print(f"Analyzing their Layer 2 similarity scores...\n")

# Analyze Layer 2 scores for rejected SKUs
similarity_scores = []

for sku in layer1_rejected[:20]:  # Analyze first 20
    result = layer2.classify_sku(sku, return_candidates=True)
    
    top_similarity = result['confidence']
    similarity_scores.append(top_similarity)
    
    print(f"SKU: {sku['sku_name'][:50]}")
    print(f"  Top similarity: {top_similarity:.4f}")
    print(f"  Top match: {result['L3']}")
    print(f"  Original: {sku.get('leaf_category_name', 'N/A')}")
    
    # Show top 3 candidates
    if result.get('top_5_candidates'):
        print(f"  Top 3:")
        for j, cand in enumerate(result['top_5_candidates'][:3], 1):
            match_indicator = "✓" if cand['L3'] == sku.get('leaf_category_name') else " "
            print(f"    {j}. {match_indicator} {cand['L3'][:40]:<40} ({cand['similarity']:.4f})")
    print()

# Statistics
import numpy as np
print("=" * 80)
print("Similarity Score Statistics")
print("=" * 80)
print(f"\nMax score: {max(similarity_scores):.4f}")
print(f"Min score: {min(similarity_scores):.4f}")
print(f"Mean score: {np.mean(similarity_scores):.4f}")
print(f"Median score: {np.median(similarity_scores):.4f}")

# Score distribution
bins = [0, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 1.0]
hist, _ = np.histogram(similarity_scores, bins=bins)

print(f"\nScore Distribution:")
for i in range(len(bins)-1):
    count = hist[i]
    pct = count / len(similarity_scores) * 100
    print(f"  {bins[i]:.2f} - {bins[i+1]:.2f}: {count} SKUs ({pct:.1f}%)")

print(f"\nRecommended Threshold:")
if max(similarity_scores) < 0.75:
    recommended = round(np.percentile(similarity_scores, 75), 2)
    print(f"  Current: 0.75 (too high - no SKUs pass!)")
    print(f"  Recommended: {recommended} (75th percentile)")
    print(f"  This would accept ~25% of Layer 1 rejects")
