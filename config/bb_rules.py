"""
BigBasket-specific custom rules for taxonomy classification
Baby Care category specific rules and mappings
"""

# ============================================================================
# BRAND → CATEGORY MAPPINGS (Baby Care Specific)
# ============================================================================

BRAND_CATEGORY_RULES = {
    # Diaper Brands
    "Pampers": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers", "Baby Wipes"],
        "confidence_boost": 0.4
    },
    "Huggies": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers", "Nappies & Rash Cream"],
        "confidence_boost": 0.4
    },
    "MamyPoko": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers"],
        "confidence_boost": 0.4
    },
    "Mamypoko": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers"],
        "confidence_boost": 0.4
    },
    "Libero": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers", "Baby Wipes"],
        "confidence_boost": 0.4
    },
    "Bella": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers"],
        "confidence_boost": 0.3
    },
    "Super Cute's": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers"],
        "confidence_boost": 0.3
    },
    
    # Baby Bath & Hygiene Brands
    "Johnson & Johnson": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "likely_L3": ["Baby Creams & Lotions", "Baby Oil & Shampoo", "Baby Bath", "Baby Powder"],
        "confidence_boost": 0.3
    },
    "Johnson's Baby": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "likely_L3": ["Baby Creams & Lotions", "Baby Oil & Shampoo", "Baby Bath", "Baby Powder"],
        "confidence_boost": 0.3
    },
    "Johnsons": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "likely_L3": ["Baby Creams & Lotions", "Baby Oil & Shampoo", "Baby Bath", "Baby Powder"],
        "confidence_boost": 0.3
    },
    "Himalaya Baby": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "likely_L3": ["Baby Creams & Lotions", "Baby Oil & Shampoo", "Baby Bath"],
        "confidence_boost": 0.3
    },
    "Chicco": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "likely_L3": ["Baby Creams & Lotions", "Baby Oil & Shampoo"],
        "confidence_boost": 0.3
    },
    "Mamaearth": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "likely_L3": ["Baby Creams & Lotions", "Baby Oil & Shampoo", "Baby Bath", "Baby Laundry", "Baby Oral Care"],
        "confidence_boost": 0.3
    },
    "Little's": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers", "Baby Wipes"],
        "confidence_boost": 0.3
    },
    
    # Baby Food & Formula Brands
    "Nestle": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "likely_L3": ["Infant Formula", "Baby Food"],
        "confidence_boost": 0.3
    },
    "Lactogen": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "likely_L3": ["Infant Formula"],
        "confidence_boost": 0.4
    },
    "Cerelac": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "likely_L3": ["Baby Food"],
        "confidence_boost": 0.4
    },
    "Happa": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "likely_L3": ["Organic Baby Food", "Baby Food"],
        "confidence_boost": 0.3
    },
    
    # Feeding & Nursing Brands
    "Princy": {
        "L1": "Baby Care",
        "L2": "Feeding & Nursing",
        "likely_L3": ["Sippers & Bottles", "Baby Dishes & Utensils"],
        "confidence_boost": 0.2
    },
    
    # Maternity Brands
    "Horlicks Mother's": {
        "L1": "Baby Care",
        "L2": "Mothers & Maternity",
        "likely_L3": ["Maternity Health Supplements"],
        "confidence_boost": 0.4
    },
    "Horlicks Mother's Plus": {
        "L1": "Baby Care",
        "L2": "Mothers & Maternity",
        "likely_L3": ["Maternity Health Supplements"],
        "confidence_boost": 0.4
    },
    
    # Additional Baby Care Brands ⭐ EXPANDED
    "Mee Mee": {
        "L1": "Baby Care",
        "L2": "Baby Accessories",
        "likely_L3": ["Soothers & Teethers", "Baby Fashion Accessories"],
        "confidence_boost": 0.2
    },
    "Pigeon": {
        "L1": "Baby Care",
        "L2": "Feeding & Nursing",
        "likely_L3": ["Sippers & Bottles", "Baby Dishes & Utensils"],
        "confidence_boost": 0.3
    },
    "Farex": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "likely_L3": ["Baby Food", "Infant Formula"],
        "confidence_boost": 0.3
    },
    "Similac": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "likely_L3": ["Infant Formula"],
        "confidence_boost": 0.4
    },
    "Enfamil": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "likely_L3": ["Infant Formula"],
        "confidence_boost": 0.4
    },
    "Himalaya": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "likely_L3": ["Baby Creams & Lotions", "Baby Oil & Shampoo", "Baby Bath"],
        "confidence_boost": 0.2
    },
    "Jungle": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Baby Wipes"],
        "confidence_boost": 0.2
    },
    "Super Cute": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "likely_L3": ["Diapers"],
        "confidence_boost": 0.3
    },
}


