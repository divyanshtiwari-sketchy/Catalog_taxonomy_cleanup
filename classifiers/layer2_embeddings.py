"""
Layer 2: Embedding-Based Similarity Search
Semantic matching using sentence transformers and cosine similarity
"""

import os
import pickle
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from config import settings


class EmbeddingClassifier:
    """
    Embedding-based classifier using semantic similarity
    """
    
    def __init__(self, taxonomy_df: pd.DataFrame):
        """
        Initialize the embedding classifier
        
        Args:
            taxonomy_df: DataFrame with taxonomy master (L1, L2, L3 columns)
        """
        self.taxonomy_df = taxonomy_df
        self.confidence_threshold = settings.LAYER2_CONFIDENCE_THRESHOLD
        self.model_name = settings.EMBEDDING_MODEL
        
        print(f"✅ Layer 2 initializing...")
        print(f"   Taxonomy paths: {len(taxonomy_df)}")
        print(f"   Confidence threshold: {self.confidence_threshold}")
        print(f"   Embedding model: {self.model_name}")
        
        # Load or create embeddings
        self.model = None
        self.taxonomy_embeddings = None
        self.taxonomy_texts = None
        
        self._initialize_embeddings()
    
    def _initialize_embeddings(self):
        """
        Load embedding model and pre-compute taxonomy embeddings
        """
        cache_file = os.path.join(settings.CACHE_DIR, "taxonomy_embeddings.pkl")
        
        # Create cache directory if needed
        os.makedirs(settings.CACHE_DIR, exist_ok=True)
        
        # Try to load from cache
        if settings.CACHE_TAXONOMY_EMBEDDINGS and os.path.exists(cache_file):
            print(f"   Loading cached taxonomy embeddings from {cache_file}...")
            try:
                with open(cache_file, 'rb') as f:
                    cache_data = pickle.load(f)
                    self.taxonomy_embeddings = cache_data['embeddings']
                    self.taxonomy_texts = cache_data['texts']
                    self.model_name = cache_data['model_name']
                
                print(f"   ✅ Loaded {len(self.taxonomy_embeddings)} cached embeddings")
                
                # Load model for SKU embeddings
                print(f"   Loading embedding model: {self.model_name}")
                self.model = SentenceTransformer(self.model_name)
                print(f"   ✅ Model loaded")
                
                return
            except Exception as e:
                print(f"   ⚠️  Cache load failed: {e}")
                print(f"   Will regenerate embeddings...")
        
        # Generate embeddings
        print(f"   Generating taxonomy embeddings...")
        
        # Load model
        print(f"   Loading embedding model: {self.model_name}")
        self.model = SentenceTransformer(self.model_name)
        print(f"   ✅ Model loaded")
        
        # Create taxonomy texts with keywords from bb_rules
        from config import bb_rules
        
        self.taxonomy_texts = []
        for idx, row in self.taxonomy_df.iterrows():
            l1, l2, l3 = row['L1'], row['L2'], row['L3']
            
            # Start with basic taxonomy path
            text_parts = [l3, l2, l1]
            
            # Add category keywords if available (for richer context)
            if l3 in bb_rules.CATEGORY_KEYWORDS:
                keywords = bb_rules.CATEGORY_KEYWORDS[l3]
                # Add top 10 keywords for this category
                text_parts.extend(keywords[:10])
            
            # Combine into descriptive text
            text = ' '.join(text_parts)
            
            self.taxonomy_texts.append(text)
        
        # Generate embeddings
        print(f"   Encoding {len(self.taxonomy_texts)} taxonomy paths...")
        self.taxonomy_embeddings = self.model.encode(
            self.taxonomy_texts,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        
        print(f"   ✅ Generated embeddings: shape {self.taxonomy_embeddings.shape}")
        
        # Cache embeddings
        if settings.CACHE_TAXONOMY_EMBEDDINGS:
            print(f"   Caching embeddings to {cache_file}...")
            cache_data = {
                'embeddings': self.taxonomy_embeddings,
                'texts': self.taxonomy_texts,
                'model_name': self.model_name
            }
            with open(cache_file, 'wb') as f:
                pickle.dump(cache_data, f)
            print(f"   ✅ Embeddings cached")
    
    def _create_sku_text(self, sku_data: Dict) -> str:
        """
        Create combined text from SKU for embedding
        
        Args:
            sku_data: Dictionary with SKU information
            
        Returns:
            Combined text string
        """
        # Combine important fields
        parts = []
        
        # Product name (most important)
        if sku_data.get('sku_name'):
            parts.append(str(sku_data['sku_name']))
        
        # Description
        if sku_data.get('sku_description'):
            parts.append(str(sku_data['sku_description']))
        
        # About the product (rich content)
        if sku_data.get('ds_about_the_product'):
            about = str(sku_data['ds_about_the_product'])
            # Limit length to avoid overwhelming the embedding
            if len(about) > 500:
                about = about[:500]
            parts.append(about)
        
        # Features (rich content)
        if sku_data.get('ds_features'):
            features = str(sku_data['ds_features'])
            if len(features) > 300:
                features = features[:300]
            parts.append(features)
        
        # Benefits
        if sku_data.get('ds_benefits'):
            benefits = str(sku_data['ds_benefits'])
            if len(benefits) > 200:
                benefits = benefits[:200]
            parts.append(benefits)
        
        # Brand (if available)
        if sku_data.get('brand'):
            parts.append(f"Brand: {sku_data['brand']}")
        
        # Combine with spaces
        combined = ' '.join(parts)
        
        return combined
    
    def _find_top_k_similar(self, sku_embedding: np.ndarray, k: int = 5) -> List[Tuple[int, float]]:
        """
        Find top K most similar taxonomy paths
        
        Args:
            sku_embedding: Embedding vector for SKU
            k: Number of top candidates to return
            
        Returns:
            List of (taxonomy_index, similarity_score) tuples
        """
        # Calculate cosine similarity
        similarities = cosine_similarity(
            sku_embedding.reshape(1, -1),
            self.taxonomy_embeddings
        )[0]
        
        # Get top K indices
        top_k_indices = np.argsort(similarities)[-k:][::-1]
        
        # Return (index, score) pairs
        results = [(int(idx), float(similarities[idx])) for idx in top_k_indices]
        
        return results
    
    def classify_sku(self, sku_data: Dict, return_candidates: bool = False) -> Dict:
        """
        Classify a single SKU using embedding similarity
        
        Args:
            sku_data: Dictionary with SKU information
            return_candidates: If True, return top 5 candidates
            
        Returns:
            Classification result dictionary
        """
        sku_id = sku_data.get('sku_id', 'unknown')
        
        # 1. Create SKU text
        sku_text = self._create_sku_text(sku_data)
        
        if not sku_text.strip():
            # No text to embed
            return {
                'sku_id': sku_id,
                'L1': None,
                'L2': None,
                'L3': None,
                'confidence': 0.0,
                'classified_by': 'layer2_embeddings',
                'method': 'no_text',
                'top_5_candidates': []
            }
        
        # 2. Generate SKU embedding
        sku_embedding = self.model.encode(sku_text, convert_to_numpy=True)
        
        # 3. Find top 5 similar taxonomy paths
        top_k = self._find_top_k_similar(sku_embedding, k=5)
        
        # 4. Get top candidate
        if not top_k:
            return {
                'sku_id': sku_id,
                'L1': None,
                'L2': None,
                'L3': None,
                'confidence': 0.0,
                'classified_by': 'layer2_embeddings',
                'method': 'no_match',
                'top_5_candidates': []
            }
        
        top_idx, top_similarity = top_k[0]
        top_taxonomy = self.taxonomy_df.iloc[top_idx]
        
        # 5. Build candidate list for Layer 3
        candidates = []
        for idx, similarity in top_k:
            tax_row = self.taxonomy_df.iloc[idx]
            candidates.append({
                'L1': tax_row['L1'],
                'L2': tax_row['L2'],
                'L3': tax_row['L3'],
                'similarity': similarity
            })
        
        # 6. Return result
        result = {
            'sku_id': sku_id,
            'L1': top_taxonomy['L1'],
            'L2': top_taxonomy['L2'],
            'L3': top_taxonomy['L3'],
            'confidence': top_similarity,  # Cosine similarity as confidence
            'classified_by': 'layer2_embeddings',
            'method': 'semantic_similarity',
            'top_5_candidates': candidates,
            'sku_text_preview': sku_text[:200]  # For debugging
        }
        
        return result
    
    def classify_batch(self, skus: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """
        Classify a batch of SKUs
        
        Args:
            skus: List of SKU data dictionaries
            
        Returns:
            Tuple of (accepted_classifications, rejected_skus)
        """
        accepted = []
        rejected = []
        
        for sku_data in skus:
            result = self.classify_sku(sku_data, return_candidates=True)
            
            # Check if confidence meets threshold
            if result['confidence'] >= self.confidence_threshold:
                accepted.append(result)
            else:
                # Pass to next layer with classification attempt and candidates
                sku_data['layer2_result'] = result
                sku_data['layer2_candidates'] = result['top_5_candidates']
                rejected.append(sku_data)
        
        return accepted, rejected
    
    def get_candidates(self, skus: List[Dict], top_k: int = 5) -> Dict[str, List[Dict]]:
        """
        Get top K candidate categories for each SKU (for Layer 3)
        
        Args:
            skus: List of SKU data dictionaries
            top_k: Number of candidates to return
            
        Returns:
            Dictionary mapping sku_id to list of candidate categories
        """
        candidates_map = {}
        
        for sku_data in skus:
            sku_id = sku_data.get('sku_id', 'unknown')
            
            # Check if we already computed candidates in classify_sku
            if 'layer2_candidates' in sku_data:
                candidates_map[sku_id] = sku_data['layer2_candidates']
            else:
                # Compute candidates
                result = self.classify_sku(sku_data, return_candidates=True)
                candidates_map[sku_id] = result['top_5_candidates']
        
        return candidates_map
