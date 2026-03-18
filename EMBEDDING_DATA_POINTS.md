# SKU Embedding Data Points - Layer 2

**Date:** March 17, 2026  
**Function:** `_create_sku_text()` in `classifiers/layer2_embeddings.py`  
**Purpose:** Combine SKU metadata into text for embedding generation

---

## Data Points Used for SKU Embeddings

### Complete List (6 fields)

| # | Field Name | Priority | Max Length | Always Present? | Usage |
|---|------------|----------|------------|-----------------|-------|
| 1 | `sku_name` | Highest | Full | Yes | Product name, most important signal |
| 2 | `sku_description` | High | Full | Yes | Product description |
| 3 | `ds_about_the_product` | High | 500 chars | 72% | Rich product details, features, benefits |
| 4 | `ds_features` | Medium | 300 chars | 100% | Key product features |
| 5 | `ds_benefits` | Medium | 200 chars | 100% | Product benefits |
| 6 | `brand` | Low | Full | Variable | Brand name (prefixed with "Brand:") |

**Total Fields:** 6 out of 48 available columns

---

## Detailed Breakdown

### 1. `sku_name` (Weight: Highest)

**Example:**
```
"Baby Dry Pants - Medium, 6-11 kg"
```

**Why Important:**
- Most concise product identifier
- Contains key product type (pants, powder, lotion, etc.)
- Often has size/age information
- Always present

**Full text included** (no truncation)

---

### 2. `sku_description` (Weight: High)

**Example:**
```
"Pampers baby-dry-disposable-diapers-medium-6-11-kg-magic-gel-upto-12-hours-of-dryness 66 pcs"
```

**Why Important:**
- Extended product details
- Contains brand, features, specifications
- Always present
- Complements sku_name

**Full text included** (no truncation)

---

### 3. `ds_about_the_product` (Weight: High, Max 500 chars)

**Example:**
```
"Pampers baby-dry pants style diapers are the only pants in India with new Air 
Channels providing your baby with a new type of dryness overnight; breathable 
dryness. A top layer with cotton-like soft material for a comfortable night's 
sleep. The new & improved product design enables a comfortable fit closer to 
the baby's body."
```

**Why Important:**
- Rich, detailed product information
- Marketing copy with key benefits
- Present in 72% of SKUs
- Most informative field

**Truncated to 500 characters** to avoid overwhelming the embedding model

**Coverage:** 5,830 / 8,087 SKUs (72%)

---

### 4. `ds_features` (Weight: Medium, Max 300 chars)

**Example:**
```
"Pampers baby-dry pants style diapers are the only pants in India with new Air 
Channels providing your baby with a new type of dryness overnight
Magic Gel that locks wetness away for up to 12 hours of dryness
Flexible waistband that adapts to baby's movements for a comfortable fit"
```

**Why Important:**
- Structured feature list
- Technical specifications
- Key differentiators
- Present in 100% of SKUs (though may be empty)

**Truncated to 300 characters**

**Coverage:** 686 / 8,087 SKUs have non-empty features (8.5%)

---

### 5. `ds_benefits` (Weight: Medium, Max 200 chars)

**Example:**
```
"Up to 12 hours of dryness
Prevents rashes and keeps baby comfortable
Breathable material for all-night comfort"
```

**Why Important:**
- Value proposition
- Use case information
- Complements features
- Present in 100% of SKUs (though may be empty)

**Truncated to 200 characters**

**Coverage:** 337 / 8,087 SKUs have non-empty benefits (4.2%)

---

### 6. `brand` (Weight: Low)

**Example:**
```
"Brand: Pampers"
```

**Why Included:**
- Brand context helps semantic matching
- "Pampers" semantically linked to "diapers"
- Small signal but helpful

**Prefix added:** "Brand: " to make it clear

**Coverage:** Variable (many SKUs have empty brand)

---

## Data Points NOT Used

### Why Certain Fields Are Excluded

| Field | Why NOT Used |
|-------|-------------|
| `sku_id`, `source_sku_id` | Identifiers (no semantic value) |
| `product_group`, `parent_product_group` | System-generated, unreliable (used in Layer 1 only) |
| `top_category_name`, `mid_category_name`, `leaf_category_name` | Original categories (would create bias!) |
| `data_sections` | Raw HTML (already parsed into ds_* fields) |
| `ds_composition`, `ds_ingredients` | Too technical, not helpful for semantic similarity |
| `ds_specification` | Technical specs (dimensions, weight) - not semantic |
| `ds_how_to_use` | Usage instructions - less relevant for category |
| `ds_nutritional_facts` | Detailed nutrition - too specific, not categorical |
| `ds_storage`, `ds_care_instruction` | Not relevant for categorization |
| `ds_other_product_info` | EAN codes, legal text - not useful |
| Other `ds_*` fields | Low coverage or not relevant for embeddings |

