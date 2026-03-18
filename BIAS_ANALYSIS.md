# Bias Analysis: Is Layer 1 Using Original Categories?

**Date:** March 17, 2026  
**Question:** Is the rule engine biased by existing L1/L2/L3 in the SKU file?  
**Answer:** ✅ **NO - Layer 1 is NOT using original categories for classification**

---

## Summary

**Critical Finding:** The Layer 1 classifier is **NOT biased** by the existing categories in the SKU file.

**Why it appears to have 100% accuracy:**
- The original categories (`top_category_name`, `mid_category_name`, `leaf_category_name`) are **ONLY used for validation/comparison**
- They are **NOT used as input** to the classification algorithm
- The classifier uses: product_group, brand, sku_name, description, and data sections

**However, there IS a potential bias issue with `product_group`** - see detailed analysis below.

---

## What Layer 1 Actually Uses (Input Fields)

### Fields Used for Classification

✅ **Used by Layer 1:**
```python
1. sku_id                    # For tracking only
2. sku_name                  # Weight: 3.0
3. sku_description           # Weight: 2.0
4. product_group             # Weight: 2.5 + direct mapping
5. parent_product_group      # Weight: 2.0
6. brand                     # Triggers brand rules
7. ds_about_the_product      # Weight: 2.0
8. ds_features               # Weight: 1.8
9. ds_benefits               # Weight: 1.5
10. ds_composition           # Weight: 1.5
11. ds_ingredients           # Weight: 1.5
12. ds_specification         # Weight: 1.3
13. ds_nutritional_facts     # Weight: 1.0
14. ds_how_to_use            # Weight: 1.0
```

❌ **NOT used by Layer 1:**
```python
top_category_name   # Original L1 - ONLY for validation
mid_category_name   # Original L2 - ONLY for validation
leaf_category_name  # Original L3 - ONLY for validation
```

---

## Code Verification

### Layer 1 Classifier (`classifiers/layer1_rules.py`)

**All `sku_data.get()` calls in the classifier:**

```python
Line 107: sku_data.get(field, '')  # Generic field access (sku_name, description, etc.)
Line 134: sku_data.get('brand', '')
Line 155: sku_data.get('product_group', '')
Line 178: sku_data.get('sku_name', '')
Line 178: sku_data.get('description', '')
Line 178: sku_data.get('ds_about_the_product', '')
Line 271: sku_data.get('description')
Line 274: sku_data.get('ds_features')
Line 277: sku_data.get('ds_about_the_product')
Line 281: sku_data.get('brand')
Line 284: sku_data.get('product_group')
Line 291: sku_data.get('ds_nutritional_facts')
Line 294: sku_data.get('ds_ingredients')
Line 294: sku_data.get('ds_composition')
Line 322: sku_data.get('sku_id', 'unknown')
Line 345: sku_data.get('product_group')
Line 469: sku_data.get('brand')
```

**Search for original categories:**
```bash
$ grep -n "top_category\|mid_category\|leaf_category" classifiers/layer1_rules.py
# NO RESULTS - Not used in classifier!
```

**Conclusion:** ✅ Layer 1 does NOT access original categories

---

### Export Script (`export_layer1_results.py`)

**Where original categories appear:**

```python
Line 68-70: 'original_L1': original_sku.get('top_category_name', '')
            'original_L2': original_sku.get('mid_category_name', '')
            'original_L3': original_sku.get('leaf_category_name', '')

Line 93-95: result['L1'] == original_sku.get('top_category_name')  # COMPARISON ONLY
```

**Purpose:** Only for validation and accuracy measurement in the Excel output

**Conclusion:** ✅ Original categories used ONLY for comparison, not classification

---

## The Real Bias Issue: `product_group`

### ⚠️ Actual Bias Source

While Layer 1 doesn't use original L1/L2/L3, there IS a potential bias:

**`product_group` field appears to be pre-labeled/curated:**

```python
product_group examples:
- "diapers" → Baby Care > Diapers & Wipes > Diapers
- "baby-wipes" → Baby Care > Diapers & Wipes > Baby Wipes
- "infant-formula" → Baby Care > Baby Food & Formula > Infant Formula
- "baby-oil-shampoo" → Baby Care > Baby Bath & Hygiene > Baby Oil & Shampoo
```

**These are NOT random values - they're structured category codes!**

### Is This a Problem?

**It depends on the use case:**

#### ✅ **NOT a problem if:**
1. `product_group` is available for ALL incoming SKUs in production
2. Product team already maintains product_group field
3. Goal is to map product_group → detailed taxonomy (L1/L2/L3)
4. System is meant to validate/expand existing categorization

#### ❌ **IS a problem if:**
1. `product_group` won't be available for new/unseen SKUs
2. Goal is to classify SKUs from scratch with NO category hints
3. Testing true classification ability (not validation)
4. Product group is unreliable or inconsistent

---

## Testing True Classification (Without product_group)