# ============================================================================
# PRODUCT GROUP → CATEGORY MAPPINGS (Baby Care Specific)
# ============================================================================

PRODUCT_GROUP_RULES = {
    # Diapers
    "diapers": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "L3": "Diapers",
        "confidence_boost": 0.5
    },
    "small_diapers": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "L3": "Diapers",
        "confidence_boost": 0.5
    },
    "medium_diapers": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "L3": "Diapers",
        "confidence_boost": 0.5
    },
    "large_diapers": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "L3": "Diapers",
        "confidence_boost": 0.5
    },
    "pant_style_diapers": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "L3": "Diapers",
        "confidence_boost": 0.5
    },
    "taped_diapers": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "L3": "Diapers",
        "confidence_boost": 0.5
    },
    "BABY-DIAPER": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "L3": "Diapers",
        "confidence_boost": 0.5
    },
    
    # Baby Wipes
    "baby-wipes": {
        "L1": "Baby Care",
        "L2": "Diapers & Wipes",
        "L3": "Baby Wipes",
        "confidence_boost": 0.5
    },
    
    # Baby Bath & Hygiene
    "baby-bath": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Bath",
        "confidence_boost": 0.4
    },
    "baby-creams-lotions": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Creams & Lotions",
        "confidence_boost": 0.5
    },
    "baby_body_lotion": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Creams & Lotions",
        "confidence_boost": 0.5
    },
    "lotions": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Creams & Lotions",
        "confidence_boost": 0.3
    },
    "baby-oil-shampoo": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Oil & Shampoo",
        "confidence_boost": 0.5
    },
    "skin_oil_fortified_oil": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Oil & Shampoo",
        "confidence_boost": 0.4
    },
    "oil": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Oil & Shampoo",
        "confidence_boost": 0.2
    },
    "baby-powder": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Powder",
        "confidence_boost": 0.5
    },
    "baby-laundry": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Laundry",
        "confidence_boost": 0.5
    },
    "baby-oral-care": {
        "L1": "Baby Care",
        "L2": "Baby Bath & Hygiene",
        "L3": "Baby Oral Care",
        "confidence_boost": 0.5
    },
    
    # Baby Food & Formula
    "infant-formula": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "L3": "Infant Formula",
        "confidence_boost": 0.5
    },
    "stage_3": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "L3": "Infant Formula",
        "confidence_boost": 0.4
    },
    "regular_popular_infant_formula": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "L3": "Infant Formula",
        "confidence_boost": 0.4
    },
    "baby-food": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "L3": "Baby Food",
        "confidence_boost": 0.5
    },
    "organic-baby-food": {
        "L1": "Baby Care",
        "L2": "Baby Food & Formula",
        "L3": "Organic Baby Food",
        "confidence_boost": 0.5
    },
    
    # Maternity
    "maternity-health-supplements": {
        "L1": "Baby Care",
        "L2": "Mothers & Maternity",
        "L3": "Maternity Health Supplements",
        "confidence_boost": 0.5
    },
}


# ============================================================================
# KEYWORD → CATEGORY EXCLUSION RULES
# ============================================================================

