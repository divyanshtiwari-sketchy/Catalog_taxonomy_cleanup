# Understanding "Rejections" and Layer 4 Rework Loop

**Date:** March 18, 2026  
**Context:** Clarifying how classification layers work

---

## 🎯 Critical Clarification: What "Rejection" Means

### **Rejection Does NOT Mean "Unable to Classify"**

When a layer "rejects" an SKU:

✅ **The layer DOES classify the SKU** (assigns L1, L2, L3)  
✅ **The layer DOES provide reasoning/candidates**  
❌ **BUT the confidence is too low to trust it**  
⏭️ **So it passes to the next layer for better classification**

**It does NOT mean:**
- ❌ "Unable to find any category"
- ❌ "Validating if original L1/L2/L3 is correct"
- ❌ "No classification made"

---

## Layer-by-Layer Explanation

### Layer 1: "Rejection" Example

**Scenario:**
```
SKU: "Baby Feeding Bottle - Blue, 250ml"

Layer 1 Process:
1. Extracts keywords: "baby", "feeding", "bottle", "blue", "250ml"
2. Matches against taxonomy index
3. Finds: Baby Care > Feeding & Nursing > Sippers & Bottles
4. Calculates confidence: 0.75 (keyword matches, but no brand boost)

Decision:
  Confidence: 0.75 < Threshold: 0.80
  Status: REJECTED
  
What this means:
  "I CLASSIFIED it as Sippers & Bottles with 75% confidence,
   but that's below my 80% threshold for acceptance.
   Passing to Layer 2 to verify with semantic matching."

What gets passed to Layer 2:
  {
    "sku_id": "...",
    "layer1_result": {
      "L1": "Baby Care",
      "L2": "Feeding & Nursing", 
      "L3": "Sippers & Bottles",  ← Layer 1's classification
      "confidence": 0.75,
      "method": "keyword_matching"
    }
  }
```

**Key Point:** Layer 1 DID classify it, just not confidently enough!

---

### Layer 2: "Rejection" Example

**Scenario:**
```
SKU: "Baby Feeding Bottle - Blue, 250ml" (from Layer 1)

Layer 2 Process:
1. Generates embedding from: name + description + features
2. Computes similarity with 748 taxonomy embeddings
3. Top 5 most similar:
   1. Sippers & Bottles (0.58)
   2. Baby Dishes & Utensils (0.52)
   3. Baby Toys (0.48)
   4. Baby Oil & Shampoo (0.45)
   5. Baby Bath (0.42)

Decision:
  Top Similarity: 0.58 < Threshold: 0.60
  Status: REJECTED
  
What this means:
  "I found the most similar category (Sippers & Bottles - same as Layer 1!),
   but similarity is only 58%, below my 60% threshold.
   Passing to Layer 3 with these 5 candidates for intelligent selection."

What gets passed to Layer 3:
  {
    "sku_id": "...",
    "layer2_result": {
      "L1": "Baby Care",
      "L2": "Feeding & Nursing",
      "L3": "Sippers & Bottles",  ← Layer 2's top pick
      "confidence": 0.58
    },
    "layer2_candidates": [
      {"L1": "Baby Care", "L2": "Feeding & Nursing", "L3": "Sippers & Bottles", "similarity": 0.58},
      {"L1": "Baby Care", "L2": "Feeding & Nursing", "L3": "Baby Dishes & Utensils", "similarity": 0.52},
      ... 3 more ...
    ]
  }
```

**Key Point:** Layer 2 DID classify and provided 5 candidates!

---

### Layer 3: "Rejection" Example

