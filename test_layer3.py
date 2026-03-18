"""
Test Layer 3: LLM Evaluator
Note: Requires OpenAI or Gemini API key in .env file
"""

import pandas as pd
from classifiers.layer1_rules import RuleBasedClassifier
from classifiers.layer2_embeddings import EmbeddingClassifier
from classifiers.layer3_llm_evaluator import LLMEvaluator
from config import settings

print("=" * 80)
print("Layer 3: LLM Evaluator Test")
print("=" * 80)

# Check if API key is available
import os
from dotenv import load_dotenv
load_dotenv()

# Check for Azure OpenAI or standard keys
api_key = (os.getenv('AZURE_OPENAI_API_KEY') or 
           os.getenv('OPENAI_API_KEY') or 
           os.getenv('GEMINI_API_KEY'))

if not api_key:
    print("\n⚠️  WARNING: No API key found in .env file!")
    print("\nTo test Layer 3, you need to:")
    print("1. Copy .env.template to .env")
    print("2. Add your OpenAI or Gemini API key")
    print("3. Re-run this test")
    print("\nFor now, I'll show you what Layer 3 WOULD do...\n")
    
    # Show mock example
    print("=" * 80)
    print("Mock Example: How Layer 3 Works")
    print("=" * 80)
    
    print("\nExample SKU:")
    print("  Name: 'Baby Diaper Pants with Anti-Rash Protection - Large'")
    print("  Brand: 'Pampers'")
    print("  About: 'Magic gel absorbs wetness for 12 hours. Anti-rash formula...'")
    print("  Features: 'Magic gel, wetness indicator, soft material, large size 9-14kg'")
    
    print("\nTop 5 Candidates from Layer 2:")
    print("  1. Nappies & Rash Cream (similarity: 0.679)")
    print("  2. Baby Powder (similarity: 0.596)")
    print("  3. Diapers (similarity: 0.551)")
    print("  4. Baby Creams & Lotions (similarity: 0.520)")
    print("  5. Adult Diapers (similarity: 0.485)")
    
    print("\nLLM Reasoning:")
    print("  'This product is clearly a diaper based on keywords: magic gel, absorb,")
    print("  wetness indicator, and size specification (9-14kg). The anti-rash feature")
    print("  is a product attribute, not the category. Brand Pampers is known for diapers.")
    print("  Selecting candidate #3: Diapers.'")
    
    print("\nLLM Output (JSON):")
    print("""  {
    "selected_category_number": 3,
    "L1": "Baby Care",
    "L2": "Diapers & Wipes",
    "L3": "Diapers",
    "confidence": 0.95,
    "reasoning": "Product is a diaper with anti-rash feature, not rash cream. Keywords: magic gel, absorb, wetness indicator, size 9-14kg. Brand Pampers is known for diapers.",
    "matched_keywords": ["diaper", "absorb", "magic gel", "wetness", "pampers"],
    "applied_rules": ["brand: Pampers"]
  }""")
    
    print("\n" + "=" * 80)
    print("To actually test Layer 3:")
    print("=" * 80)
    print("\n1. Get an API key:")
    print("   - OpenAI: https://platform.openai.com/api-keys")
    print("   - Google Gemini: https://makersuite.google.com/app/apikey")
    print("\n2. Edit .env file and add your key:")
    print("   OPENAI_API_KEY=your-key-here")
    print("\n3. Run: python3 test_layer3.py")
    
    exit(0)

# If API key exists, proceed with real test
print("\n✅ API key found! Proceeding with real test...")

# 1. Load data
print("\n1. Loading Data...")
taxonomy_df = pd.read_csv(settings.TAXONOMY_FILE)
skus_df = pd.read_csv(settings.INCOMING_SKUS_FILE)

# Use small sample for LLM testing (expensive!)
sample_size = 5  # Small sample to test
sample_skus_df = skus_df.sample(n=sample_size, random_state=42)
print(f"   Testing with {sample_size} SKUs (small sample due to API costs)")

# 2. Initialize all layers
print("\n2. Initializing Layers...")
layer1 = RuleBasedClassifier(taxonomy_df)
layer2 = EmbeddingClassifier(taxonomy_df)
layer3 = LLMEvaluator()

# 3. Run Layer 1
print("\n3. Running Layer 1...")
skus_list = sample_skus_df.to_dict('records')
layer1_accepted, layer1_rejected = layer1.classify_batch(skus_list)
print(f"   Layer 1: {len(layer1_accepted)} accepted, {len(layer1_rejected)} rejected")

# 4. Run Layer 2
print("\n4. Running Layer 2...")
if layer1_rejected:
    layer2_accepted, layer2_rejected = layer2.classify_batch(layer1_rejected)
    print(f"   Layer 2: {len(layer2_accepted)} accepted, {len(layer2_rejected)} rejected")