# If these keywords are present, EXCLUDE certain categories
EXCLUSION_RULES = {
    # Diaper-related exclusions
    "wipes": {
        "exclude_L3": ["Diapers", "Nappies & Rash Cream"]
    },
    "wet": {
        "exclude_L3": ["Diapers"]  # If "wet" appears, likely wipes not diapers
    },
    
    # Formula vs Food exclusions
    "formula": {
        "exclude_L3": ["Baby Food", "Organic Baby Food"]
    },
    "cerelac": {
        "exclude_L3": ["Infant Formula"]
    },
    "porridge": {
        "exclude_L3": ["Infant Formula"]
    },
    
    # Bath vs Oral Care
    "toothpaste": {
        "exclude_L3": ["Baby Bath", "Baby Creams & Lotions", "Baby Oil & Shampoo"]
    },
    "toothbrush": {
        "exclude_L3": ["Baby Bath", "Baby Creams & Lotions", "Baby Oil & Shampoo"]
    },
    
    # Oil vs Lotion vs Powder
    "oil": {
        "exclude_L3": ["Baby Creams & Lotions", "Baby Powder", "Baby Bath"]
    },
    "lotion": {
        "exclude_L3": ["Baby Oil & Shampoo", "Baby Powder"]
    },
    "powder": {
        "exclude_L3": ["Baby Oil & Shampoo", "Baby Creams & Lotions"]
    },
    "cream": {
        "exclude_L3": ["Baby Oil & Shampoo", "Baby Powder"]
    },
    
    # Shampoo vs Soap
    "shampoo": {
        "exclude_L3": ["Baby Bath", "Baby Creams & Lotions"]
    },
    "soap": {
        "exclude_L3": ["Baby Oil & Shampoo", "Baby Creams & Lotions"]
    },
    
    # Feeding accessories
    "bottle": {
        "exclude_L3": ["Baby Dishes & Utensils", "Bibs & Napkins"]
    },
    "sipper": {
        "exclude_L3": ["Baby Dishes & Utensils", "Bibs & Napkins"]
    },
    
    # Maternity vs Baby
    "pregnancy": {
        "exclude_L2": ["Baby Food & Formula", "Baby Bath & Hygiene", "Diapers & Wipes"]
    },
    "lactation": {
        "exclude_L2": ["Baby Food & Formula", "Baby Bath & Hygiene", "Diapers & Wipes"]
    },
    "mother": {
        "exclude_L3": ["Infant Formula", "Baby Food"]  # Unless it's "Mother Dairy" brand
    },
}


# ============================================================================
# HIERARCHICAL CONSISTENCY RULES
# ============================================================================

# Enforce that L2 must be a child of L1, and L3 must be a child of L2
# These are loaded from the taxonomy file and enforced in classification

ENFORCE_HIERARCHICAL_CONSISTENCY = True  # Set False to allow cross-hierarchy


# ============================================================================
# SPECIAL CASE HANDLING RULES (Baby Care Specific)
# ============================================================================

SPECIAL_CASE_RULES = {
    # Organic products
    "organic_baby_products": {
        "condition": lambda sku: "organic" in sku.get("ds_about_the_product", "").lower() or
                                  "organic" in sku.get("sku_name", "").lower(),
        "action": {
            "priority_L3": "Organic Baby Food",
            "confidence_boost": 0.2
        }
    },
    
    # Age-specific formula (12+ months)
    "toddler_formula": {
        "condition": lambda sku: any(term in sku.get("ds_about_the_product", "").lower() 
                                     for term in ["12 months", "18 months", "12-18", "stage 3", "follow-up"]),
        "action": {
            "priority_L3": "Infant Formula",
            "add_tag": "toddler_stage",
            "confidence_boost": 0.1
        }
    },
    
    # Newborn products
    "newborn_specific": {
        "condition": lambda sku: any(term in sku.get("ds_about_the_product", "").lower() 
                                     for term in ["newborn", "new born", "0-3 months", "nb-s"]),
        "action": {
            "add_tag": "newborn",
            "confidence_boost": 0.1
        }
    },
    
    # Diaper size indicators
    "diaper_size_large": {
        "condition": lambda sku: any(size in sku.get("product_group", "").lower() 
                                     for size in ["large", "xl", "extra-large", "12-17"]),
        "action": {
            "priority_L3": "Diapers",
            "add_tag": "large_size",
            "confidence_boost": 0.1
        }
    },
    
    # Combo packs (multiple products)
    "combo_pack": {
        "condition": lambda sku: "combo" in sku.get("sku_name", "").lower() or
                                  "multipack" in sku.get("sku_name", "").lower() or
                                  "+" in sku.get("sku_name", ""),
        "action": {
            "add_tag": "combo_pack",
            "confidence_penalty": -0.05  # Slightly reduce confidence for manual review
        }
    },
    
    # Lactose-free formula
    "lactose_free": {
        "condition": lambda sku: "lactose free" in sku.get("ds_about_the_product", "").lower() or
                                  "lactose-free" in sku.get("sku_name", "").lower(),
        "action": {
            "priority_L3": "Lactose Free Baby Food & Formula",
            "confidence_boost": 0.3
        }
    },
}


# ============================================================================
# VALIDATION RULES FOR LLM JUDGE
# ============================================================================