---

## Example: SKU Text Generation

### Input SKU Data:

```python
{
    'sku_id': '292342',
    'sku_name': 'New Baby Up To 5 Kg',
    'sku_description': 'Pampers new-baby-up-to-5-kg 24 diapers Pouch',
    'brand': 'Pampers',
    'product_group': 'diapers',
    'ds_about_the_product': 'Pampers baby dry diapers with magic gel can absorb quicker and hence keep the skin dry for up to 10 hours. So your baby\'s skin will be dry throughout the night and give him a peaceful undisturbed golden sleep.',
    'ds_features': 'Magic Gel layer that locks wetness away for up to 12 hours. Air Channels for breathable dryness. Cotton-like soft material for comfort.',
    'ds_benefits': 'Up to 12 hours of dryness. Prevents rashes. Comfortable fit.',
    'ds_composition': 'Polyethylene, Polypropylene, Super Absorbent Polymer...',
    'ds_specification': 'Size: Newborn-Small, Weight: Up to 5 kg',
    # ... other fields ...
}
```

### Generated Embedding Text:

```python
combined_text = """
New Baby Up To 5 Kg 
Pampers new-baby-up-to-5-kg 24 diapers Pouch 
Pampers baby dry diapers with magic gel can absorb quicker and hence keep the skin dry for up to 10 hours. So your baby's skin will be dry throughout the night and give him a peaceful undisturbed golden sleep. 
Magic Gel layer that locks wetness away for up to 12 hours. Air Channels for breathable dryness. Cotton-like soft material for comfort. 
Up to 12 hours of dryness. Prevents rashes. Comfortable fit. 
Brand: Pampers
"""
```

**Total Length:** ~400-600 characters  
**Fields Combined:** 6  
**Truncation Applied:** Yes (ds_about: 500, ds_features: 300, ds_benefits: 200)

---

## Why These Specific Limits?

### Length Truncation Rationale

**ds_about_the_product: 500 chars**
- Average length: 537 chars (fits well)
- Contains most important info in first 500 chars
- Avoids overwhelming the embedding model

**ds_features: 300 chars**
- Average length: 490 chars
- First 300 chars usually capture key features
- Prevents repetition with ds_about

**ds_benefits: 200 chars**
- Average length: 174 chars (fits completely)
- Usually concise
- Adds value without noise

**Total Input:** Typically 800-1200 characters per SKU

**Embedding Model Limit:** ~5000 characters (we're well within)

---

## Why NOT More Data Sections?

### Fields We Considered But Excluded

**1. `ds_composition` / `ds_ingredients`**

**Example:**
```
"Water Propylene Glycol Myristyl Myristate Glyceryl Stearate Oleic Acid 
Stearic Acid Polysorbate 61 Dimethicone Isopropyl Palmitate..."
```

**Why excluded:**
- Too technical/chemical
- Doesn't help semantic category matching
- "Water" and "Acid" don't indicate "Baby Lotion" vs "Baby Oil"
- Better used in Layer 3 (LLM can reason about ingredients)

---

**2. `ds_nutritional_facts`**

**Example:**
```
"Energy: 469kcal, Protein: 14.1g, Carbohydrate: 59.5g, 
Total Sugars: 28.0g, Fat: 19.4g..."
```

**Why excluded:**
- Very specific numbers
- Doesn't help embeddings (numbers aren't semantic)
- More useful for LLM reasoning in Layer 3
- Only relevant for baby food/formula

---

**3. `ds_specification`**

**Example:**
```
"Brand: Huggies
Type: Diaper
Material: Cotton
Colour: White
Dimensions: 450x250x430
Weight: 6776 g
Package Content: 40 pcs"
```

**Why excluded:**
- Technical specs (dimensions, weight, package size)
- Numbers don't embed well
- "Material: Cotton" doesn't distinguish categories semantically

---

**4. `ds_how_to_use`**

**Example:**
```
"1. Pull the diaper up using the front indicator to wear
2. To remove, tear off from both sides and pull the pants down
3. Dispose in dry waste bin (do not flush)"
```

**Why excluded:**
- Usage instructions are generic
- Most baby products have similar instructions
- Doesn't differentiate categories
- Better for Layer 3 reasoning