**Scenario:**
```
SKU: "Baby Feeding Bottle - Blue, 250ml"

Layer 3 (LLM) Receives:
- Full SKU information (name, description, features, benefits, etc.)
- Top 5 candidates from Layer 2
- BB custom rules

LLM Process:
  Prompt: "Classify this product. Choose from these 5 candidates..."
  
  LLM Response:
  {
    "selected_category_number": 1,
    "L1": "Baby Care",
    "L2": "Feeding & Nursing",
    "L3": "Sippers & Bottles",
    "confidence": 0.65,  ← LLM self-assessed confidence
    "reasoning": "Product mentions feeding bottle with 250ml capacity.
                  However, description is minimal and doesn't clearly
                  distinguish between bottle types. Moderately confident."
  }

Decision:
  LLM Confidence: 0.65 < Threshold: 0.70
  Status: REJECTED
  
What this means:
  "I (the LLM) classified it as Sippers & Bottles with reasoning,
   but I'm only 65% confident because the product info is ambiguous.
   This needs a human expert to verify."

Result: Goes to HUMAN REVIEW QUEUE
```

**Key Point:** Layer 3 DID classify with reasoning, but LLM itself flagged low confidence!

---

### Layer 4: "Rejection" (DIFFERENT - This is Quality Control!)

**Scenario:**
```
SKU: "Baby Diaper with Anti-Rash Protection - Large"

Layer 3 Classified As:
  L1: Baby Care
  L2: Diapers & Wipes
  L3: Nappies & Rash Cream  ← Wrong!
  Confidence: 0.85
  Reasoning: "Product contains anti-rash protection..."

Layer 4 (Judge) Evaluates:
  
  Judge Analysis:
  1. Accuracy (40% weight): 0.50
     → "Product is actually a DIAPER, not rash cream.
        Anti-rash is a FEATURE, not the category."
  
  2. Rule Compliance (30% weight): 0.60
     → "product_group says 'large_diapers', not 'nappies'"
  
  3. Reasoning Quality (20% weight): 0.65
     → "Reasoning focuses on 'anti-rash' but misses 'diaper' keywords"
  
  4. Confidence Alignment (10% weight): 0.80
     → "Confidence 0.85 is reasonable but doesn't match weak reasoning"
  
  Judge Score: (0.50×0.40) + (0.60×0.30) + (0.65×0.20) + (0.80×0.10)
             = 0.20 + 0.18 + 0.13 + 0.08 = 0.59

Decision:
  Judge Score: 0.59 < Threshold: 0.80
  Decision: REJECT
  
  Feedback: "Product is a diaper, not rash cream. Focus on keywords:
             diaper, absorb, magic gel, size 9-14kg. Anti-rash is a
             product attribute, not the category. Reconsider candidate #3."

What SHOULD happen (not implemented yet):
  Send back to Layer 3 with feedback → Rework → Judge again
  
What CURRENTLY happens:
  Goes to HUMAN REVIEW QUEUE immediately
```

**Key Point:** Layer 4 is VALIDATING Layer 3's work, not making new classifications!

---

## Original L1/L2/L3 Categories - NOT USED!

### ⚠️ **CRITICAL: We NEVER Look at Original Categories**

**Original categories (`top_category_name`, `mid_category_name`, `leaf_category_name`) are:**

✅ **Used ONLY for validation/accuracy measurement:**
```python
# After classification is complete
if final_L3 == original_L3:
    matches_original = "Yes"  # We got it right!
else:
    matches_original = "No"   # We made a mistake
```

❌ **NEVER used for classification:**
```python
# These are NEVER accessed during classification:
- top_category_name
- mid_category_name  
- leaf_category_name

# The system classifies from scratch using:
- sku_name
- description
- data sections (about, features, benefits, etc.)
- brand
- product_group (as weak hint only)
```

**Analogy:**
```
It's like a student taking an exam:

✅ Correct: Student solves problem → Teacher checks answer key → Grade assigned
❌ Wrong: Student looks at answer key while solving → Cheating!

Our system:
✅ Classifies from SKU data → Compares with original → Measures accuracy
❌ Does NOT look at original during classification
```

---

## Layer 4 Rework Loop - Your Question

### ❌ **NOT IMPLEMENTED YET!**

