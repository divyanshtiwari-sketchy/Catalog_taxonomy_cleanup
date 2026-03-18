# Data Parsing Summary - Baby Care SKUs

**Date:** March 17, 2026  
**Input Files Updated:** ✅ Complete  
**Data Sections Parsed:** ✅ Complete

---

## Overview

The system has been updated to use the new input files:
- **Input SKU File:** `Input files/Baby_care_SKUs.csv` → `Input files/Baby_care_SKUs_parsed.csv`
- **Taxonomy File:** `Input files/Taxonomy_new_17Mar.csv` (749 taxonomy paths)

A data section parser has been created to extract and clean HTML content from the `data_sections` column.

---

## Input Files

### 1. Baby Care SKUs (`Baby_care_SKUs.csv`)

**Total SKUs:** 8,087  
**Category:** Baby Care products only

**Columns:**
```
- sku_id              : Unique SKU identifier
- source_sku_id       : Source system SKU ID
- sku_name            : Product name
- sku_description     : Product description
- top_category_name   : Top-level category (all "Baby Care")
- mid_category_name   : Mid-level category
- leaf_category_name  : Leaf-level category
- product_group       : Product group classification
- parent_product_group: Parent product group
- data_sections       : HTML content with data section codes (ds_X)
```

**Data Sections Distribution:**
- **SKUs with data sections:** 6,267 / 8,087 (77.5%)
- **SKUs without data sections:** 1,820 / 8,087 (22.5%)

---

### 2. Taxonomy Master (`Taxonomy_new_17Mar.csv`)

**Total Taxonomy Paths:** 749

**Structure:**
```
- L1: Top-level category
- L2: Mid-level category  
- L3: Leaf-level category
```

**Example Taxonomy Paths:**
```
Baby Care > Baby Bath & Hygiene > Baby Creams & Lotions
Baby Care > Baby Bath & Hygiene > Baby Oil & Shampoo
Baby Care > Baby Bath & Hygiene > Baby Powder
Baby Care > Baby Bath & Hygiene > Baby Bath
Baby Care > Baby Bath & Hygiene > Baby Laundry
Baby Care > Baby Bath & Hygiene > Baby Oral Care
Baby Care > Diapers & Wipes > Diapers
Baby Care > Diapers & Wipes > Baby Wipes
Baby Care > Baby Food & Formula > Infant Formula
Baby Care > Baby Food & Formula > Baby Food
Baby Care > Feeding & Nursing > ...
Baby Care > Mothers & Maternity > ...
```

---

## Data Section Parsing

### What Was Parsed

The `data_sections` column contains HTML content with data section codes like:

```
{ds_2:<p>About the product...</p>ds_13:<p>Ingredients...</p>ds_6:<p>How to use...</p>}
```

### Data Section Mapping

| Code | Section Name | Example |
|------|--------------|---------|
| `ds_2` | About the Product | Product description, features, benefits |
| `ds_3` | Ingredients | Ingredient list |
| `ds_6` | How to Use | Usage instructions |
| `ds_7` | Benefits | Product benefits |
| `ds_9` | Storage | Storage instructions |
| `ds_10` | Specification | Product specifications |
| `ds_13` | Composition | Detailed composition |
| `ds_14` | Features | Key features |
| `ds_18` | Nutritional Facts | Nutrition information |
| `ds_5` | Other Product Info | EAN, manufacturer, etc. |
| ...and 28 more | | |

**Total Data Sections:** 38 unique sections defined

---

## Parsing Results

### Created File: `Baby_care_SKUs_parsed.csv`

**Total Columns:** 48
- **Original columns:** 10
- **Data section columns:** 38 (one for each `ds_X` code)

### Top 5 Most Populated Data Sections

| Data Section | SKUs | Coverage |
|--------------|------|----------|
| `ds_other_product_info` | 5,932 | 73.4% |
| `ds_about_the_product` | 5,830 | 72.1% |
| `ds_how_to_use` | 3,209 | 39.7% |
| `ds_composition` | 1,896 | 23.4% |
| `ds_specification` | 1,121 | 13.9% |

### All Parsed Data Sections

```
✅ ds_about_the_product          : 5,830 SKUs (72.1%)
✅ ds_other_product_info         : 5,932 SKUs (73.4%)
✅ ds_how_to_use                 : 3,209 SKUs (39.7%)
✅ ds_composition                : 1,896 SKUs (23.4%)
✅ ds_specification              : 1,121 SKUs (13.9%)
✅ ds_features                   : 686 SKUs (8.5%)
✅ ds_ingredients                : 607 SKUs (7.5%)
✅ ds_storage                    : 570 SKUs (7.0%)
✅ ds_return_policy              : 410 SKUs (5.1%)
✅ ds_care_instruction           : 359 SKUs (4.4%)
✅ ds_benefits                   : 337 SKUs (4.2%)
✅ ds_nutritional_facts          : 142 SKUs (1.8%)
✅ ds_from_the_brand             : 98 SKUs (1.2%)
✅ ds_storage_and_uses           : 59 SKUs (0.7%)
✅ ds_it_contains                : 44 SKUs (0.5%)
✅ ds_ingredient                 : 31 SKUs (0.4%)
✅ ds_package_contains           : 8 SKUs (0.1%)
✅ ds_how_to_prepare             : 2 SKUs (0.0%)
```