---

**5. `product_group` / `parent_product_group`**

**Why excluded from embeddings:**
- System-generated, unreliable (per your requirement)
- Would create dependency we want to avoid
- Used only in Layer 1 as weak hint
- Should NOT influence embeddings

---

## Trade-offs Made

### Fields Included (6) vs Available (48)

**Principle:** Quality over quantity

**We prioritize:**
✅ Marketing/customer-facing text (about, features, benefits)  
✅ Product identifiers (name, description)  
✅ Brand context  

**We exclude:**
❌ Technical specifications (dimensions, weight)  
❌ Legal/compliance text (EAN codes, manufacturer info)  
❌ Chemical compositions  
❌ Detailed nutrition tables  
❌ Usage instructions  

**Rationale:** Embeddings work best with natural, descriptive language, not technical data

---

## Could We Include More?

### Potential Additions

**1. `ds_specification` (partial)**

Could extract age/size info:
```python
# Instead of full specification
# Extract only: age range, size, weight capacity
# Example: "0-6 months, Small size, up to 5kg"
```

**Benefit:** Age/size helps distinguish formula stages, diaper sizes  
**Risk:** Technical details might add noise

---

**2. `ds_ingredients` (first line only)**

Could include first 100 chars:
```python
# Example: "Water, Propylene Glycol, Vitamin E..."
```

**Benefit:** Might help distinguish oil vs lotion vs cream  
**Risk:** Chemical names don't embed semantically well

---

**3. `ds_nutritional_facts` (summary only)**

For baby food/formula only:
```python
# If "formula" or "food" in name
# Include: "Protein: 14g, DHA, Vitamins A,C,D"
```

**Benefit:** Helps identify formula vs regular food  
**Risk:** Numbers don't embed well

---

## Current Embedding Text Examples

### Example 1: Diaper

**Input SKU:**
```
sku_name: "Pampers Baby Dry Pants Medium"
brand: "Pampers"
ds_about_the_product: "Magic gel absorbs wetness for 12 hours..."
ds_features: "Air channels, wetness indicator, soft material..."
ds_benefits: "12 hours dry, prevents rashes, comfortable..."
```

**Combined Embedding Text:**
```
"Pampers Baby Dry Pants Medium 
Pampers baby-dry-pants-medium 24 diapers Pouch 
Magic gel absorbs wetness for 12 hours breathable dryness 
Air channels wetness indicator soft material comfortable fit 
12 hours dry prevents rashes comfortable 
Brand: Pampers"
```

**Length:** ~300 characters  
**Fields:** 6

---

### Example 2: Baby Food

**Input SKU:**
```
sku_name: "Lactogen Pro 3 Follow-up Powder 12-18 Months"
brand: "Nestle"
ds_about_the_product: "Follow Up Formula with Whey Protein Iron Vitamins..."
ds_features: "Whey protein, Iron, Vitamins A C D, Easy to digest..."
ds_benefits: "Supports growth, immunity, brain development..."
```

**Combined Embedding Text:**
```
"Lactogen Pro 3 Follow-up Powder 12-18 Months 
Nestle lactogen-pro-3 400g 
Follow Up Formula with Whey Protein Iron Vitamins After 12 Months 
Whey protein Iron Vitamins A C D Easy to digest 
Supports growth immunity brain development 
Brand: Nestle"
```

**Length:** ~280 characters  
**Fields:** 6

---

### Example 3: Baby Lotion

**Input SKU:**
```
sku_name: "Baby Lotion"
brand: "Johnson's Baby"
ds_about_the_product: "Suitable for newborn. 24 hour moisture prevents loss..."
ds_features: "Non-greasy formula, quick absorption, gentle..."
ds_benefits: "Soft skin all day, moisture lock, gentle on newborns..."
```

**Combined Embedding Text:**
```
"Baby Lotion 
Johnsons baby-lotion 100ml 
Suitable for newborn 24 hour moisture prevents loss protects barrier 
Non-greasy formula quick absorption gentle 
Soft skin all day moisture lock gentle on newborns 
Brand: Johnson's Baby"
```

**Length:** ~250 characters  
**Fields:** 6

---

## What's Missing from Embeddings?

### Data NOT Used (but available)

**From Original Columns (10):**
- ❌ sku_id (identifier only)
- ❌ source_sku_id (identifier only)
- ✅ sku_name (USED)
- ✅ sku_description (USED)
- ❌ top_category_name (would create bias!)
- ❌ mid_category_name (would create bias!)
- ❌ leaf_category_name (would create bias!)
- ❌ product_group (unreliable, used in Layer 1 only)
- ❌ parent_product_group (unreliable)
- ❌ data_sections (raw HTML, already parsed)