**Your Question:**
> "Layer 4 is supposed to create a loop with layer 3 for rejections and run for 3 times before pushing the data across for human review - rejected by layer 4: How many times did it run?"

**Answer:** Currently runs **ONLY 1 TIME** (no loop implemented)

**Your Requirement:** Should loop **UP TO 3 TIMES**

---

### Current Behavior (Without Rework Loop)

```
Layer 3 classifies → Layer 4 judges

If Judge Decision = REJECT:
  └→ Goes directly to Human Review Queue ❌
  
Result: 116/562 SKUs rejected = 20.6% to human review
```

---

### Required Behavior (With Rework Loop)

```
Layer 3 classifies → Layer 4 judges

If Judge Decision = REJECT:
  Attempt 1: ✅ Layer 3 reclassifies with judge feedback
             → Layer 4 judges again
             → If APPROVED: Done!
  
  Attempt 2: ✅ Layer 3 reclassifies with accumulated feedback
             → Layer 4 judges again
             → If APPROVED: Done!
  
  Attempt 3: ✅ Layer 3 final attempt
             → Layer 4 judges again
             → If APPROVED: Done!
  
  If still REJECTED after 3 attempts:
    └→ Human Review Queue (gave up)

Expected Result: 116 rejected → ~35-40 to human (70% fixed by rework)
```

---

### Why Rework Loop Isn't Implemented

**Reason:** To keep the test simple and get results quickly

**What needs to be added:**

```python
# In run_batch_classification.py

def rework_with_judge_feedback(sku_data, layer3_result, judge_result, attempt):
    """
    Rework Layer 3 classification based on judge feedback
    """
    # Use rework prompt with feedback
    rework_prompt = prompts.ACTIVE_LLM_REWORK_PROMPT.format(
        sku_id=sku_data['sku_id'],
        product_name=sku_data['sku_name'],
        previous_L3=layer3_result['L3'],
        previous_reasoning=layer3_result['reasoning'],
        judge_feedback=judge_result['feedback'],
        suggested_improvements=judge_result['suggested_improvements'],
        violated_rules=', '.join(judge_result['violated_rules']),
        # ... more fields
    )
    
    # Call Layer 3 again with rework prompt
    new_result = layer3.classify_with_rework_prompt(rework_prompt)
    
    return new_result


# Main loop
for result in layer3_accepted:
    judge_result = layer4.evaluate(sku_data, result)
    
    if judge_result['decision'] == 'REJECT':
        # Rework loop
        for attempt in range(1, 4):  # 3 attempts
            print(f"   🔄 Rework attempt {attempt}/3 for SKU {sku_data['sku_id']}")
            
            reworked = rework_with_judge_feedback(sku_data, result, judge_result, attempt)
            judge_result = layer4.evaluate(sku_data, reworked)
            
            if judge_result['decision'] == 'APPROVE':
                print(f"   ✅ Approved after {attempt} rework(s)")
                approved.append(reworked)
                break
        else:
            # Failed after 3 attempts
            print(f"   ❌ Failed after 3 rework attempts - Human review")
            human_review.append(result)
```

**Estimated time to implement:** 2-3 hours

---

## 1000 SKU Test Results

### ✅ **Test Completed Successfully!**

```
Total SKUs:       1000
Coverage:         843/1000 (84.3%)
Accuracy:         725/843 (86.0%)
Human Review:     157 SKUs (15.7%)

Time:             53.2 minutes
Cost:             $11.58
```

### Coverage by Layer

```
Layer 1:   399 SKUs (39.9%) - 100% accuracy
Layer 2:     5 SKUs (0.5%)  - 40% accuracy
Layer 3:   439 SKUs (43.9%) - N/A (judge approved)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total:     843 SKUs (84.3%)
Human:     157 SKUs (15.7%)
```

### Judge Results (Layer 4)

