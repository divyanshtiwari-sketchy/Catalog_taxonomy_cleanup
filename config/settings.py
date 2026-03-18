"""
Main configuration file for SKU Taxonomy Classification System
Controls batch size, confidence thresholds, and system behavior
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================================
# EXECUTION SETTINGS
# ============================================================================

# Number of SKUs to process in this run (set to None for entire dataset)
NUM_SKUS_TO_PROCESS = 1000  # ⭐ Change this to test on different batch sizes
# Examples:
#   - NUM_SKUS_TO_PROCESS = 100      # Test run
#   - NUM_SKUS_TO_PROCESS = 1000     # Mid-size batch
#   - NUM_SKUS_TO_PROCESS = None     # Process all SKUs (8087 Baby Care SKUs)

# Starting row offset (for resuming from specific point)
START_ROW_OFFSET = 0  # ⭐ Set to resume from a specific row

# Batch size for processing (internal batching)
BATCH_SIZE = 50  # Process 50 SKUs at a time for memory efficiency


# ============================================================================
# CONFIDENCE THRESHOLDS (0.0 to 1.0)
# ============================================================================

# Layer 1: Rule-based classifier
# If confidence >= threshold, accept classification
# If confidence < threshold, pass to Layer 2
# ⭐ Note: product_group is unreliable (system-generated, not reviewed)
#          Layer 1 uses keyword + brand matching as primary method
#          product_group is used as a weak hint only
LAYER1_CONFIDENCE_THRESHOLD = 0.80  # ⭐ Lowered from 0.85 to improve coverage without product_group dependency

# Layer 2: Embedding-based similarity
# If cosine similarity >= threshold, accept classification
# If similarity < threshold, pass to Layer 3
# ⭐ Note: Similarity scores for Baby Care products typically range 0.3-0.7
#          Threshold tuned based on empirical testing to balance coverage vs accuracy
#          Too high (0.75): No matches
#          Too low (0.50): May accept incorrect matches
LAYER2_CONFIDENCE_THRESHOLD = 0.70  # ⭐ Balanced threshold for good precision

# Layer 3: LLM Evaluator
# If LLM confidence >= threshold, pass to Layer 4 (Judge)
# If confidence < threshold, send to human review
LAYER3_CONFIDENCE_THRESHOLD = 0.70  # ⭐ Adjust for LLM certainty

# Layer 4: LLM Judge approval threshold
# If judge score >= threshold, accept and save
# If judge score < threshold, send back to Layer 3 or human review
JUDGE_APPROVAL_THRESHOLD = 0.80  # ⭐ Higher = stricter quality control


# ============================================================================
# LAYER 3 REWORK SETTINGS
# ============================================================================

# Maximum number of times Layer 3 can rework a SKU after judge rejection
MAX_REWORK_ATTEMPTS = 2  # ⭐ Prevent infinite loops

# Whether to enable rework loop (set False to skip rework and go straight to human review)
ENABLE_REWORK_LOOP = True  # ⭐ Toggle rework feature


# ============================================================================
# LLM PROVIDER SETTINGS
# ============================================================================

# Choose LLM provider: "azure_openai", "openai", "gemini", "local"
LLM_PROVIDER = "azure_openai"  # ⭐ Using Azure OpenAI

# Azure OpenAI Settings (BigBasket)
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION")

# Standard API Keys (fallback)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Model names
OPENAI_MODEL = "gpt-4o"  # Standard OpenAI
GEMINI_MODEL = "gemini-1.5-pro"  # Google Gemini
AZURE_MODEL = "gpt-4"  # Azure deployment uses GPT-4

# Temperature settings (0.0 = deterministic, 1.0 = creative)
LLM_TEMPERATURE = 0.1  # ⭐ Low temperature for consistent classification


# ============================================================================
# EMBEDDING MODEL SETTINGS
# ============================================================================

# Sentence transformer model for Layer 2
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
# Alternatives:
#   - "sentence-transformers/all-mpnet-base-v2" (higher quality, slower)
#   - "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" (multilingual)


# ============================================================================
# FILE PATHS ⭐ UPDATED FOR NEW INPUT FILES
# ============================================================================

# Input files
TAXONOMY_FILE = "Input files/Taxonomy_new_17Mar.csv"
SKU_METADATA_RUBRIC = "Input files/SKU_metadata.csv"  # Not used anymore, kept for reference
INCOMING_SKUS_FILE = "Input files/Baby_care_SKUs_parsed.csv"  # ⭐ Using parsed file with data sections

# Output files
OUTPUT_CLASSIFICATIONS = "output/classifications.csv"
OUTPUT_HUMAN_REVIEW_QUEUE = "output/human_review_queue.csv"
OUTPUT_METRICS_REPORT = "output/metrics_report.json"
OUTPUT_LOGS = "output/logs/"


# ============================================================================
# LOGGING SETTINGS
# ============================================================================

LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
ENABLE_DETAILED_LOGGING = True  # Log every SKU classification decision
SAVE_INTERMEDIATE_RESULTS = True  # Save results after each layer


# ============================================================================
# PERFORMANCE SETTINGS
# ============================================================================

# Enable parallel processing for embedding generation
USE_PARALLEL_EMBEDDINGS = True
NUM_WORKERS = 4  # Number of parallel workers

# Cache embeddings to disk (speeds up repeated runs)
CACHE_TAXONOMY_EMBEDDINGS = True
CACHE_DIR = "cache/"


# ============================================================================
# SKU METADATA FIELD WEIGHTS (for Layer 1 rule-based matching)
# ============================================================================

# Field weights for combining text from multiple SKU fields
# Higher weight = more important for classification

# ⚠️ IMPORTANT: product_group is system-generated (not reviewed)
#    - Present in ~80% of SKUs
#    - May be empty or inaccurate
#    - Used as WEAK SIGNAL (hint) only, not primary classification method
#    - Keyword matching must support the product_group suggestion

FIELD_WEIGHTS = {
    'sku_name': 3.0,                    # Product name (most important, always reliable)
    'ds_about_the_product': 2.5,        # About section (rich, reliable)
    'ds_features': 2.3,                 # Features (rich, reliable)
    'sku_description': 2.0,             # Product description
    'product_group': 1.5,               # Product group (unreliable, use as hint only) ⭐ REDUCED
    'parent_product_group': 1.2,        # Parent group (unreliable) ⭐ REDUCED
    'ds_benefits': 1.5,                 # Benefits section
    'ds_composition': 1.5,              # Composition/Ingredients
    'ds_ingredients': 1.5,              # Ingredients section
    'ds_specification': 1.3,            # Specifications
    'ds_how_to_use': 1.0,               # How to use
    'ds_nutritional_facts': 1.0,        # Nutritional facts
}


# ============================================================================
# DATA SECTION CONFIGURATION
# ============================================================================

# Data sections available in the parsed SKU file
# These are extracted from the data_sections column
AVAILABLE_DATA_SECTIONS = [
    'ds_about_the_product',
    'ds_ingredients',
    'ds_how_to_prepare',
    'ds_how_to_use',
    'ds_benefits',
    'ds_storage',
    'ds_specification',
    'ds_care_instruction',
    'ds_it_contains',
    'ds_composition',
    'ds_features',
    'ds_ingredient',
    'ds_storage_and_uses',
    'ds_nutritional_facts',
    'ds_warranty',
    'ds_applications',
    'ds_feeding_instructions',
    'ds_nutrition_and_health_benefits',
    'ds_cooking_instructions',
    'ds_how_to_prepare_and_nutritional_facts',
    'ds_sourcing',
    'ds_water_ratio',
    'ds_age_and_length',
    'ds_what_you_need',
    'ds_know_about_your_mutton',
    'ds_steps_to_harvest_fresh_mushrooms',
    'ds_cooking_time',
    'ds_disclaimer',
    'ds_where_to_use',
    'ds_warranty_and_service_information',
    'ds_package_contains',
    'ds_application_video',
    'ds_health_benefits',
    'ds_from_the_brand',
    'ds_more_about_the_product_from_brand',
    'ds_frequently_asked_questions',
    'ds_other_product_info',
    'ds_return_policy'
]

# Which data sections to use for classification (in addition to core fields)
# These will be combined based on FIELD_WEIGHTS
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