# These rules are checked by the LLM Judge in Layer 4
JUDGE_VALIDATION_RULES = [
    {
        "rule_id": "brand_consistency",
        "description": "Check if classified category aligns with known brand categories (e.g., Pampers → Diapers)",
        "severity": "medium"
    },
    {
        "rule_id": "product_group_alignment",
        "description": "Verify product_group matches the L3 classification (e.g., baby-wipes → Baby Wipes)",
        "severity": "high"
    },
    {
        "rule_id": "keyword_presence",
        "description": "Verify that L3 category keywords appear in product name or data sections",
        "severity": "high"
    },
    {
        "rule_id": "exclusion_compliance",
        "description": "Ensure no exclusion rules are violated (e.g., 'wipes' → not classified as Diapers)",
        "severity": "high"
    },
    {
        "rule_id": "hierarchical_validity",
        "description": "Confirm L1→L2→L3 path exists in taxonomy master",
        "severity": "critical"
    },
    {
        "rule_id": "age_appropriateness",
        "description": "For formula/food, check if age mentioned in product matches category (infant vs toddler)",
        "severity": "medium"
    },
    {
        "rule_id": "nutritional_info_check",
        "description": "If ds_nutritional_facts present, should be Baby Food or Infant Formula",
        "severity": "medium"
    },
    {
        "rule_id": "ingredient_safety",
        "description": "For baby products, verify ingredients/composition mentioned are appropriate for category",
        "severity": "low"
    },
]


# ============================================================================
# CONFIDENCE ADJUSTMENT FACTORS (Baby Care Specific)
# ============================================================================

# Fine-tune confidence scores based on data quality and Baby Care specifics
CONFIDENCE_ADJUSTMENTS = {
    # Data completeness
    "missing_description": -0.2,           # Penalize if description is empty
    "missing_features": -0.1,              # Penalize if features (ds_features) is empty
    "missing_about_product": -0.3,         # Heavy penalty if ds_about_the_product is empty
    
    # Data richness
    "brand_present": +0.1,                 # Boost if brand is known
    "product_group_present": +0.15,        # Boost if product group is present
    "multiple_keywords_matched": +0.2,     # Boost if >3 taxonomy keywords matched
    
    # Baby Care specific
    "has_nutritional_facts": +0.15,        # Boost if nutritional facts present (likely food/formula)
    "has_age_specification": +0.1,         # Boost if age mentioned (helps distinguish categories)
    "has_ingredients": +0.1,               # Boost if ingredients/composition present
    "has_usage_instructions": +0.05,       # Boost if ds_how_to_use present
    
    # Quality signals
    "detailed_features": +0.15,            # Boost if ds_features has >200 chars
    "detailed_about": +0.1,                # Boost if ds_about_the_product has >300 chars
    
    # Warning signals
    "very_short_name": -0.15,              # Penalty if sku_name < 10 chars (likely incomplete)
    "combo_product": -0.05,                # Slight penalty for combo packs (need review)
    "special_characters": -0.05,           # Penalty if name has weird characters
}


# ============================================================================
# BABY CARE CATEGORY KEYWORDS (for Layer 1 matching)
# ============================================================================

