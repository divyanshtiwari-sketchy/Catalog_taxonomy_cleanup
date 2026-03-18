# SKU Taxonomy Classification System - Architecture Documentation

**Version:** 3.0 (LangGraph-Enhanced)  
**Last Updated:** March 17, 2026  
**Company:** BigBasket  
**Purpose:** Automated classification of 1 million products into L1/L2/L3 taxonomy structure  
**Orchestration:** LangGraph (graph-based workflow engine)

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Orchestration Layer: LangGraph](#orchestration-layer-langgraph)
3. [Architecture Diagram](#architecture-diagram)
4. [Layer-by-Layer Details](#layer-by-layer-details)
5. [Configuration System](#configuration-system)
6. [Data Flow](#data-flow)
7. [Module Structure](#module-structure)
8. [Technology Stack](#technology-stack)
9. [Performance Metrics](#performance-metrics)
10. [Implementation Roadmap](#implementation-roadmap)

---

## System Overview

### Problem Statement

As the Product head of a quick commerce company with 1 million products, we need an automated system to categorize incoming SKUs into a predefined taxonomy structure with three levels:
- **L1**: Top-level category (e.g., "Beauty & Hygiene")
- **L2**: Mid-level category (e.g., "Oral Care")
- **L3**: Specific category (e.g., "Toothpaste")

### Solution Approach

A **5-layer hybrid classification system** combining:
1. **Rule-based matching** (fast, deterministic)
2. **Embedding-based similarity** (semantic understanding)
3. **LLM evaluation** (intelligent classification)
4. **LLM quality judging** (validation & quality control)
5. **Human review** (edge cases & continuous learning)

### Key Features

✅ **Config-Driven**: All thresholds, rules, and prompts in configuration files  
✅ **LangGraph Orchestration**: Graph-based workflow with automatic state management  
✅ **Batch Processing**: Process 100, 1K, 10K, or entire dataset  
✅ **Quality Control**: LLM Judge validates classifications before acceptance  
✅ **Rework Loop**: Rejected classifications get feedback and retry (natural graph cycles)  
✅ **Checkpointing**: Fault-tolerant processing with resume capability  
✅ **Audit Trail**: Complete logging of classification decisions  
✅ **Active Learning**: Human feedback improves system over time  

---

## Orchestration Layer: LangGraph

### Why LangGraph?

We use **LangGraph** (built on LangChain) as the orchestration layer instead of custom Python loops. LangGraph provides:

#### ✅ Key Benefits

1. **Automatic State Management**
   - No manual tracking of `rework_attempts`, `confidence`, `judge_feedback`
   - Type-safe state transitions between layers
   - Eliminates entire classes of state-related bugs

2. **Natural Rework Loops**
   - Graph cycles represent rework flow perfectly
   - Simple edge: `workflow.add_edge("rework", "judge")`
   - No manual while loops or retry counters

3. **Conditional Routing**
   - Declarative routing logic (not nested if/else)
   - Easy to visualize and understand
   - Config-driven thresholds still work

4. **Checkpointing & Fault Tolerance**
   - Built-in checkpoint system
   - Resume from any point if processing fails
   - Critical for processing 1M SKUs reliably

5. **Human-in-the-Loop Support**
   - Native interrupt/resume capabilities
   - Pause workflow for human review
   - Resume with human decisions

6. **Visualization & Debugging**
   - Auto-generate workflow diagrams
   - Stream execution events in real-time
   - Better observability

#### Trade-offs Accepted

- **Learning curve**: 1-2 weeks (acceptable investment)
- **Dependencies**: +10 packages (langgraph, langchain-core, etc.)
- **Overhead**: ~1-2ms per SKU (negligible vs 500-2000ms LLM calls)

**See `LANGGRAPH_ANALYSIS.md` for detailed pros/cons comparison.**

### LangGraph State Schema

```python
from typing import TypedDict

class ClassificationState(TypedDict):
    # SKU Metadata
    sku_id: str
    product_name: str
    product_group: str
    brand: str
    description: str
    features: str
    ingredients: str
    pack_size: str
    
    # Classification Results
    L1: str
    L2: str
    L3: str
    confidence: float
    
    # Workflow State
    current_layer: str
    classified_by: str
    judge_score: float
    rework_attempts: int
    
    # Layer 2 Candidates
    candidate_categories: list
    
    # Judge Feedback
    judge_feedback: str
    violated_rules: list
    suggested_improvements: str
```

### LangGraph Workflow Definition

```python
from langgraph.graph import StateGraph, END

# Create graph
workflow = StateGraph(ClassificationState)

# Add nodes (each layer is a node)
workflow.add_node("layer1_rules", layer1_classify)
workflow.add_node("layer2_embeddings", layer2_classify)
workflow.add_node("layer3_llm_evaluator", layer3_classify)
workflow.add_node("layer4_llm_judge", layer4_evaluate)
workflow.add_node("rework", layer3_rework)
workflow.add_node("human_review", human_review_node)
workflow.add_node("save_classification", save_result)

# Define conditional routing
def route_after_layer1(state):
    return "save" if state["confidence"] >= 0.85 else "layer2"

def route_after_layer2(state):
    return "save" if state["confidence"] >= 0.75 else "layer3"

def route_after_layer3(state):
    return "judge" if state["confidence"] >= 0.70 else "human_review"

def route_after_judge(state):
    if state["judge_score"] >= 0.80:
        return "save"
    elif state["rework_attempts"] < 2:
        return "rework"
    return "human_review"

# Add conditional edges
workflow.add_conditional_edges("layer1_rules", route_after_layer1, {
    "save": "save_classification",
    "layer2": "layer2_embeddings"
})

workflow.add_conditional_edges("layer2_embeddings", route_after_layer2, {
    "save": "save_classification",
    "layer3": "layer3_llm_evaluator"
})

workflow.add_conditional_edges("layer3_llm_evaluator", route_after_layer3, {
    "judge": "layer4_llm_judge",
    "human_review": "human_review"
})

workflow.add_conditional_edges("layer4_llm_judge", route_after_judge, {
    "save": "save_classification",
    "rework": "rework",
    "human_review": "human_review"
})

# Rework loops back to judge
workflow.add_edge("rework", "layer4_llm_judge")

# End nodes
workflow.add_edge("save_classification", END)
workflow.add_edge("human_review", END)

# Set entry point and compile
workflow.set_entry_point("layer1_rules")
app = workflow.compile()

# Run for each SKU
for sku in incoming_skus:
    result = app.invoke(sku)
```

### Checkpointing Example

```python
from langgraph.checkpoint.sqlite import SqliteSaver

# Add persistent checkpointing
checkpointer = SqliteSaver("checkpoints.db")
app = workflow.compile(checkpointer=checkpointer)

# Process with fault tolerance
for sku in incoming_skus:
    try:
        result = app.invoke(
            sku,
            config={"thread_id": sku["sku_id"]}  # Unique checkpoint per SKU
        )
    except Exception as e:
        # On crash, resume from last checkpoint
        logger.error(f"Error processing {sku['sku_id']}, will resume from checkpoint")
```

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         INCOMING SKU FEED                                    │
│    (Product name, description, brand, features, ingredients, pack size)      │
│                                                                              │
│    Configuration: settings.NUM_SKUS_TO_PROCESS = 100 / 1000 / None (all)    │
└────────────────────────────────┬────────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    LAYER 1: RULE-BASED CLASSIFIER                            │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │ • Taxonomy keyword index (pre-built)                        │            │
│  │ • BB brand → category mappings (config/bb_rules.py)         │            │
│  │ • Product group pattern matching                            │            │
│  │ • Hierarchical matching (L1 → L2 → L3)                      │            │
│  │ • Exclusion rules enforcement                               │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                                                              │
│  Decision: confidence >= config.LAYER1_CONFIDENCE_THRESHOLD (0.85)           │
│    ✅ ACCEPT → Save classification                                           │
│    ❌ REJECT → Pass to Layer 2                                               │
│                                                                              │
│  Expected Coverage: 40-50% of SKUs                                           │
│  Processing Time: ~0ms per SKU (instant)                                     │
└────────────────────────────────┬────────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│              LAYER 2: EMBEDDING-BASED SIMILARITY SEARCH                      │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │ • Pre-computed taxonomy embeddings (706 paths, cached)      │            │
│  │ • Generate SKU embedding (title + description + features)   │            │
│  │ • Cosine similarity search → Top 5 candidates               │            │
│  │ • Model: sentence-transformers/all-MiniLM-L6-v2             │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                                                              │
│  Decision: similarity >= config.LAYER2_CONFIDENCE_THRESHOLD (0.75)           │
│    ✅ ACCEPT → Save classification                                           │
│    ❌ REJECT → Pass to Layer 3 (with top 5 candidates)                       │
│                                                                              │
│  Expected Coverage: 35-40% of remaining SKUs                                 │
│  Processing Time: ~10-20ms per SKU (CPU)                                     │
└────────────────────────────────┬────────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│               LAYER 3: LLM EVALUATOR (Classifier)                            │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │ • Receives: SKU metadata + top 5 candidate categories       │            │
│  │ • Prompt: config/prompts.ACTIVE_LLM_EVALUATOR_PROMPT        │            │
│  │ • Applies: BB custom rules (brand, exclusions, hierarchies) │            │
│  │ • Returns: L1/L2/L3 + confidence + reasoning + keywords     │            │
│  │ • LLM Options: OpenAI GPT-4, Gemini Pro, or Local LLM       │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                                                              │
│  Decision: confidence >= config.LAYER3_CONFIDENCE_THRESHOLD (0.70)           │
│    ✅ ACCEPT → Pass to Layer 4 (Judge) for validation                        │
│    ❌ REJECT → Human review queue                                            │
│                                                                              │
│  Expected Coverage: 10-15% of remaining SKUs                                 │
│  Processing Time: ~500-2000ms per SKU (API latency)                          │
│  Cost: ~$0.01-0.015 per SKU (GPT-4) or ~$0.002 per SKU (Gemini)             │
└────────────────────────────────┬────────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│           LAYER 4: LLM JUDGE (Quality Validation) ⭐ NEW                      │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │ • Evaluates Layer 3 classification quality                  │            │
│  │ • Prompt: config/prompts.ACTIVE_LLM_JUDGE_PROMPT            │            │
│  │ • Validation checks:                                        │            │
│  │   - Accuracy (40% weight): Logical fit?                     │            │
│  │   - Rule compliance (30%): BB rules followed?               │            │
│  │   - Reasoning quality (20%): Sound logic?                   │            │
│  │   - Confidence alignment (10%): Scores match?               │            │
│  │ • Returns: APPROVE / REJECT / UNCERTAIN                     │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                                                              │
│  Decision Tree:                                                              │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │ if judge_score >= config.JUDGE_APPROVAL_THRESHOLD (0.80):   │            │
│  │   → APPROVE: Accept classification ✅                        │            │
│  │                                                             │            │
│  │ elif decision == "REJECT":                                  │            │
│  │   → Send to REWORK LOOP (Layer 3 retry with feedback) 🔄    │            │
│  │                                                             │            │
│  │ elif decision == "UNCERTAIN":                               │            │
│  │   → Send to HUMAN REVIEW QUEUE 👤                            │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                                                              │
│  Expected Coverage: Validates all Layer 3 results                            │
│  Processing Time: ~500-2000ms per SKU (API latency)                          │
└────────────────────────────────┬────────────────────────────────────────────┘
                                 │
                    ┌────────────┴──────────────┐
                    │                           │
                    ▼                           ▼
    ┌───────────────────────────┐   ┌─────────────────────────┐
    │   APPROVE (judge ≥ 0.80)  │   │  REJECT (judge < 0.80)  │
    └───────────┬───────────────┘   └────────────┬────────────┘
                │                                 │
                ▼                                 ▼
    ┌───────────────────────────┐   ┌─────────────────────────────────────────┐
    │  SAVE CLASSIFICATION      │   │   REWORK LOOP ⭐ NEW                     │
    │  (SKU classified!)        │   │                                         │
    └───────────────────────────┘   │ ┌─────────────────────────────────────┐ │
                                    │ │ • Send back to Layer 3 with judge   │ │
                                    │ │   feedback and suggested improvements│ │
                                    │ │ • Modified prompt includes:          │ │
                                    │ │   - Original classification          │ │
                                    │ │   - Judge's rejection reason         │ │
                                    │ │   - Violated rules                   │ │
                                    │ │   - Specific improvements needed     │ │
                                    │ │ • Max attempts: config.MAX_REWORK_   │ │
                                    │ │   ATTEMPTS (default: 2)              │ │
                                    │ │ • After rework → Layer 4 again       │ │
                                    │ └─────────────────────────────────────┘ │
                                    │                                         │
                                    │ Outcomes:                               │
                                    │ ✅ Approved on retry → Save             │
                                    │ ❌ Max attempts reached → Human review  │
                                    └─────────────────────────────────────────┘
                                                    │
                                                    ▼
                                    ┌─────────────────────────────────────────┐
                                    │      HUMAN REVIEW QUEUE                 │
                                    │                                         │
                                    │ Sources:                                │
                                    │ • Layer 3 low confidence (<0.70)        │
                                    │ • Layer 4 "UNCERTAIN" decisions         │
                                    │ • Rework loop max attempts exceeded     │
                                    │                                         │
                                    │ Review Interface:                       │
                                    │ • Display SKU metadata                  │
                                    │ • Show AI suggestions + confidence      │
                                    │ • Manual selection or new category      │
                                    │ • Capture reviewer feedback             │
                                    │                                         │
                                    │ Active Learning:                        │
                                    │ • Feed corrections back to system       │
                                    │ • Update rules based on patterns        │
                                    │ • Track accuracy metrics                │
                                    │                                         │
                                    │ Expected Volume: 5-10% of total SKUs    │
                                    └─────────────┬───────────────────────────┘
                                                  │
                                                  ▼
                                    ┌─────────────────────────────────────────┐
                                    │   CLASSIFIED SKU DATABASE               │
                                    │                                         │
                                    │ Storage Schema:                         │
                                    │ • sku_id, path_id, L1, L2, L3           │
                                    │ • confidence, classified_by             │
                                    │ • judge_score, rework_attempts          │
                                    │ • timestamp, reviewer (if manual)       │
                                    │ • reasoning, matched_keywords           │
                                    │                                         │
                                    │ Audit Trail:                            │
                                    │ • Complete classification history       │
                                    │ • Layer-by-layer decisions              │
                                    │ • Judge feedback & rework logs          │
                                    └─────────────────────────────────────────┘
```

---

## Layer-by-Layer Details

### Layer 1: Rule-Based Classifier

**Purpose:** Fast, deterministic classification using keyword matching and custom business rules

**Algorithm:**

1. **Pre-processing (one-time)**:
   - Build keyword index from taxonomy (L1/L2/L3 names + slugs)
   - Add variations (plurals, hyphenated forms)
   - Load BB brand rules, product group rules, exclusion rules

2. **SKU Processing**:
   ```
   For each SKU:
     1. Combine text: product_name (weight 3.0) + product_group (2.5) + 
                      description (2.0) + features (1.5)
     2. Clean & tokenize text
     3. Match L1 keywords → Get top L1 candidate
     4. Within L1, match L2 keywords → Get top L2
     5. Within L2, match L3 keywords → Get top L3
     6. Apply BB rules:
        - Brand boost (if brand → category mapping exists)
        - Product group boost (if exact match)
        - Exclusion rules (filter invalid categories)
     7. Calculate confidence score:
        base_score = (matched_keywords / total_taxonomy_keywords) × avg_field_weight
        final_confidence = base_score + brand_boost + product_group_boost
     8. If final_confidence >= 0.85 → ACCEPT, else → REJECT
   ```

3. **Example**:
   ```
   SKU: "Colgate MaxFresh Toothpaste Red Gel 150g"
   
   Matched keywords: ["toothpaste", "gel", "paste"]
   Brand rule: "Colgate" → Beauty & Hygiene > Oral Care
   Confidence: 0.64 (base) + 0.30 (brand boost) + 0.20 (product group) = 1.0
   
   Result: ACCEPT
   Classification: Beauty & Hygiene > Oral Care > Toothpaste
   ```

**Configuration:**
- Threshold: `config.LAYER1_CONFIDENCE_THRESHOLD = 0.85`
- Rules: `config/bb_rules.py` (BRAND_CATEGORY_RULES, PRODUCT_GROUP_RULES, EXCLUSION_RULES)

**Performance:**
- Coverage: 40-50% of SKUs
- Speed: ~0ms (instant, no API calls)
- Accuracy: ~90-95% for well-defined categories

---

### Layer 2: Embedding-Based Similarity Search

**Purpose:** Semantic understanding for SKUs where keywords don't match perfectly

**Algorithm:**

1. **Pre-processing (one-time, cached)**:
   ```python
   For each of 706 taxonomy paths:
     text = f"L1: {L1}, L2: {L2}, L3: {L3}"
     embedding = sentence_transformer.encode(text)
     cache_to_disk(embedding)  # If CACHE_TAXONOMY_EMBEDDINGS = True
   ```

2. **SKU Processing**:
   ```
   For each SKU:
     1. Combine text: product_name + description + features
     2. Generate embedding: sku_embedding = model.encode(text)
     3. Compute cosine similarity with all 706 taxonomy embeddings
     4. Retrieve top 5 most similar taxonomy paths
     5. Get similarity score (0.0 to 1.0) for top match
     6. If similarity >= 0.75 → ACCEPT, else → REJECT (with top 5 candidates)
   ```

3. **Example**:
   ```
   SKU: "Aashirvaad Multigrain Atta 5kg"
   
   Top 5 similar categories:
   1. Foodgrains > Atta, Flours & Sooji > Atta Whole Wheat (similarity: 0.78)
   2. Foodgrains > Atta, Flours & Sooji > Multigrain Atta (similarity: 0.82) ✅
   3. Foodgrains > Rice & Rice Products > Rice (similarity: 0.65)
   4. Gourmet > Cereals > Breakfast Cereals (similarity: 0.62)
   5. Bakery > Bakery Snacks > Cookies (similarity: 0.58)
   
   Result: ACCEPT (similarity 0.82 >= 0.75)
   Classification: Foodgrains > Atta, Flours & Sooji > Multigrain Atta
   ```

**Configuration:**
- Threshold: `config.LAYER2_CONFIDENCE_THRESHOLD = 0.75`
- Model: `config.EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"`
- Cache: `config.CACHE_TAXONOMY_EMBEDDINGS = True`

**Performance:**
- Coverage: 35-40% of remaining SKUs (after Layer 1)
- Speed: ~10-20ms per SKU (CPU inference)
- Accuracy: ~85-90% for semantic matches

---

### Layer 3: LLM Evaluator (Classifier)

**Purpose:** Intelligent classification for ambiguous cases using large language models

**Algorithm:**

1. **Input Preparation**:
   ```python
   input = {
     "sku_metadata": {
       "product_name": "...",
       "description": "...",
       "brand": "...",
       "features": "...",
       "ingredients": "..."
     },
     "candidate_categories": [top_5_from_layer2],
     "bb_rules": {
       "brand_rules": {...},
       "exclusion_rules": {...}
     }
   }
   ```

2. **Prompt Construction**:
   ```
   Use template from: config/prompts.ACTIVE_LLM_EVALUATOR_PROMPT
   
   Inject:
   - SKU metadata
   - Top 5 candidate categories with similarity scores
   - BB custom rules to follow
   - Output format (JSON schema)
   ```

3. **LLM Processing**:
   ```
   response = llm.generate(prompt, temperature=0.1)
   
   Expected output:
   {
     "selected_category_number": 2,
     "L1": "Foodgrains, Oil & Masala",
     "L2": "Atta, Flours & Sooji",
     "L3": "Multigrain Atta",
     "confidence": 0.85,
     "reasoning": "Product is multigrain atta based on name and description...",
     "matched_keywords": ["atta", "multigrain", "flour"],
     "applied_rules": ["product_group_boost"]
   }
   ```

4. **Decision**:
   ```
   If confidence >= 0.70:
     → Pass to Layer 4 (Judge) for validation
   Else:
     → Human review queue
   ```

**Configuration:**
- Threshold: `config.LAYER3_CONFIDENCE_THRESHOLD = 0.70`
- Prompt: `config/prompts.ACTIVE_LLM_EVALUATOR_PROMPT`
  - Variations available: `LLM_EVALUATOR_PROMPT_CONCISE`, `LLM_EVALUATOR_PROMPT_COT`
- Provider: `config.LLM_PROVIDER = "openai"` (or "gemini", "local")
- Model: `config.OPENAI_MODEL = "gpt-4o"`
- Temperature: `config.LLM_TEMPERATURE = 0.1`

**Performance:**
- Coverage: 10-15% of remaining SKUs (after Layer 2)
- Speed: ~500-2000ms per SKU (API latency)
- Cost: 
  - GPT-4: ~$0.01-0.015 per SKU
  - Gemini Pro: ~$0.002 per SKU
- Accuracy: ~95-98% for well-prompted cases

---

### Layer 4: LLM Judge (Quality Validation) ⭐ NEW

**Purpose:** Validate Layer 3 classifications before accepting, ensuring high quality and rule compliance

**Algorithm:**

1. **Input Preparation**:
   ```python
   input = {
     "original_sku": {
       "product_name": "...",
       "description": "...",
       "brand": "..."
     },
     "layer3_classification": {
       "L1": "...",
       "L2": "...",
       "L3": "...",
       "confidence": 0.85,
       "reasoning": "...",
       "matched_keywords": [...]
     },
     "validation_rules": bb_rules.JUDGE_VALIDATION_RULES
   }
   ```

2. **Prompt Construction**:
   ```
   Use template from: config/prompts.ACTIVE_LLM_JUDGE_PROMPT
   
   Inject:
   - Original SKU metadata
   - Layer 3 classification (L1/L2/L3 + reasoning)
   - BB validation rules to check
   - Evaluation criteria with weights
   ```

3. **LLM Evaluation**:
   ```
   response = llm.generate(judge_prompt, temperature=0.1)
   
   Expected output:
   {
     "decision": "APPROVE",  // or "REJECT" or "UNCERTAIN"
     "judge_score": 0.87,
     "evaluation": {
       "accuracy_score": 0.9,
       "rule_compliance_score": 0.85,
       "reasoning_quality_score": 0.88,
       "confidence_alignment_score": 0.85
     },
     "feedback": "Classification is accurate and follows all BB rules...",
     "violated_rules": [],
     "suggested_improvements": ""
   }
   ```

4. **Decision Tree**:
   ```
   If decision == "APPROVE" AND judge_score >= 0.80:
     → Accept classification ✅
     → Save to database
   
   Elif decision == "REJECT":
     → Send to Rework Loop 🔄
     → Include judge feedback for Layer 3 retry
   
   Elif decision == "UNCERTAIN":
     → Send to Human Review Queue 👤
   ```

**Evaluation Criteria (Weighted)**:

| Criterion | Weight | Description |
|-----------|--------|-------------|
| **Accuracy** | 40% | Does the L1/L2/L3 classification logically fit the product? |
| **Rule Compliance** | 30% | Are all BB custom rules followed (brand, exclusions, hierarchies)? |
| **Reasoning Quality** | 20% | Is the evaluator's reasoning sound, complete, and well-explained? |
| **Confidence Alignment** | 10% | Does the confidence score match the strength of reasoning? |

**Validation Rules Checked**:
- ✅ Brand consistency (from `bb_rules.BRAND_CATEGORY_RULES`)
- ✅ Keyword presence (L3 keywords in product description)
- ✅ Exclusion compliance (no violated `EXCLUSION_RULES`)
- ✅ Hierarchical validity (L1→L2→L3 path exists in taxonomy)

**Configuration:**
- Threshold: `config.JUDGE_APPROVAL_THRESHOLD = 0.80`
- Prompt: `config/prompts.ACTIVE_LLM_JUDGE_PROMPT`
  - Variations: `LLM_JUDGE_PROMPT_CONCISE`, `LLM_JUDGE_PROMPT_STRICT`
- Validation rules: `config/bb_rules.JUDGE_VALIDATION_RULES`

**Performance:**
- Coverage: Validates 100% of Layer 3 results
- Speed: ~500-2000ms per SKU (API latency)
- Cost: Same as Layer 3 (~$0.01-0.015 per SKU for GPT-4)
- Expected rejection rate: 10-20% (sent to rework or human review)

---

### Rework Loop ⭐ NEW

**Purpose:** Give Layer 3 a chance to correct rejected classifications based on judge feedback

**Algorithm:**

1. **Trigger**: Judge returns `decision = "REJECT"`

2. **Rework Process**:
   ```python
   rework_attempt = 0
   
   while rework_attempt < config.MAX_REWORK_ATTEMPTS:
     1. Construct rework prompt:
        - Include original SKU metadata
        - Show previous classification (rejected)
        - Include judge's feedback
        - Include suggested improvements
        - Include violated rules
     
     2. Send to Layer 3 with modified prompt:
        template = config/prompts.ACTIVE_LLM_REWORK_PROMPT
     
     3. Layer 3 generates new classification
     
     4. Send to Layer 4 for re-evaluation
     
     5. If judge APPROVES:
        → Accept classification ✅
        → Break loop
     
     6. If judge REJECTS again:
        → rework_attempt += 1
        → Continue loop (if under max attempts)
   
   If rework_attempt >= MAX_REWORK_ATTEMPTS:
     → Send to Human Review Queue 👤
   ```

3. **Rework Prompt Enhancement**:
   ```
   Your previous classification was REJECTED by the quality judge.
   
   Original classification:
   - L1: {previous_L1}
   - L2: {previous_L2}
   - L3: {previous_L3}
   - Your reasoning: {previous_reasoning}
   
   Judge's feedback: {judge_feedback}
   
   Suggested improvements: {suggested_improvements}
   
   Violated rules: {violated_rules}
   
   Please reconsider and provide an improved classification addressing the judge's concerns.
   ```

4. **Example Flow**:
   ```
   Attempt 1: Layer 3 classifies as "Bakery > Snacks > Cookies"
   Judge: REJECT (score 0.55) - "Product is atta, not bakery item. Violated hierarchy rule."
   
   Attempt 2 (Rework): Layer 3 reclassifies as "Foodgrains > Atta & Flours > Multigrain Atta"
   Judge: APPROVE (score 0.88) - "Correct classification, all rules followed."
   
   Result: Accept classification ✅
   ```

**Configuration:**
- Max attempts: `config.MAX_REWORK_ATTEMPTS = 2`
- Enable/disable: `config.ENABLE_REWORK_LOOP = True`
- Rework prompt: `config/prompts.ACTIVE_LLM_REWORK_PROMPT`

**Performance:**
- Success rate: ~60-70% of rejected classifications approved on retry
- Average attempts: ~1.3 per reworked SKU
- Cost: 1-2x Layer 3 cost for reworked SKUs

---

### Layer 5: Human Review Queue

**Purpose:** Handle truly ambiguous cases and continuously improve the system through active learning

**Sources of Human Review Cases**:
1. Layer 3 confidence < 0.70 (low LLM confidence)
2. Layer 4 "UNCERTAIN" decisions (borderline quality)
3. Rework loop max attempts exceeded (persistent rejections)

**Review Interface** (future implementation):
```
┌──────────────────────────────────────────────────────────────┐
│ SKU Review Interface                                         │
├──────────────────────────────────────────────────────────────┤
│ SKU ID: 123456                                               │
│ Product Name: Aashirvaad Multigrain Atta 5kg                │
│ Description: Premium multigrain flour with 6 grains...       │
│ Brand: Aashirvaad                                            │
│                                                              │
│ AI Suggestions:                                              │
│ 1. ⭐ Foodgrains > Atta & Flours > Multigrain (conf: 0.82)   │
│ 2.    Foodgrains > Atta & Flours > Whole Wheat (conf: 0.65) │
│ 3.    Gourmet > Cereals > Breakfast (conf: 0.45)            │
│                                                              │
│ Reason for Review: Judge marked UNCERTAIN (score: 0.72)     │
│ Judge Feedback: "Borderline between Multigrain and Whole... │
│                                                              │
│ [Select Category ▼] [Create New Category] [Flag as Error]   │
│                                                              │
│ Reviewer Notes: _________________________________            │
│                                                              │
│ [Submit] [Skip] [Request Expert Review]                     │
└──────────────────────────────────────────────────────────────┘
```

**Active Learning Loop**:
1. Collect human-reviewed classifications
2. Analyze patterns in corrections:
   - Common rule violations → Update `bb_rules.py`
   - Repeated keyword misses → Enhance Layer 1 index
   - Brand misclassifications → Add to brand rules
3. Periodically retrain/update:
   - Layer 2 embeddings (if using fine-tuned models)
   - Layer 1 confidence adjustments
4. Track metrics:
   - Human review accuracy vs AI layers
   - Time to review per SKU
   - Reviewer agreement rates

**Expected Volume**: 5-10% of total SKUs (~50K-100K out of 1M)

---

## Configuration System

### File Structure

```
config/
├── __init__.py
├── settings.py         # Main configuration (thresholds, batch size, API keys)
├── bb_rules.py         # BigBasket custom rules (brand, product group, exclusions)
├── prompts.py          # LLM prompts (evaluator, judge, rework)
└── taxonomy_loader.py  # Taxonomy loading utilities
```

### 1. `settings.py` - Main Configuration

**Key Parameters**:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `NUM_SKUS_TO_PROCESS` | `100` | Number of SKUs to process (None = all) |
| `START_ROW_OFFSET` | `0` | Resume from specific row |
| `BATCH_SIZE` | `50` | Internal batch size for processing |
| `LAYER1_CONFIDENCE_THRESHOLD` | `0.85` | Rule-based acceptance threshold |
| `LAYER2_CONFIDENCE_THRESHOLD` | `0.75` | Embedding similarity threshold |
| `LAYER3_CONFIDENCE_THRESHOLD` | `0.70` | LLM evaluator threshold |
| `JUDGE_APPROVAL_THRESHOLD` | `0.80` | LLM judge approval threshold |
| `MAX_REWORK_ATTEMPTS` | `2` | Max rework loop iterations |
| `ENABLE_REWORK_LOOP` | `True` | Enable/disable rework feature |
| `LLM_PROVIDER` | `"openai"` | LLM provider (openai/gemini/local) |
| `OPENAI_MODEL` | `"gpt-4o"` | OpenAI model name |
| `GEMINI_MODEL` | `"gemini-1.5-pro"` | Gemini model name |
| `LLM_TEMPERATURE` | `0.1` | LLM temperature (0=deterministic) |
| `EMBEDDING_MODEL` | `"all-MiniLM-L6-v2"` | Sentence transformer model |
| `CACHE_TAXONOMY_EMBEDDINGS` | `True` | Cache embeddings to disk |

**Usage Example**:
```python
# Test run on 100 SKUs
NUM_SKUS_TO_PROCESS = 100

# Production run on all SKUs
NUM_SKUS_TO_PROCESS = None

# Resume from row 5000
START_ROW_OFFSET = 5000
NUM_SKUS_TO_PROCESS = 1000  # Process rows 5000-6000
```

---

### 2. `bb_rules.py` - BigBasket Custom Rules

**A. Brand → Category Mappings**:
```python
BRAND_CATEGORY_RULES = {
    "Colgate": {
        "L1": "Beauty & Hygiene",
        "L2": "Oral Care",
        "likely_L3": ["Toothpaste", "Toothbrush"],
        "confidence_boost": 0.3
    },
    "Ariel": {
        "L1": "Cleaning & Household",
        "L2": "Detergents & Dishwash",
        "likely_L3": ["Detergent Powder, Liquid"],
        "confidence_boost": 0.4
    }
    # ... more brands
}
```

**B. Product Group → Category Mappings**:
```python
PRODUCT_GROUP_RULES = {
    "gel_based_toothpaste": {
        "L1": "Beauty & Hygiene",
        "L2": "Oral Care",
        "L3": "Toothpaste",
        "confidence_boost": 0.4
    }
    # ... more product groups
}
```

**C. Exclusion Rules**:
```python
EXCLUSION_RULES = {
    "toothbrush": {
        "exclude_L3": ["Toothpaste", "Mouthwash"]
    },
    "liquid": {
        "exclude_L3": ["Detergent Powder"]
    }
}
```

**D. Judge Validation Rules**:
```python
JUDGE_VALIDATION_RULES = [
    {
        "rule_id": "brand_consistency",
        "description": "Check if category aligns with brand",
        "severity": "medium"
    },
    {
        "rule_id": "hierarchical_validity",
        "description": "Confirm L1→L2→L3 path exists",
        "severity": "critical"
    }
]
```

---

### 3. `prompts.py` - LLM Prompts

**A. Layer 3 Evaluator Prompt**:
```python
ACTIVE_LLM_EVALUATOR_PROMPT = """
You are a product categorization expert for BigBasket...

TASK: Classify this product into the best taxonomy category.

PRODUCT: {product_name}
DESCRIPTION: {description}
BRAND: {brand}

TOP 5 CANDIDATES:
{candidate_categories}

BB RULES:
{bb_rules}

OUTPUT JSON:
{{"L1": "...", "L2": "...", "L3": "...", "confidence": 0.0-1.0, "reasoning": "..."}}
"""

# Alternative prompts available:
# - LLM_EVALUATOR_PROMPT_CONCISE (faster, cheaper)
# - LLM_EVALUATOR_PROMPT_COT (chain-of-thought, more detailed)
```

**B. Layer 4 Judge Prompt**:
```python
ACTIVE_LLM_JUDGE_PROMPT = """
You are a quality judge for BigBasket's taxonomy system...

EVALUATE THIS CLASSIFICATION:
Product: {product_name}
Classification: L1={assigned_L1}, L2={assigned_L2}, L3={assigned_L3}
Reasoning: {evaluator_reasoning}

EVALUATION CRITERIA:
- Accuracy (40%): Logical fit?
- Rule compliance (30%): BB rules followed?
- Reasoning quality (20%): Sound logic?
- Confidence alignment (10%): Scores match?

OUTPUT JSON:
{{"decision": "APPROVE/REJECT/UNCERTAIN", "judge_score": 0.0-1.0, "feedback": "..."}}
"""

# Alternative prompts:
# - LLM_JUDGE_PROMPT_CONCISE (faster)
# - LLM_JUDGE_PROMPT_STRICT (stricter validation)
```

**C. Rework Prompt**:
```python
ACTIVE_LLM_REWORK_PROMPT = """
Your previous classification was REJECTED.

PREVIOUS: L1={previous_L1}, L2={previous_L2}, L3={previous_L3}
JUDGE FEEDBACK: {judge_feedback}
VIOLATED RULES: {violated_rules}

Please reconsider and provide improved classification.

OUTPUT JSON:
{{"L1": "...", "L2": "...", "L3": "...", "reasoning": "...", "changes_made": "..."}}
"""
```

**Experimenting with Prompts**:
```python
# To test different prompt strategies, simply change:
ACTIVE_LLM_EVALUATOR_PROMPT = LLM_EVALUATOR_PROMPT_CONCISE  # Use concise version
ACTIVE_LLM_JUDGE_PROMPT = LLM_JUDGE_PROMPT_STRICT  # Use strict judge
```

---

## Data Flow

### Input Files

1. **Taxonomy Master** (`Input files/Taxonomy_master_Yakshit.csv`):
   ```
   L1, L2, L3, L1_slug, L2_slug, L3_slug, num_skus
   Beauty & Hygiene, Oral Care, Toothpaste, beauty-hygiene, oral-care, toothpaste, 1234
   ...
   Total: 706 taxonomy paths
   ```

2. **SKU Metadata Rubric** (`Input files/SKU_metadata.csv`):
   ```
   Field definitions:
   - source_sku_id (Always present)
   - product_name (Always present)
   - product_group (Maybe present)
   - brand (Maybe present)
   - description (Always present)
   - features (Maybe present)
   - ingredients (Maybe present)
   - pack_size (Maybe present)
   ... 27 total fields
   ```

3. **Incoming SKUs** (`Input files/Top_1000_sales_SKU_cleaned.csv`):
   ```
   Actual SKU data with metadata fields populated
   ~23,250 rows (sample dataset)
   Use for testing; replace with production SKU feed
   ```

### Output Files

1. **Classifications** (`output/classifications.csv`):
   ```csv
   sku_id,path_id,L1,L2,L3,confidence,classified_by,judge_score,rework_attempts,timestamp,reasoning,matched_keywords
   40177925,142,Cleaning & Household,Detergents & Dishwash,Detergent Powder,0.94,rule_engine,NULL,0,2026-03-17,...
   263936,87,Beauty & Hygiene,Oral Care,Toothpaste,1.00,rule_engine,NULL,0,2026-03-17,...
   123456,45,Foodgrains,Atta & Flours,Multigrain Atta,0.85,llm_evaluator,0.88,1,2026-03-17,...
   ```

2. **Human Review Queue** (`output/human_review_queue.csv`):
   ```csv
   sku_id,product_name,description,brand,review_reason,ai_suggestion_L1,ai_suggestion_L2,ai_suggestion_L3,ai_confidence,judge_feedback
   789012,Product X,Description...,Brand Y,judge_uncertain,L1,L2,L3,0.72,"Borderline case..."
   ```

3. **Metrics Report** (`output/metrics_report.json`):
   ```json
   {
     "total_skus_processed": 100,
     "layer1_classified": 45,
     "layer2_classified": 32,
     "layer3_classified": 15,
     "judge_approved": 12,
     "judge_rejected": 3,
     "rework_successful": 2,
     "human_review": 8,
     "avg_confidence": 0.87,
     "processing_time_seconds": 125.3,
     "cost_usd": 0.35
   }
   ```

### Database Schema

**1. Taxonomy Table**:
```sql
CREATE TABLE taxonomy_master (
    path_id INT PRIMARY KEY,
    L1 VARCHAR(100),
    L2 VARCHAR(100),
    L3 VARCHAR(100),
    L1_slug VARCHAR(100),
    L2_slug VARCHAR(100),
    L3_slug VARCHAR(100),
    num_skus INT
);
```

**2. SKU Classifications Table**:
```sql
CREATE TABLE sku_classifications (
    sku_id VARCHAR(50) PRIMARY KEY,
    path_id INT,
    L1 VARCHAR(100),
    L2 VARCHAR(100),
    L3 VARCHAR(100),
    confidence DECIMAL(4,3),
    classified_by VARCHAR(20),  -- 'rule_engine', 'embedding', 'llm_evaluator', 'human'
    judge_score DECIMAL(4,3),
    rework_attempts INT DEFAULT 0,
    timestamp TIMESTAMP,
    reviewer VARCHAR(50),
    reasoning TEXT,
    matched_keywords JSON,
    FOREIGN KEY (path_id) REFERENCES taxonomy_master(path_id)
);
```

**3. Audit Trail Table**:
```sql
CREATE TABLE classification_history (
    id INT PRIMARY KEY AUTO_INCREMENT,
    sku_id VARCHAR(50),
    layer VARCHAR(20),  -- 'layer1', 'layer2', 'layer3', 'judge'
    action VARCHAR(20),  -- 'classified', 'rejected', 'approved', 'reworked'
    old_path_id INT,
    new_path_id INT,
    confidence DECIMAL(4,3),
    decision_reason TEXT,
    timestamp TIMESTAMP,
    FOREIGN KEY (sku_id) REFERENCES sku_classifications(sku_id)
);
```

---

## Module Structure

```
taxonomy_classification/
│
├── config/                          # Configuration files
│   ├── __init__.py
│   ├── settings.py                  # Main config (thresholds, batch size, API keys)
│   ├── bb_rules.py                  # BigBasket custom rules
│   ├── prompts.py                   # LLM prompts (evaluator, judge, rework)
│   └── taxonomy_loader.py           # Taxonomy loading utilities
│
├── data/                            # Data loading and preprocessing
│   ├── __init__.py
│   ├── sku_loader.py                # Load and validate SKU metadata
│   └── preprocessor.py              # Text cleaning, tokenization
│
├── classifiers/                     # Classification layers (LangGraph nodes)
│   ├── __init__.py
│   ├── layer1_rules.py              # Rule-based classifier
│   ├── layer2_embeddings.py         # Embedding similarity search
│   ├── layer3_llm_evaluator.py      # LLM classifier
│   └── layer4_llm_judge.py          # LLM quality judge
│
├── workflows/                       # LangGraph workflow definitions ⭐ NEW
│   ├── __init__.py
│   ├── classification_graph.py      # Main LangGraph workflow
│   ├── state.py                     # State schema definition
│   └── routing.py                   # Conditional routing functions
│
├── utils/                           # Utilities
│   ├── __init__.py
│   ├── metrics.py                   # Accuracy, coverage tracking
│   ├── logger.py                    # Logging and monitoring
│   └── checkpoints.py               # Checkpoint management ⭐ NEW
│
├── cache/                           # Cached embeddings (if enabled)
│   └── taxonomy_embeddings.pkl
│
├── checkpoints/                     # LangGraph checkpoints ⭐ NEW
│   └── checkpoints.db               # SQLite checkpoint storage
│
├── output/                          # Output files
│   ├── classifications.csv
│   ├── human_review_queue.csv
│   ├── metrics_report.json
│   └── logs/
│
├── main.py                          # Main LangGraph orchestration ⭐ UPDATED
├── requirements.txt                 # Python dependencies (includes LangGraph)
├── .env                             # Environment variables (API keys)
├── README.md                        # Project documentation
├── SYSTEM_ARCHITECTURE.md           # This file
└── LANGGRAPH_ANALYSIS.md            # LangGraph pros/cons analysis
```

---

## Technology Stack

### Core Technologies

| Component | Technology | Version | Purpose |
|-----------|-----------|---------|---------|
| **Language** | Python | 3.9+ | Main programming language |
| **Orchestration** | LangGraph | 0.2+ | Graph-based workflow engine ⭐ |
| **LLM Framework** | LangChain | 0.2+ | LLM integration utilities ⭐ |
| **Data Processing** | pandas | 2.0+ | CSV/DataFrame operations |
| **Numerical** | numpy | 1.24+ | Array operations, cosine similarity |
| **Embeddings** | sentence-transformers | 2.2+ | Generate semantic embeddings |
| **LLM (OpenAI)** | openai | 1.0+ | GPT-4 API for classification |
| **LLM (Google)** | google-generativeai | 0.3+ | Gemini API (alternative) |
| **ML Utils** | scikit-learn | 1.3+ | Cosine similarity, metrics |
| **Vector Search** | faiss-cpu | 1.7+ | Optional: faster similarity search |
| **Environment** | python-dotenv | 1.0+ | Environment variable management |

### Optional Technologies

| Component | Technology | Use Case |
|-----------|-----------|----------|
| **Database** | PostgreSQL / MySQL | Production SKU storage |
| **Caching** | Redis | Cache embeddings, API responses |
| **Queue** | Celery + RabbitMQ | Async batch processing |
| **API** | FastAPI | REST API for real-time classification |
| **UI** | Streamlit | Human review interface |
| **Monitoring** | Prometheus + Grafana | System metrics, dashboards |

### Dependencies (`requirements.txt`)

```txt
# Core
pandas==2.0.3
numpy==1.24.4
python-dotenv==1.0.0

# LangGraph & LangChain (Orchestration) ⭐ NEW
langgraph==0.2.28
langchain-core==0.2.38
langchain-openai==0.1.23  # For OpenAI integration
langchain-google-genai==1.0.10  # For Gemini integration

# Embeddings
sentence-transformers==2.2.2
torch==2.0.1  # Required by sentence-transformers

# LLM Providers (Direct APIs)
openai==1.35.0
google-generativeai==0.7.2

# ML & Similarity
scikit-learn==1.3.2
faiss-cpu==1.7.4  # Optional: for faster vector search

# Logging & Monitoring
loguru==0.7.2

# Optional: API & UI
# fastapi==0.109.0
# uvicorn==0.27.0
# streamlit==1.31.0
```

---

## Performance Metrics

### Expected Coverage by Layer

| Layer | Coverage | Speed | Cost per SKU | Accuracy |
|-------|----------|-------|--------------|----------|
| **Layer 1: Rules** | 40-50% | ~0ms | $0 | 90-95% |
| **Layer 2: Embeddings** | 35-40% | ~10-20ms | $0 | 85-90% |
| **Layer 3: LLM Evaluator** | 10-15% | ~500-2000ms | $0.01-0.015 (GPT-4) | 95-98% |
| **Layer 4: LLM Judge** | 100% of L3 | ~500-2000ms | $0.01-0.015 (GPT-4) | 98-99% |
| **Human Review** | 5-10% | ~2-5 min/SKU | Manual effort | 99-100% |

### Cost Estimates (1 Million SKUs)

**Scenario: OpenAI GPT-4**

| Layer | SKUs Processed | Cost per SKU | Total Cost |
|-------|----------------|--------------|------------|
| Layer 1 | 1,000,000 | $0 | $0 |
| Layer 2 | 500,000 | $0 | $0 |
| Layer 3 | 100,000 | $0.0125 | $1,250 |
| Layer 4 (Judge) | 100,000 | $0.0125 | $1,250 |
| Rework (20% of L3) | 20,000 | $0.025 (2x LLM calls) | $500 |
| **Total** | | | **~$3,000** |

**Scenario: Google Gemini Pro** (cheaper alternative)

| Layer | SKUs Processed | Cost per SKU | Total Cost |
|-------|----------------|--------------|------------|
| Layer 3 | 100,000 | $0.002 | $200 |
| Layer 4 (Judge) | 100,000 | $0.002 | $200 |
| Rework (20% of L3) | 20,000 | $0.004 | $80 |
| **Total** | | | **~$480** |

### Processing Time (1 Million SKUs)

| Scenario | Configuration | Total Time |
|----------|---------------|------------|
| **Single-threaded** | CPU, sequential processing | ~40-50 hours |
| **Multi-threaded** | 4 workers, parallel embeddings | ~15-20 hours |
| **GPU-accelerated** | GPU for embeddings, parallel LLM calls | ~8-12 hours |
| **LangGraph Parallel** | Batch processing with LangGraph | ~10-15 hours |
| **Distributed** | Multiple machines, queue-based | ~4-6 hours |

**Note:** LangGraph adds ~1-2ms overhead per SKU (negligible in total runtime)

### Quality Metrics (Expected)

| Metric | Target |
|--------|--------|
| **Overall Accuracy** | ≥95% |
| **Layer 1 Precision** | ≥90% |
| **Layer 2 Precision** | ≥85% |
| **Layer 3 Precision** | ≥95% |
| **Judge Approval Rate** | 80-85% (15-20% sent to rework/review) |
| **Rework Success Rate** | 60-70% (approved on 2nd attempt) |
| **Human Review Rate** | 5-10% |
| **Human-AI Agreement** | ≥98% |

---

## Implementation Roadmap

### Phase 0: LangGraph Setup (Week 1)

**Deliverables**:
- ✅ Install LangGraph and dependencies
- ✅ Create basic LangGraph prototype (2-node graph)
- ✅ Learn LangGraph concepts (state, nodes, edges, checkpointing)
- ✅ Setup state schema (`workflows/state.py`)
- ✅ Basic graph visualization

**Testing**:
- Run simple 2-layer graph on 10 SKUs
- Validate state transitions work correctly
- Test checkpoint save/resume

---

### Phase 1: Foundation (Week 1-2)

**Deliverables**:
- ✅ Config files (`settings.py`, `bb_rules.py`, `prompts.py`)
- ✅ Data loaders (`taxonomy_loader.py`, `sku_loader.py`)
- ✅ Layer 1: Rule-based classifier (as LangGraph node)
- ✅ Basic logging and metrics
- ✅ LangGraph workflow definition (`workflows/classification_graph.py`)

**Testing**:
- Test on `NUM_SKUS_TO_PROCESS = 100` sample
- Validate Layer 1 accuracy on known categories
- Test LangGraph routing logic

---

### Phase 2: Embedding Layer (Week 2-3)

**Deliverables**:
- ✅ Layer 2: Embedding-based similarity search (as LangGraph node)
- ✅ Taxonomy embedding pre-computation
- ✅ Caching mechanism for embeddings
- ✅ Layer 1 + Layer 2 LangGraph integration
- ✅ Conditional routing between layers

**Testing**:
- Test on `NUM_SKUS_TO_PROCESS = 1000` sample
- Measure Layer 1 + Layer 2 combined coverage
- Validate LangGraph conditional edges work correctly

---

### Phase 3: LLM Evaluator (Week 3-4)

**Deliverables**:
- ✅ Layer 3: LLM Evaluator classifier (as LangGraph node)
- ✅ Prompt engineering and testing
- ✅ OpenAI/Gemini API integration via LangChain
- ✅ Layer 1 + Layer 2 + Layer 3 pipeline in LangGraph

**Testing**:
- Test on `NUM_SKUS_TO_PROCESS = 500` sample
- A/B test different prompts (`CONCISE` vs `COT`)
- Measure cost and latency
- Test LangGraph streaming for progress tracking

---

### Phase 4: LLM Judge & Rework Loop (Week 4-5)

**Deliverables**:
- ✅ Layer 4: LLM Judge validator (as LangGraph node)
- ✅ Rework loop using LangGraph cycles
- ✅ Judge validation rules enforcement
- ✅ Full 4-layer pipeline with automatic rework
- ✅ Checkpoint system for fault tolerance

**Testing**:
- Test on `NUM_SKUS_TO_PROCESS = 1000` sample
- Measure judge approval/rejection rates
- Validate rework success rates
- Test checkpoint resume after simulated crash

---

### Phase 5: Production Run with Checkpointing (Week 5-6)

**Deliverables**:
- ✅ Run on full dataset (`NUM_SKUS_TO_PROCESS = None`)
- ✅ SQLite checkpoint storage for reliability
- ✅ Human review queue generation
- ✅ Comprehensive metrics report
- ✅ Database export and storage

**Testing**:
- Process all 1M SKUs with checkpointing enabled
- Validate fault tolerance (resume from checkpoint)
- Generate human review queue
- Calculate overall accuracy and coverage

---

### Phase 6: Human Review & Active Learning (Week 6-8)

**Deliverables**:
- ✅ Human review interface (CSV-based or web UI)
- ✅ LangGraph interrupt for human-in-the-loop
- ✅ Active learning feedback loop
- ✅ Rule updates based on human corrections
- ✅ Re-run on improved system

**Testing**:
- Human review of 5-10% low-confidence cases
- Test LangGraph interrupt/resume with human input
- Measure human-AI agreement
- Update BB rules based on patterns

---

### Phase 7: Optimization & Monitoring (Week 8+)

**Deliverables**:
- ✅ Performance optimization (GPU, parallel processing)
- ✅ LangGraph batch processing for parallelization
- ✅ Cost optimization (prompt tuning, model selection)
- ✅ Monitoring dashboards (LangSmith integration)
- ✅ API for real-time classification (optional)

**Testing**:
- Benchmark processing time improvements
- Test LangGraph batch API for parallel execution
- Validate cost reductions
- Production deployment

---

## Appendix

### A. Example SKU Classification Flow (LangGraph Execution)

**SKU**: Aashirvaad Multigrain Atta 5kg

```
LangGraph Execution Trace:

Initial State:
{
  "sku_id": "123456",
  "product_name": "Aashirvaad Multigrain Atta",
  "description": "5kg premium multigrain flour...",
  "brand": "Aashirvaad",
  "rework_attempts": 0
}

Node 1: layer1_rules
  - Matched keywords: ["atta"]
  - Product group: "multigrain_atta"
  - Confidence: 0.68 (< 0.85 threshold)
  - Route decision: → layer2_embeddings
  
State after Layer 1:
{
  ...previous state...,
  "confidence": 0.68,
  "current_layer": "layer1"
}

Node 2: layer2_embeddings
  - SKU embedding: [0.23, -0.45, 0.78, ...]
  - Top 5 similar categories:
    1. Foodgrains > Atta & Flours > Multigrain Atta (0.82) ✅
    2. Foodgrains > Atta & Flours > Whole Wheat (0.75)
    3. Gourmet > Cereals > Breakfast (0.62)
    4. Foodgrains > Rice > Basmati (0.58)
    5. Bakery > Flour > All Purpose (0.55)
  - Top similarity: 0.82 (>= 0.75 threshold)
  - Route decision: → save_classification
  
State after Layer 2:
{
  ...previous state...,
  "L1": "Foodgrains, Oil & Masala",
  "L2": "Atta, Flours & Sooji",
  "L3": "Multigrain Atta",
  "confidence": 0.82,
  "classified_by": "embedding",
  "current_layer": "layer2",
  "candidate_categories": [...]
}

Node 3: save_classification
  - Save to database
  - Create audit trail
  - Update metrics

Final Output:
{
  "sku_id": "123456",
  "L1": "Foodgrains, Oil & Masala",
  "L2": "Atta, Flours & Sooji",
  "L3": "Multigrain Atta",
  "confidence": 0.82,
  "classified_by": "embedding",
  "judge_score": null,
  "rework_attempts": 0
}

LangGraph automatically handled:
✅ State transitions between nodes
✅ Conditional routing based on confidence
✅ State persistence for checkpointing
```

---

### B. Configuration Quick Reference

**Test Run (100 SKUs)**:
```python
# config/settings.py
NUM_SKUS_TO_PROCESS = 100
LAYER1_CONFIDENCE_THRESHOLD = 0.85
LAYER2_CONFIDENCE_THRESHOLD = 0.75
LAYER3_CONFIDENCE_THRESHOLD = 0.70
JUDGE_APPROVAL_THRESHOLD = 0.80
LLM_PROVIDER = "openai"
OPENAI_MODEL = "gpt-4o"
```

**Production Run (All SKUs)**:
```python
NUM_SKUS_TO_PROCESS = None  # Process all
CACHE_TAXONOMY_EMBEDDINGS = True  # Speed up
USE_PARALLEL_EMBEDDINGS = True
NUM_WORKERS = 4
```

**Cost-Optimized Run**:
```python
LLM_PROVIDER = "gemini"  # Cheaper than OpenAI
GEMINI_MODEL = "gemini-1.5-flash"  # Faster, cheaper than Pro
LAYER3_CONFIDENCE_THRESHOLD = 0.75  # Reduce LLM usage
```

---

### C. Troubleshooting Guide

| Issue | Possible Cause | Solution |
|-------|---------------|----------|
| **Low Layer 1 coverage** | Insufficient rules | Add more brand/product group rules in `bb_rules.py` |
| **High Layer 3 cost** | Too many SKUs reaching LLM | Lower Layer 2 threshold to 0.70 |
| **Low judge approval** | Strict thresholds | Lower `JUDGE_APPROVAL_THRESHOLD` to 0.75 |
| **Many rework loops** | Weak Layer 3 prompt | Switch to `LLM_EVALUATOR_PROMPT_COT` (chain-of-thought) |
| **Slow processing** | Sequential processing | Enable `USE_PARALLEL_EMBEDDINGS = True` or use LangGraph batch API |
| **High API costs** | Using GPT-4 for all | Switch to Gemini Pro: `LLM_PROVIDER = "gemini"` |
| **LangGraph state errors** | State schema mismatch | Validate TypedDict matches node return values |
| **Checkpoint corruption** | Disk full or interrupted write | Use `SqliteSaver` with WAL mode, check disk space |
| **Graph routing errors** | Wrong conditional logic | Use `app.get_graph().draw_mermaid_png()` to visualize |
| **Infinite rework loop** | Missing max attempts check | Ensure `route_after_judge` checks `rework_attempts < MAX` |

---

### D. LangGraph-Specific Resources

**Documentation:**
- LangGraph Docs: https://langchain-ai.github.io/langgraph/
- LangGraph Examples: https://github.com/langchain-ai/langgraph/tree/main/examples
- LangGraph Tutorials: https://langchain-ai.github.io/langgraph/tutorials/

**Key Concepts for Our System:**
1. **StateGraph**: Main graph class we use
2. **Conditional Edges**: For layer routing based on confidence
3. **Checkpointing**: For fault tolerance
4. **Human-in-the-Loop**: For review queue
5. **Streaming**: For progress tracking

**Useful Examples:**
- Multi-agent supervisor pattern (similar to our rework loop)
- Human-in-the-loop approval
- Checkpointing with SQLite

---

### E. Future Enhancements

1. **Fine-tuned Embeddings**: Train custom embedding model on historical SKU data
2. **Multi-modal Classification**: Include product images in classification
3. **Real-time API**: FastAPI endpoint for live SKU classification (with LangGraph streaming)
4. **Auto-retraining**: Periodic model updates based on human feedback
5. **Explainability**: SHAP values for rule-based decisions
6. **Multi-language Support**: Handle Hindi, regional language SKU descriptions
7. **LangSmith Integration**: Monitor LangGraph execution in production
8. **Parallel Graph Execution**: Process multiple SKUs simultaneously with LangGraph batch API
9. **Dynamic Routing**: Adaptive thresholds based on real-time performance
10. **Graph Optimization**: A/B test different graph structures for better performance

---

**End of Architecture Document**

For implementation details and code, see:
- `main.py` - LangGraph orchestration pipeline
- `workflows/classification_graph.py` - Graph definition
- `config/` - All configuration files
- `classifiers/` - Layer implementations (LangGraph nodes)
- `README.md` - Setup and usage instructions
- `LANGGRAPH_ANALYSIS.md` - Detailed LangGraph pros/cons analysis