**From 562 Layer 3 classifications:**
```
✅ Approved:   439 SKUs (78.1%) ← Accepted
❌ Rejected:   116 SKUs (20.6%) ← Should be reworked (currently → human review)
⚠️  Uncertain:   7 SKUs (1.2%)  ← Need human review
```

**Without rework loop:**
- Human review: 157 SKUs (15.7%)

**With rework loop (estimated 70% rework success):**
- 116 rejected × 0.70 = ~81 fixed
- Human review would be: 157 - 81 = ~76 SKUs (7.6%)
- **Improvement: 15.7% → 7.6% human review**

---

## Improvements Implemented

### ✅ 1. Full Reasoning Columns (No Truncation)

**Problem:** Reasoning was truncated to 200-300 chars

**Solution:** New columns with FULL text:
```
Old columns (truncated):
  - layer3_reasoning: "The product is a diaper with..." (300 char max)
  - layer4_feedback: "Classification is correct but..." (200 char max)

New columns (full text):
  - layer3_reasoning_full: "The product is explicitly described as disposable diapers with features like 'extra-dry core' and size specifications (3-7 kg, Small). These align strongly with the 'Diapers' category. The brand context and product group further support this classification. High confidence due to clear product type indicators."
  - layer4_feedback_full: "Classification is accurate. The evaluator correctly identified the product type (diaper) and distinguished it from similar categories (wipes, nappies). Reasoning quality is excellent with specific feature mentions. All BigBasket rules followed. Confidence score of 0.85 is well-justified by the strong keyword matches and specification details."
```

**Benefit:** See complete LLM reasoning without truncation

---

### ✅ 2. source_sku_id Column Added

**Added column:**
```
source_sku_id: Original SKU ID from source system

Example:
  sku_id: 290548
  source_sku_id: 62155  ← Original ID
```

**Purpose:** Link back to source system for verification

---

### ✅ 3. BigBasket URL Column Added

**Added column:**
```
bigbasket_url: Direct link to product page

Format: https://www.bigbasket.com/pd/{source_sku_id}

Example:
  source_sku_id: 62155
  bigbasket_url: https://www.bigbasket.com/pd/62155
```

**Benefit:** Click to view product on BigBasket website for verification

---

### ✅ 4. Batch Processing (50 items) with Internet Resilience

**Implementation:**
```python
BATCH_SIZE = 50

# Process in batches
for batch_num in range(num_batches):
    batch_skus = skus[batch_num*50 : (batch_num+1)*50]
    
    # Before Layer 3 (LLM call)
    if not check_internet_connection():
        wait_for_internet()  # Pauses and retries
        
    # Process batch
    layer3.classify_batch(batch_skus)
```

**Internet Check Function:**
```python
def check_internet_connection():
    try:
        response = requests.get("https://www.google.com", timeout=5)
        return response.status_code == 200
    except:
        return False

def wait_for_internet():
    retry_count = 0
    while retry_count < 3:
        print(f"Waiting for internet... Retry {retry_count+1}/3")
        time.sleep(30)  # Wait 30 seconds
        if check_internet_connection():
            return True
        retry_count += 1
    return False  # Failed after 3 retries
```

**Behavior:**
- Before each LLM call (Layer 3, Layer 4), checks internet
- If no internet: Pauses, waits 30 seconds, retries up to 3 times
- If internet restored: Continues processing
- If still no internet: Skips LLM layers for that batch, logs error

**Benefit:** Resilient to network issues, doesn't crash or lose progress

---

### ✅ 5. Real-Time Progress in Terminal