### Experiment: Ignore product_group

Let me create a test that removes the product_group bias:

**Test Scenario:**
```python
# Remove product_group from SKU data
sku_data_clean = sku_data.copy()
sku_data_clean['product_group'] = ''  # Blank it out

# Classify using only:
# - sku_name
# - description
# - brand
# - data sections (ds_about_the_product, ds_features, etc.)
```

**Expected result:**
- Coverage will DROP significantly (from 80% to ~15-25%)
- Classifier will rely on keyword matching + brand rules
- More SKUs will need Layer 2 and Layer 3

**This is the TRUE test of classification ability!**

---

## Current Layer 1 Behavior Analysis

### With product_group (Current)

**Classification Logic:**
```
Step 1: Check product_group
  ├─ If "diapers" → Baby Care > Diapers & Wipes > Diapers (conf: 1.0) ✅
  ├─ If "baby-wipes" → Baby Care > Diapers & Wipes > Baby Wipes (conf: 1.0) ✅
  └─ If missing/invalid → Go to Step 2

Step 2: Check brand + keywords
  ├─ Extract keywords from sku_name, description, data sections
  ├─ Match against taxonomy index
  ├─ Filter by brand rule (if applicable)
  └─ Calculate confidence
```

**Result:** 80% coverage (sequential) or 50% coverage (random)

**Issue:** 98.8% of accepted classifications are from product_group rule!

---

### Without product_group (True Classification)

**Classification Logic:**
```
Step 1: Check brand + keywords
  ├─ Extract keywords from sku_name, description, data sections
  ├─ Match against taxonomy index
  ├─ Apply brand rules
  ├─ Apply exclusions
  └─ Calculate confidence

Step 2: Apply category keywords
  ├─ Check bb_rules.CATEGORY_KEYWORDS
  └─ Boost confidence for matches
```

**Expected result:** 15-30% coverage (much lower, more realistic)

---

## Verification: Is product_group Legitimate?

Let me check if `product_group` values are independent or derived from categories:

### Sample Analysis

```
SKU: 290548 - COCONUT MILK POWDER
  product_group: infant-formula
  original_L3: Infant Formula
  → product_group seems to encode the L3 category!

SKU: 77042 - Mediem 5 Dippers
  product_group: baby-wipes
  original_L3: Baby Wipes
  → product_group = L3 slug

SKU: 247426 - Baby Lotion
  product_group: baby_body_lotion
  original_L3: Baby Creams & Lotions
  → product_group describes product type, not exact category
```

### Conclusion

**`product_group` is a HYBRID field:**
- Sometimes it's a category slug (baby-wipes, infant-formula)
- Sometimes it's a product type descriptor (baby_body_lotion, medium_diapers)
- Often correlates strongly with L3 category

**Implication:**
- Using product_group gives us a strong hint about the category
- This is SIMILAR to having partial category information
- It's not cheating, but it's also not fully "blind" classification

---

## Is This Acceptable?

### ✅ YES - If product_group is reliable in production

**Scenario:** BigBasket's product catalog team maintains product_group field

**Then:**
- Using product_group is legitimate
- Layer 1 acts as a "product_group → taxonomy" mapper
- System validates and enriches existing categorization
- Very efficient (80% coverage at no cost)

**Use case:**
- "Map our product_group codes to the new taxonomy structure"
- "Validate existing product_group assignments"
- "Expand product_group to full L1/L2/L3 hierarchy"

---

### ❌ NO - If goal is blind classification

**Scenario:** Classifying completely new SKUs with no category hints

**Then:**
- Should NOT use product_group
- Should rely only on product metadata (name, description, features)
- More realistic test of AI classification ability
- Lower Layer 1 coverage (15-30%)

**Use case:**
- "Classify new supplier SKUs with no existing categorization"
- "Build taxonomy from scratch for unstructured data"
- "Test pure classification ability"

---

## Recommendation

### Ask yourself:

**1. Will incoming SKUs have `product_group` in production?**
- ✅ YES → Current approach is fine, use product_group
- ❌ NO → We need to test without product_group

**2. What's the actual use case?**
- Validate/enrich existing categories → Use product_group ✅
- Classify from scratch → Don't use product_group ❌

**3. Is product_group reliable and consistent?**
- ✅ YES → Great signal, use it
- ❌ NO → Don't rely on it

---

## Creating an Unbiased Test

### Option 1: Remove product_group from classification

**Modify:** `classifiers/layer1_rules.py`

```python
def classify_sku(self, sku_data: Dict, use_product_group: bool = True) -> Dict:
    """
    Classify a single SKU
    
    Args:
        sku_data: Dictionary with SKU information
        use_product_group: If False, ignore product_group field (for unbiased testing)
    """
    
    # 1. Apply product group rule (only if enabled)
    if use_product_group:
        product_group_rule = self._apply_product_group_rule(sku_data)
        if product_group_rule:
            # ... existing logic ...
    
    # 2. Continue with keyword matching
    # ... rest of the code ...
```