# Category-specific keywords that strongly indicate a particular L3 category
# ⭐ EXPANDED significantly to compensate for unreliable product_group
CATEGORY_KEYWORDS = {
    "Diapers": [
        # Core keywords
        "diaper", "diapers", "nappy", "nappies", "pant", "pants",
        # Features
        "absorb", "absorption", "absorbent", "dry", "dryness", "wetness", 
        "leak", "leakage", "magic gel", "gel lock", "bubble bed",
        # Types
        "baby dry", "active baby", "premium soft", "extra absorb", "wonder pants",
        "pant style", "tape style", "pull up", "disposable",
        # Size indicators
        "newborn", "small", "medium", "large", "extra large", "xl", "xxl",
        "0-5 kg", "3-6 kg", "6-11 kg", "9-14 kg", "12-17 kg",
        # Brands specific
        "pampers", "huggies", "mamypoko", "mamy poko"
    ],
    "Baby Wipes": [
        "wipes", "wet wipes", "baby wipes", "tissue", "wet tissue",
        "clean", "cleansing", "gentle", "soft", "moist",
        "skincare wipes", "skin care", "refreshing",
        "alcohol free", "unscented", "fragrance free"
    ],
    "Infant Formula": [
        # Formula types
        "formula", "infant formula", "baby formula", "follow-up",
        "lactogen", "similac", "enfamil", "nan", "farex",
        # Nutrients
        "protein", "whey", "dha", "nutrition", "vitamins",
        "iron", "calcium", "nutrients",
        # Stages
        "stage 1", "stage 2", "stage 3", "stage 4",
        "0-6 months", "6-12 months", "12-18 months", "18-24 months",
        # Special
        "lactose free", "soy based", "hypoallergenic"
    ],
    "Baby Food": [
        "cerelac", "baby food", "toddler food", "infant food",
        "porridge", "sprouted", "ragi", "wheat", "rice",
        "organic", "multigrain", "fruit puree", "vegetable puree",
        "6 months", "8 months", "10 months", "12 months"
    ],
    "Organic Baby Food": [
        "organic", "organic baby food", "organic porridge",
        "natural", "preservative free", "no added sugar",
        "happa", "organic ragi"
    ],
    "Baby Creams & Lotions": [
        "lotion", "cream", "body lotion", "baby lotion",
        "moisture", "moisturizer", "moisturizing", "nourish", "nourishing",
        "soft skin", "smooth skin", "hydrate", "hydrating",
        "daily care", "baby cream", "body cream"
    ],
    "Baby Oil & Shampoo": [
        # Oil
        "oil", "massage oil", "baby oil", "almond oil", "coconut oil",
        "olive oil", "mineral oil", "vitamin e oil",
        "massage", "nourishing oil",
        # Shampoo
        "shampoo", "hair care", "hair wash", "gentle shampoo",
        "no tears", "tear free", "mild shampoo"
    ],
    "Baby Powder": [
        "powder", "talc", "talcum powder", "baby powder",
        "prickly heat", "dusting powder", "moisture absorb",
        "anti rash", "cooling powder"
    ],
    "Baby Bath": [
        "bath", "wash", "body wash", "baby wash",
        "soap", "bathing", "cleansing", "cleanser",
        "top to toe", "head to toe", "gentle soap",
        "bath time", "bathing bar", "liquid soap"
    ],
    "Baby Laundry": [
        "laundry", "detergent", "fabric wash", "baby laundry",
        "gentle wash", "clothing wash", "baby clothes",
        "bio enzyme", "plant based", "fabric cleaner"
    ],
    "Baby Oral Care": [
        "toothpaste", "toothbrush", "tooth brush",
        "oral care", "dental", "dental care",
        "gum care", "fluoride free", "berry blast",
        "kids toothpaste", "baby toothpaste"
    ],
    "Sippers & Bottles": [
        "bottle", "sipper", "feeding bottle", "baby bottle",
        "nipple", "feeder", "feeding", "drinking bottle",
        "spout", "straw", "sippy cup", "training cup",
        "bpa free bottle", "anti colic"
    ],
    "Baby Dishes & Utensils": [
        "bowl", "plate", "spoon", "fork", "utensil",
        "feeding bowl", "feeding plate", "baby bowl",
        "food container", "lunch box", "snack box"
    ],
    "Bibs & Napkins": [
        "bib", "bibs", "napkin", "feeding bib",
        "drool bib", "bandana bib", "burp cloth"
    ],
    "Soothers & Teethers": [
        "soother", "pacifier", "teether", "teething",
        "dummy", "orthodontic", "silicone teether",
        "teething toy", "gum soother"
    ],
    "Baby Gear & Outdoor": [
        "stroller", "pram", "baby carrier", "car seat",
        "high chair", "walker", "rocker", "swing",
        "playpen", "crib", "bassinet", "travel cot"
    ],
    "Baby Toys": [
        "toy", "toys", "rattle", "plush", "soft toy",
        "musical toy", "activity toy", "teething toy",
        "sensory toy", "educational toy"
    ],
    "Maternity Health Supplements": [
        "pregnancy", "lactation", "mother", "prenatal", "postnatal",
        "horlicks mother", "maternal", "pregnant", "expecting",
        "breastfeeding", "nursing mother", "mom nutrition",
        "folic acid", "iron supplement", "pregnancy vitamin"
    ],
    "Maternity Personal Care": [
        "maternity", "pregnancy care", "belly cream", "stretch marks",
        "nursing pads", "breast pads", "maternity belt",
        "pregnancy pillow", "nursing bra"
    ],
    "Baby Gift Sets": [
        "gift", "gift set", "gift pack", "combo", "collection",
        "starter kit", "essentials kit", "baby care set"
    ],
    "Nappies & Rash Cream": [
        "nappy", "nappies", "cloth diaper", "reusable",
        "rash cream", "diaper rash", "zinc oxide", "barrier cream"
    ],
    "Baby Health": [
        "thermometer", "nasal aspirator", "dropper", "medicine",
        "vaporizer", "nebulizer", "health monitor"
    ],
    "Baby Fashion Accessories": [
        "cap", "mittens", "booties", "socks", "headband",
        "hair clip", "hair band", "baby clothes accessory"
    ],
}