---

## Data Cleaning Applied

The parser (`data/parse_data_sections.py`) applies the following cleaning:

### 1. HTML Tag Removal
```python
# Before: <p>Product <strong>features</strong> include...</p>
# After:  Product features include...
```

### 2. HTML Entity Decoding
```python
# Before: Johnson&#39;s Baby &amp; Kids
# After:  Johnson's Baby & Kids
```

### 3. Whitespace Normalization
```python
# Before: "Product    with\n\nmultiple   spaces"
# After:  "Product with multiple spaces"
```

### 4. Placeholder Removal
```python
# Before: "EAN Code: __EAN__ Best before __PSL__ days"
# After:  "EAN Code:  Best before  days"
```

---

## Sample Parsed Data

**SKU ID:** 247426  
**Product Name:** Baby Lotion

### Original `data_sections` Column:
```
{ds_2:<p>Johnson's baby lotion is suitable for a newborn...</p>ds_13:<p>Water Propylene Glycol...</p>ds_6:<p>Gently massage...</p>ds_5:EAN Code: __EAN__...}
```

### Parsed Columns:

**ds_about_the_product:**
```
Johnson's baby lotion is suitable for a newborn. With 24 hour moisture prevents 
moisture loss and protects baby's skin barrier. Baby soft skin all day long it 
has a non-greasy formula for quick absorption...
```

**ds_composition:**
```
Water Propylene Glycol Myristyl Myristate Glyceryl Stearate Oleic Acid Stearic 
Acid Polysorbate 61 Dimethicone Isopropyl Palmitate Stearoxytrimethylsilane 
Sorbitan Stearate...
```

**ds_how_to_use:**
```
Gently massage lotion over the entire body.
```

**ds_other_product_info:**
```
EAN Code: Manufactured & Marketed by: Johnson & Johnson Pvt. Ltd. L.B.S Marg 
Mulund (West) Mumbai - 400080 India Country of origin: India Best before days 
from the date of delivery...
```

---

## Integration with Classification System

### Updated Configuration (`config/settings.py`)

**New Settings:**

```python
# Input file (now uses parsed version)
INCOMING_SKUS_FILE = "Input files/Baby_care_SKUs_parsed.csv"

# Taxonomy file (updated)
TAXONOMY_FILE = "Input files/Taxonomy_new_17Mar.csv"

# Field weights for classification
FIELD_WEIGHTS = {
    'sku_name': 3.0,                    # Product name (most important)
    'product_group': 2.5,               # Product group
    'sku_description': 2.0,             # Description
    'ds_about_the_product': 2.0,        # About section
    'ds_features': 1.8,                 # Features
    'ds_benefits': 1.5,                 # Benefits
    'ds_composition': 1.5,              # Composition
    'ds_ingredients': 1.5,              # Ingredients
    'ds_specification': 1.3,            # Specifications
    'ds_how_to_use': 1.0,               # How to use
    'ds_nutritional_facts': 1.0,        # Nutrition
}

# Data sections to use for classification
USE_DATA_SECTIONS_FOR_CLASSIFICATION = [
    'ds_about_the_product',
    'ds_features',
    'ds_benefits',
    'ds_composition',
    'ds_ingredients',
    'ds_specification',
    'ds_nutritional_facts',
    'ds_how_to_use'
]
```

### How Classification Layers Will Use Data Sections

#### **Layer 1: Rule-Based Classifier**
- Combines text from `sku_name`, `product_group`, and selected data sections
- Applies weighted scoring based on `FIELD_WEIGHTS`
- Example combined text for "Baby Lotion":
  ```
  Baby Lotion baby_body_lotion Johnson's baby lotion is suitable for a newborn 
  With 24 hour moisture prevents moisture loss protects baby's skin barrier 
  Water Propylene Glycol Myristyl Myristate...
  ```

#### **Layer 2: Embedding-Based Similarity**
- Generates embeddings from combined SKU text (including data sections)
- More semantic information → better similarity matching
- Example: "DHA for brain development" → matches "Baby Food & Formula"

#### **Layer 3: LLM Evaluator**
- Sends structured data including data sections to LLM
- Prompt includes:
  - Product name
  - Description
  - Features (from `ds_features`)
  - Ingredients (from `ds_ingredients`, `ds_composition`)
  - Benefits (from `ds_benefits`)
  - How to Use (from `ds_how_to_use`)

---

## Usage

### Running the Data Section Parser

```bash
cd /Users/divyanshtiwari/Desktop/Catalog_cleanup/Taxonomy_cleanup_27Feb
python3 data/parse_data_sections.py
```

