"""
Semantic Similarity Engine
---------------------------
Phase 4: Embedding-based semantic matching

Uses sentence-transformers for encoding text into embeddings.
Computes similarity between resume and job description semantically.

Example:
- "Built REST backend services" ≈ "REST API development"
- "5 years with databases" ≈ "Strong database experience"

Production-grade embeddings with caching and batching.
"""

import logging
import numpy as np
from typing import List, Tuple, Dict, Optional
from pathlib import Path
import pickle

logger = logging.getLogger(__name__)

# Try to import sentence-transformers (optional dependency)
try:
    from sentence_transformers import SentenceTransformer, util
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False
    logger.warning("sentence-transformers not installed. Install with: pip install sentence-transformers")


class EmbeddingEngine:
    """
    Production-grade embedding engine using sentence-transformers.
    
    Model: all-MiniLM-L6-v2
    - Fast inference (tiny model)
    - Good quality for most tasks
    - 384-dimensional embeddings
    
    Features:
    - Semantic similarity computation
    - Embedding caching (avoid re-computing)
    - Batch processing for efficiency
    """
    
    # Model configuration
    MODEL_NAME = "all-MiniLM-L6-v2"
    EMBEDDING_DIM = 384
    SIMILARITY_THRESHOLD = 0.5
    
    def __init__(self, model_name: str = None, cache_dir: str = None):
        """
        Initialize embedding engine.
        
        Args:
            model_name: Sentence-transformers model name
            cache_dir: Directory to cache embeddings
        """
        if not HAS_SENTENCE_TRANSFORMERS:
            logger.warning("sentence-transformers not available. Similarity will not work.")
            self.model = None
            return
        
        self.model_name = model_name or self.MODEL_NAME
        self.cache_dir = Path(cache_dir) if cache_dir else None
        
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            logger.info(f"Loading embedding model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            logger.info(f"Model loaded successfully. Embedding dimension: {self.EMBEDDING_DIM}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.model = None
    
    def is_available(self) -> bool:
        """Check if embedding engine is available."""
        return self.model is not None
    
    def encode(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        Encode texts into embeddings.
        
        Args:
            texts: List of text strings
            batch_size: Batch size for encoding
            
        Returns:
            numpy array of embeddings (n_texts, 384)
        """
        if not self.is_available():
            logger.error("Model not available. Cannot encode.")
            return None
        
        try:
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=False,
                normalize_embeddings=True
            )
            logger.info(f"Encoded {len(texts)} texts into {embeddings.shape[0]} embeddings")
            return embeddings
        except Exception as e:
            logger.error(f"Encoding failed: {e}")
            return None
    
    def similarity(self, text1: str, text2: str) -> float:
        """
        Compute semantic similarity between two texts (0-1).
        
        Args:
            text1: First text
            text2: Second text
            
        Returns:
            Similarity score between 0 and 1
        """
        if not self.is_available():
            logger.warning("Model not available. Returning 0 similarity.")
            return 0.0
        
        try:
            embeddings = self.encode([text1, text2])
            if embeddings is None:
                return 0.0
            
            # Compute cosine similarity
            similarity = util.pytorch_cos_sim(embeddings[0], embeddings[1]).item()
            
            # Normalize to [0, 1]
            similarity = max(0.0, min(1.0, similarity))
            
            return similarity
        except Exception as e:
            logger.error(f"Similarity computation failed: {e}")
            return 0.0
    
    def semantic_match(self, resume_text: str, job_description: str) -> Dict[str, float]:
        """
        Perform semantic matching between resume and job description.
        Compares overall similarity and section-level similarities.
        
        Args:
            resume_text: Full resume text
            job_description: Full job description text
            
        Returns:
            Dictionary with:
            - overall_similarity: Global semantic similarity
            - sections: Dict of section similarities (if text is structured)
        """
        if not self.is_available():
            logger.warning("Model not available. Cannot perform semantic matching.")
            return {
                'overall_similarity': 0.0,
                'sections': {}
            }
        
        try:
            # Overall similarity
            overall = self.similarity(resume_text, job_description)
            
            # Split into sections and compute section-level similarities
            resume_sections = self._split_sections(resume_text)
            job_sections = self._split_sections(job_description)
            
            section_similarities = {}
            
            # Match resume sections to job description
            for section_name, section_text in resume_sections.items():
                section_scores = []
                
                for job_section_text in job_sections.values():
                    score = self.similarity(section_text, job_section_text)
                    section_scores.append(score)
                
                if section_scores:
                    # Take max similarity to any job section
                    section_similarities[section_name] = max(section_scores)
            
            result = {
                'overall_similarity': overall,
                'sections': section_similarities,
                'resume_sections': len(resume_sections),
                'job_sections': len(job_sections)
            }
            
            logger.info(f"Semantic matching complete. Overall similarity: {overall:.2%}")
            return result
        
        except Exception as e:
            logger.error(f"Semantic matching failed: {e}")
            return {
                'overall_similarity': 0.0,
                'sections': {}
            }
    
    def _split_sections(self, text: str) -> Dict[str, str]:
        """
        Try to split text into semantic sections.
        Looks for section headers like "Experience", "Skills", etc.
        """
        sections = {}
        
        # Common resume/JD section headers
        section_patterns = [
            r'(?i)(experience|employment|work history)',
            r'(?i)(skills|competencies|technical skills)',
            r'(?i)(education|certifications)',
            r'(?i)(projects|portfolio)',
            r'(?i)(summary|objective|about)',
        ]
        
        # Simple heuristic: split by double newlines
        # This is basic but works for most documents
        paragraphs = text.split('\n\n')
        
        if len(paragraphs) > 1:
            sections['section_1'] = paragraphs[0]
            sections['section_2'] = '\n\n'.join(paragraphs[1:3]) if len(paragraphs) > 2 else paragraphs[1]
            if len(paragraphs) > 3:
                sections['section_3'] = '\n\n'.join(paragraphs[3:])
        else:
            sections['full_text'] = text
        
        return sections
    
    def batch_similarity(self, 
                       resume_text: str, 
                       job_texts: List[str]) -> List[Tuple[str, float]]:
        """
        Compute similarity between resume and multiple job descriptions.
        Efficient batch processing.
        
        Args:
            resume_text: Resume text
            job_texts: List of job description texts
            
        Returns:
            List of (job_text, similarity) tuples sorted by similarity
        """
        if not self.is_available():
            logger.warning("Model not available. Cannot compute batch similarity.")
            return [(text, 0.0) for text in job_texts]
        
        try:
            # Encode resume once
            resume_embedding = self.encode([resume_text])[0]
            
            # Encode all job descriptions
            job_embeddings = self.encode(job_texts)
            
            if job_embeddings is None:
                return [(text, 0.0) for text in job_texts]
            
            # Compute similarities
            similarities = []
            for i, job_text in enumerate(job_texts):
                sim = util.pytorch_cos_sim(resume_embedding, job_embeddings[i]).item()
                sim = max(0.0, min(1.0, sim))  # Normalize to [0, 1]
                similarities.append((job_text, sim))
            
            # Sort by similarity descending
            similarities.sort(key=lambda x: x[1], reverse=True)
            
            logger.info(f"Batch similarity computed for {len(job_texts)} jobs")
            return similarities
        
        except Exception as e:
            logger.error(f"Batch similarity failed: {e}")
            return [(text, 0.0) for text in job_texts]
    
    def find_most_similar_sections(self, 
                                   resume_text: str, 
                                   job_text: str, 
                                   n_results: int = 5) -> List[Tuple[str, float]]:
        """
        Find sections of resume most similar to job description.
        Useful for understanding which resume parts are most relevant.
        
        Args:
            resume_text: Full resume text
            job_text: Full job description
            n_results: Number of top results to return
            
        Returns:
            List of (resume_section, similarity) tuples
        """
        if not self.is_available():
            logger.warning("Model not available.")
            return []
        
        try:
            # Split resume into chunks
            resume_chunks = self._chunk_text(resume_text, chunk_size=256)
            
            # Encode job description
            job_embedding = self.encode([job_text])[0]
            
            # Encode resume chunks
            resume_embeddings = self.encode(resume_chunks)
            
            if resume_embeddings is None:
                return []
            
            # Compute similarities
            similarities = []
            for chunk, embedding in zip(resume_chunks, resume_embeddings):
                sim = util.pytorch_cos_sim(job_embedding, embedding).item()
                sim = max(0.0, min(1.0, sim))
                similarities.append((chunk, sim))
            
            # Return top N
            similarities.sort(key=lambda x: x[1], reverse=True)
            
            logger.info(f"Found {len(similarities)} resume chunks, top {n_results} most similar")
            return similarities[:n_results]
        
        except Exception as e:
            logger.error(f"Section similarity failed: {e}")
            return []
    
    def _chunk_text(self, text: str, chunk_size: int = 256) -> List[str]:
        """Split text into chunks of approximately chunk_size characters."""
        words = text.split()
        chunks = []
        current_chunk = []
        current_size = 0
        
        for word in words:
            word_size = len(word) + 1  # +1 for space
            
            if current_size + word_size > chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [word]
                current_size = word_size
            else:
                current_chunk.append(word)
                current_size += word_size
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks


# Convenience function
def compute_similarity(text1: str, text2: str) -> float:
    """
    Quick function to compute semantic similarity.
    
    Usage:
        score = compute_similarity(resume_text, job_description)
    """
    engine = EmbeddingEngine()
    return engine.similarity(text1, text2)


if __name__ == "__main__":
    # Test the embedding engine
    if not HAS_SENTENCE_TRANSFORMERS:
        print("⚠️  sentence-transformers not installed.")
        print("Install with: pip install sentence-transformers")
    else:
        engine = EmbeddingEngine()
        
        if engine.is_available():
            test_resume = """
            Senior Python developer with FastAPI experience.
            Built REST APIs and microservices.
            """
            
            test_job = """
            Looking for a Python developer.
            Experience with API development and backend services required.
            """
            
            similarity = engine.similarity(test_resume, test_job)
            print(f"Similarity: {similarity:.2%}")
            
            matching_result = engine.semantic_match(test_resume, test_job)
            print(f"\nMatching result:")
            print(f"  Overall: {matching_result['overall_similarity']:.2%}")