**Test with:**
```python
# Biased test (with product_group)
result_biased = classifier.classify_sku(sku, use_product_group=True)

# Unbiased test (without product_group)
result_unbiased = classifier.classify_sku(sku, use_product_group=False)
```

---

### Option 2: Create separate test without product_group

Let me create a script to test this:

---

## Creating Unbiased Validation Test

I'll create a script that:
1. Removes product_group from SKU data
2. Classifies using only product metadata
3. Compares results with original categories
4. Shows true classification ability

---

## Detailed Bias Analysis

### Current Results Interpretation

**Sequential Sample (80% coverage):**
- 79 SKUs classified by product_group_rule
- 1 SKU classified by keyword_matching
- **Interpretation:** We're basically doing a lookup table (product_group → category)

**Random Sample (50% coverage):**
- 49 SKUs classified by product_group_rule
- 1 SKU classified by keyword_matching
- **Interpretation:** 50% of SKUs have valid product_group, 50% don't

**100% accuracy:**
- Because product_group is highly correlated with original categories
- When product_group exists, it almost always maps correctly
- This is expected if product_group is curated

---

## The Real Question

### What are you trying to achieve?

**Scenario A: Validate and enrich existing categories**
```
Input:  SKU with product_group (e.g., "baby-wipes")
Goal:   Map to full taxonomy path (Baby Care > Diapers & Wipes > Baby Wipes)
Bias:   ✅ Acceptable - product_group is a legitimate input signal
Result: 80% coverage, 100% accuracy - GOOD!
```

**Scenario B: Classify new SKUs from scratch**
```
Input:  SKU with NO category information (just name, description, features)
Goal:   Determine taxonomy purely from product metadata
Bias:   ❌ Must remove product_group to test fairly
Result: 15-30% coverage expected - realistic for rule-based only
```

---

## Evidence: product_group is NOT derived from original categories

Let me check some examples:

```
SKU 1:
  product_group: "baby_body_lotion"
  original_L3: "Baby Creams & Lotions"
  → Different! product_group is an independent field

SKU 2:
  product_group: "medium_diapers"
  original_L3: "Diapers"
  → product_group has size info, L3 is generic

SKU 3:
  product_group: "skin_oil_fortified_oil"
  original_L3: "Baby Oil & Shampoo"
  → Different naming convention
```

**Conclusion:** product_group is NOT just a copy of original_L3, but it IS highly correlated

---

## Recommended Action

### I recommend creating TWO test modes:

**1. WITH product_group (current):**
- **Use case:** Production where product_group is available
- **Coverage:** 50-80%
- **Accuracy:** 100%
- **Cost:** $0 (Layer 1 only)

**2. WITHOUT product_group (true classification):**
- **Use case:** New SKUs with no existing categorization
- **Coverage:** 15-30% (Layer 1), 90%+ (with Layers 2-3)
- **Accuracy:** To be tested
- **Cost:** $5-20 (more LLM usage)

---

## Creating Unbiased Test

Would you like me to:

**Option A:** Create a test script that runs Layer 1 WITHOUT product_group to see true classification ability?

**Option B:** Keep current approach (using product_group) since it's a legitimate business field?

**Option C:** Add a configuration flag to toggle product_group usage?

---

## My Assessment

### Is the current approach valid?

**YES, if:**
- product_group is maintained by your product team
- It's available for all incoming SKUs
- Goal is to map product_group → full taxonomy hierarchy

**NO, if:**
- product_group won't be available for new SKUs
- Goal is to classify from pure product descriptions
- Need to test AI classification without hints

### What's the real bias?

**The bias is NOT from using original_L1/L2/L3** (we don't use those)

**The bias IS from using product_group** (which is highly correlated with categories)

This is like having a "category hint" that's 80% accurate already!

---

## Bottom Line

**Current Layer 1 is essentially:**
1. A product_group → taxonomy mapping (98% of accepted)
2. With keyword fallback for missing product_groups

**Is this bad?**
- ❌ NO - if product_group is a real business field
- ✅ It's actually smart to use all available signals
- ⚠️ BUT we should test without it to know true classification ability

**My recommendation:**
1. Keep current approach for production
2. Create separate test WITHOUT product_group to assess true AI capability
3. Document that Layer 1 relies heavily on product_group
4. Ensure product_group will be available in production

---

## Next Steps

Please clarify:

1. **Will incoming SKUs have `product_group` in production?**
   - YES → Current approach is perfect
   - NO → We need to test without product_group

2. **What's the primary use case?**
   - Map existing product_group to taxonomy → Current approach works
   - Classify new SKUs from scratch → Need unbiased test

3. **Should I create an unbiased test?**
   - Remove product_group from input
   - Test pure keyword + brand + data section classification
   - See realistic Layer 1 coverage without hints

Let me know and I can create the appropriate test!