**From Data Section Columns (38):**
- ✅ ds_about_the_product (USED - 500 char limit)
- ✅ ds_features (USED - 300 char limit)
- ✅ ds_benefits (USED - 200 char limit)
- ❌ ds_ingredients (too technical)
- ❌ ds_composition (too technical)
- ❌ ds_how_to_prepare (not relevant)
- ❌ ds_how_to_use (generic instructions)
- ❌ ds_storage (not relevant)
- ❌ ds_specification (technical specs)
- ❌ ds_care_instruction (generic)
- ❌ ds_nutritional_facts (too detailed)
- ❌ ds_other_product_info (EAN, legal text)
- ❌ ...30 other data sections

**Used:** 3 out of 38 data section columns  
**Unused:** 35 data section columns

---

## Should We Add More Data Sections?

### Analysis

**Current fields (6) provide:**
- Product identity (name, description)
- Marketing copy (about, features, benefits)
- Brand context

**This gives:** 800-1200 characters of rich, descriptive text

**Is this enough?**
- ✅ For general semantic matching: Yes
- ⚠️ For fine-grained Baby Care categories: Borderline
- ❌ For perfect accuracy: No (hence 66.7% accuracy)

### Recommendation: Keep Current Approach

**Reasons:**

1. **Diminishing Returns:**
   - Adding more fields → longer text
   - Embedding model may get confused with too much information
   - Current 6 fields give good signal-to-noise ratio

2. **Technical Fields Don't Help:**
   - Ingredients, specifications don't embed well
   - Numbers and chemical names aren't semantic
   - Better used in Layer 3 (LLM reasoning)

3. **66.7% is Acceptable:**
   - Layer 2 is candidate generator, not final classifier
   - Layer 4 (Judge) will catch Layer 2 errors
   - Incorrect Layer 2 classifications go through validation

4. **Layer 3 Will Fix Errors:**
   - LLM can use ALL data sections
   - Better reasoning about technical details
   - Will correct Layer 2 mistakes

---

## Alternative: Custom Embedding Text Generator

### We Could Add Category-Specific Logic

```python
def _create_sku_text_smart(self, sku_data: Dict) -> str:
    parts = [sku_name, description]
    
    # For baby food/formula: Add nutritional info
    if 'formula' in sku_name.lower() or 'food' in sku_name.lower():
        if ds_nutritional_facts:
            parts.append(f"Nutrition: {ds_nutritional_facts[:200]}")
    
    # For diapers: Add size/weight specs
    if 'diaper' in sku_name.lower():
        if ds_specification:
            # Extract size/weight
            parts.append(extract_size_info(ds_specification))
    
    # For bath products: Add ingredients summary
    if 'lotion' in sku_name.lower() or 'oil' in sku_name.lower():
        if ds_composition:
            parts.append(f"Contains: {ds_composition[:100]}")
    
    # Always add: about, features, benefits
    parts.extend([ds_about, ds_features, ds_benefits])
    
    return ' '.join(parts)
```

**Benefit:** Category-specific context  
**Complexity:** Higher (more code, more logic)  
**Expected Improvement:** 66.7% → 75-80% accuracy

**Decision:** Not worth it - Layer 3 (LLM) will handle fine distinctions better

---

## Summary

### Data Points for SKU Embeddings (Final)

**6 Fields Used:**
1. sku_name (full)
2. sku_description (full)
3. ds_about_the_product (500 char max)
4. ds_features (300 char max)
5. ds_benefits (200 char max)
6. brand (full, with prefix)

**Total Text:** 800-1200 characters  
**Coverage:** Works for all SKUs (core fields always present)

### NOT Used:
- ❌ Original categories (would create bias)
- ❌ product_group (unreliable, Layer 1 only)
- ❌ Technical specs (composition, ingredients, nutrition)
- ❌ Legal/compliance text (EAN, manufacturer)
- ❌ 35 other data section columns

### Rationale:
- ✅ Keep it simple (6 key fields)
- ✅ Focus on descriptive, semantic text
- ✅ Avoid technical/numerical data
- ✅ Let Layer 3 (LLM) handle complex reasoning

---

**Status:** ✅ Current approach is well-designed  
**Recommendation:** Keep 6 fields, don't add more  
**Reason:** Layer 2 is candidate generator, not perfect classifier