**Output:**
- Creates `Input files/Baby_care_SKUs_parsed.csv`
- Shows parsing statistics
- Displays sample parsed data

### Running the Classification System (Next Step)

```bash
python3 main.py
```

The system will:
1. Load `Baby_care_SKUs_parsed.csv` (with parsed data sections)
2. Load `Taxonomy_new_17Mar.csv` (749 taxonomy paths)
3. Process SKUs through all layers using LangGraph orchestration
4. Generate classifications and metrics

---

## Statistics Summary

| Metric | Value |
|--------|-------|
| **Total SKUs** | 8,087 |
| **SKUs with data sections** | 6,267 (77.5%) |
| **Total columns in parsed file** | 48 |
| **Data section columns** | 38 |
| **Top data section coverage** | 73.4% (Other Product Info) |
| **Taxonomy paths** | 749 |
| **Top-level categories (L1)** | Multiple (not just Baby Care in taxonomy) |

---

## Benefits of Parsing Data Sections

### 1. **Richer Context for Classification**
- Previously: Only SKU name and description
- Now: Detailed product information (ingredients, features, benefits, etc.)
- Better semantic understanding → Higher accuracy

### 2. **Better Keyword Matching (Layer 1)**
- More text to match against taxonomy keywords
- Weighted by importance (features > how to use)

### 3. **Improved Embedding Quality (Layer 2)**
- Longer, more descriptive text → better embeddings
- Captures product essence beyond just name

### 4. **Enhanced LLM Context (Layer 3)**
- LLM gets structured information
- Can reason about ingredients, benefits, features separately
- Higher quality classifications

### 5. **Baby Care Specific Benefits**
- **Age suitability:** From `ds_specification`, `ds_how_to_use`
- **Ingredients safety:** From `ds_ingredients`, `ds_composition`
- **Use cases:** From `ds_how_to_use`, `ds_benefits`
- **Nutritional info:** From `ds_nutritional_facts` (for baby food)

---

## Example Classification Scenarios

### Scenario 1: Infant Formula

**SKU:** Lactogen Pro 3 Follow-up Powder

**Available Data:**
- `sku_name`: "Lactogen Pro 3 Follow-up Powder - 12 -18 Months"
- `ds_about_the_product`: "Follow Up Formula with Whey Protein Iron Vitamin A C & D After 12 Months"
- `ds_features`: "Contains Whey protein, Iron, Vitamins A and C"
- `ds_nutritional_facts`: "Protein: 14.1g, Carbohydrate: 59.5g..."

**Expected Classification:**
- L1: Baby Care
- L2: Baby Food & Formula
- L3: Infant Formula

**Why it works:** Rich nutritional and age information helps distinguish from baby food

---

### Scenario 2: Baby Diapers

**SKU:** Pampers Baby Dry Pants

**Available Data:**
- `sku_name`: "Baby Dry Pants Extra Large"
- `ds_about_the_product`: "Magic gel can absorb quicker keep skin dry for 10 hours"
- `ds_features`: "Magic Gel layer, 12 hours absorption, wetness indicator"
- `ds_specification`: "Weight: 12-17 kgs, Size: XL"

**Expected Classification:**
- L1: Baby Care
- L2: Diapers & Wipes
- L3: Diapers

**Why it works:** Features like "magic gel", "absorption" are strong diaper signals

---

### Scenario 3: Baby Lotion

**SKU:** Johnson's Baby Lotion

**Available Data:**
- `sku_name`: "Baby Lotion"
- `ds_about_the_product`: "Suitable for newborn, 24 hour moisture, non-greasy formula"
- `ds_composition`: "Water Propylene Glycol Vitamin E..."
- `ds_how_to_use`: "Gently massage over entire body"

**Expected Classification:**
- L1: Baby Care
- L2: Baby Bath & Hygiene
- L3: Baby Creams & Lotions

**Why it works:** Composition + usage pattern indicates lotion vs oil vs cream

---

## Next Steps

1. ✅ **Data parsing complete** - `Baby_care_SKUs_parsed.csv` created
2. ✅ **Configuration updated** - `config/settings.py` uses new files
3. ⏭️ **Run classification** - Execute main.py with LangGraph orchestration
4. ⏭️ **Evaluate results** - Check accuracy on Baby Care taxonomy
5. ⏭️ **Tune thresholds** - Adjust confidence thresholds based on results
6. ⏭️ **Human review** - Review low-confidence classifications

---

**Files Created/Updated:**

```
✅ data/parse_data_sections.py          - Data section parser
✅ data/__init__.py                     - Module initialization
✅ Input files/Baby_care_SKUs_parsed.csv - Parsed SKU file (8,087 SKUs, 48 columns)
✅ config/settings.py                   - Updated configuration
✅ DATA_PARSING_SUMMARY.md             - This document
```

**Ready for Classification!** 🚀