**Implementation:**
```python
print(f"BATCH 1/20 - SKUs 1 to 50")
print(f"   🔄 Layer 1: Processing 50 SKUs...")
print(f"      ✅ Accepted: 18 | ❌ Rejected: 32")

print(f"   🔄 Layer 2: Processing 32 SKUs...")
print(f"      ✅ Accepted: 2 | ❌ Rejected: 30")

print(f"   🔄 Layer 3: Processing 30 SKUs via Azure OpenAI...")
      Progress: 10/30 SKUs processed...
      Progress: 20/30 SKUs processed...
      Progress: 30/30 SKUs processed...
print(f"      ✅ Accepted: 28 | ❌ Rejected: 2")

print(f"   🔄 Layer 4: Judging 28 classifications...")
      Progress: 10/28 judged...
      Progress: 20/28 judged...
print(f"      ✅ Approved: 22 | ❌ Rejected: 5 | ⚠️  Uncertain: 1")

print(f"   📊 Batch 1 Summary:")
print(f"      Classified: 42/50")
print(f"      Human Review: 8/50")
print(f"      Batch Time: 125.3s")
print(f"      Progress: 50/1000 SKUs (5.0%)")
print(f"      ETA: 42.1 minutes remaining")
```

**Benefit:** See exactly what's happening in real-time!

---

## New Improved Script

**File:** `run_batch_classification.py`

**Features:**
1. ✅ Full reasoning columns (layer3_reasoning_full, layer4_feedback_full)
2. ✅ source_sku_id column
3. ✅ bigbasket_url column (https://www.bigbasket.com/pd/{source_sku_id})
4. ✅ Batch processing (50 SKUs per batch)
5. ✅ Internet resilience (pause/retry on connection loss)
6. ✅ Real-time progress display
7. ✅ ETA calculation
8. ✅ Batch statistics tracking

---

## What Still Needs to Be Implemented

### ⚠️ Rework Loop (Priority!)

**Status:** NOT IMPLEMENTED

**What it does:**
- When Judge REJECTS: Send back to Layer 3 with feedback
- Layer 3 reclassifies with judge's suggestions
- Judge re-evaluates
- Repeat up to 3 times
- Only then send to human review

**Impact:**
- Current: 15.7% human review
- With rework: ~7-8% human review (50% reduction!)

**Estimated time:** 2-3 hours to implement

---

### What to Do with Rework Loop

**Implementation needed:**

1. Create `classifiers/layer3_llm_evaluator.py::classify_with_feedback()` method
2. Use `prompts.ACTIVE_LLM_REWORK_PROMPT` template
3. Add rework loop in main processing
4. Track rework attempts in state
5. Update Excel export to show rework history

---

## Summary

### What "Rejection" Means by Layer

| Layer | Classification Made? | Passes To Next | Why Rejected? |
|-------|---------------------|----------------|---------------|
| **Layer 1** | ✅ Yes (L1/L2/L3 assigned) | Layer 2 | Confidence < 0.80 |
| **Layer 2** | ✅ Yes (top-5 candidates) | Layer 3 | Similarity < 0.60 |
| **Layer 3** | ✅ Yes (L1/L2/L3 + reasoning) | Human Review | LLM confidence < 0.70 |
| **Layer 4** | ❌ No (validates Layer 3) | Rework or Human | Judge score < 0.80 |

### Rework Loop Status

**Current:** ❌ Not implemented - runs ONLY 1 time  
**Required:** ✅ Should run UP TO 3 TIMES before human review  
**Impact:** Would reduce human review from 15.7% → 7-8%

---

## Next Steps

### To Run Improved Version

```bash
python3 run_batch_classification.py
```

**Benefits:**
- All 5 improvements included
- Better Excel output
- Real-time progress
- Internet resilient

### To Add Rework Loop

Need to implement:
1. `classify_with_feedback()` method in Layer 3
2. Rework loop logic in main script
3. Track rework attempts
4. Update Excel with rework history

**Time:** 2-3 hours

---

**Files Created:**
- ✅ `run_batch_classification.py` - Improved version with all 5 enhancements
- ✅ `UNDERSTANDING_REJECTIONS.md` - This explanation document

**1000 SKU Test Results:**
- ✅ `output/1000_sku_test_results_20260317_225502.xlsx`
- ✅ `output/1000_sku_test_explanation_20260317_225502.md`

Would you like me to implement the rework loop next?