else:
    layer2_accepted = []
    layer2_rejected = []

# 5. Run Layer 3
print("\n5. Running Layer 3 (LLM Evaluator)...")
print(f"   Sending {len(layer2_rejected)} SKUs to LLM...")
print(f"   ⚠️  This will cost approximately ${len(layer2_rejected) * 0.01:.2f}")

if layer2_rejected:
    layer3_accepted, layer3_rejected = layer3.classify_batch(layer2_rejected)
    print(f"   Layer 3: {len(layer3_accepted)} accepted, {len(layer3_rejected)} rejected")
else:
    layer3_accepted = []
    layer3_rejected = []

# 6. Combined statistics
print("\n" + "=" * 80)
print("6. Combined Performance (Layer 1 + 2 + 3)")
print("=" * 80)

total_accepted = len(layer1_accepted) + len(layer2_accepted) + len(layer3_accepted)
total_rejected = len(layer3_rejected)

print(f"\n   Total SKUs:           {sample_size}")
print(f"   ✅ Layer 1 accepted:  {len(layer1_accepted)} ({len(layer1_accepted)/sample_size*100:.0f}%)")
print(f"   ✅ Layer 2 accepted:  {len(layer2_accepted)} ({len(layer2_accepted)/sample_size*100:.0f}%)")
print(f"   ✅ Layer 3 accepted:  {len(layer3_accepted)} ({len(layer3_accepted)/sample_size*100:.0f}%)")
print(f"   ❌ Needs Layer 4/Human: {total_rejected} ({total_rejected/sample_size*100:.0f}%)")
print(f"   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
print(f"   Total Coverage:       {total_accepted}/{sample_size} ({total_accepted/sample_size*100:.0f}%)")

# 7. Show Layer 3 results
if layer3_accepted:
    print("\n" + "=" * 80)
    print("7. Layer 3 Classifications")
    print("=" * 80)
    
    for i, result in enumerate(layer3_accepted, 1):
        original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
        if original:
            print(f"\n   [{i}] {original['sku_name'][:60]}")
            print(f"       Brand: {original.get('brand', 'N/A')}")
            print(f"       ✅ Classification: {result['L1']} > {result['L2']} > {result['L3']}")
            print(f"       Confidence: {result['confidence']:.3f}")
            print(f"       Reasoning: {result['reasoning'][:150]}...")
            print(f"       Original: {original.get('top_category_name')} > {original.get('mid_category_name')} > {original.get('leaf_category_name')}")
            
            match = "✅ MATCH" if (
                result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')
            ) else "❌ MISMATCH"
            print(f"       {match}")

# 8. Accuracy
if layer3_accepted:
    print("\n" + "=" * 80)
    print("8. Accuracy Analysis")
    print("=" * 80)
    
    correct = 0
    for result in layer3_accepted:
        original = next((s for s in skus_list if s['sku_id'] == result['sku_id']), None)
        if original:
            if (result['L1'] == original.get('top_category_name') and
                result['L2'] == original.get('mid_category_name') and
                result['L3'] == original.get('leaf_category_name')):
                correct += 1
    
    accuracy = correct / len(layer3_accepted) * 100
    print(f"\n   Layer 3 Accuracy: {correct}/{len(layer3_accepted)} ({accuracy:.1f}%)")

# 9. Summary
print("\n" + "=" * 80)
print("Summary")
print("=" * 80)

print(f"\n   📊 Coverage by Layer:")
print(f"      Layer 1: {len(layer1_accepted)}/{sample_size} ({len(layer1_accepted)/sample_size*100:.0f}%)")
print(f"      Layer 2: {len(layer2_accepted)}/{sample_size} ({len(layer2_accepted)/sample_size*100:.0f}%)")
print(f"      Layer 3: {len(layer3_accepted)}/{sample_size} ({len(layer3_accepted)/sample_size*100:.0f}%)")
print(f"      Total:   {total_accepted}/{sample_size} ({total_accepted/sample_size*100:.0f}%)")

print(f"\n   💰 Estimated Cost:")
print(f"      Layer 3 API calls: {len(layer2_rejected)}")
print(f"      Cost per call: ~$0.01")
print(f"      Total cost: ~${len(layer2_rejected) * 0.01:.2f}")

print("\n" + "=" * 80)
print("✅ Layer 3 Test Complete!")
print("=" * 80)

print("\nNext Steps:")
print("  1. Test on larger sample (50-100 SKUs)")
print("  2. Implement Layer 4 (LLM Judge)")
print("  3. Build LangGraph workflow")
print("  4. Create main.py orchestration")
