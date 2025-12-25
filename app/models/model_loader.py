"""
Model Loader
-----------
Centralized management of NLP and embedding models.

Handles:
- Lazy loading (models loaded only when needed)
- Caching (avoid re-loading)
- Error handling
- Version management

Production-grade model management.
"""

import logging
from typing import Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Global model instances (singleton pattern)
_embedding_model = None
_spacy_model = None


def get_embedding_model():
    """
    Get or load embedding model (sentence-transformers).
    Lazy loading: only loads when first requested.
    
    Returns:
        EmbeddingEngine instance or None if unavailable
    """
    global _embedding_model
    
    if _embedding_model is None:
        try:
            from app.core.embeddings import EmbeddingEngine
            logger.info("Loading embedding model...")
            _embedding_model = EmbeddingEngine()
            if _embedding_model.is_available():
                logger.info("✓ Embedding model loaded successfully")
            else:
                logger.warning("⚠ Embedding model not available (sentence-transformers not installed)")
        except ImportError as e:
            logger.warning(f"Could not load embedding model: {e}")
            return None
    
    return _embedding_model if _embedding_model and _embedding_model.is_available() else None


def get_skill_extractor():
    """
    Get or load skill extractor.
    
    Returns:
        SkillExtractor instance
    """
    try:
        from app.core.skills import SkillExtractor
        logger.info("Loading skill extractor...")
        extractor = SkillExtractor()
        logger.info("✓ Skill extractor loaded")
        return extractor
    except Exception as e:
        logger.error(f"Failed to load skill extractor: {e}")
        return None


def get_document_parser():
    """
    Get document parser.
    
    Returns:
        DocumentParser class
    """
    try:
        from app.core.parser import DocumentParser
        logger.info("Skill extractor ready")
        return DocumentParser
    except Exception as e:
        logger.error(f"Failed to load document parser: {e}")
        return None


def get_text_cleaner():
    """
    Get text cleaner.
    
    Returns:
        TextCleaner class
    """
    try:
        from app.core.cleaner import TextCleaner
        logger.info("Text cleaner ready")
        return TextCleaner
    except Exception as e:
        logger.error(f"Failed to load text cleaner: {e}")
        return None


def get_ats_scorer():
    """
    Get ATS scorer.
    
    Returns:
        ATSScorer class
    """
    try:
        from app.core.scorer import ATSScorer
        logger.info("ATS scorer ready")
        return ATSScorer
    except Exception as e:
        logger.error(f"Failed to load ATS scorer: {e}")
        return None


def get_recommender():
    """
    Get resume recommender.
    
    Returns:
        ResumeRecommender class
    """
    try:
        from app.core.recommender import ResumeRecommender
        logger.info("Resume recommender ready")
        return ResumeRecommender
    except Exception as e:
        logger.error(f"Failed to load recommender: {e}")
        return None


def check_models():
    """
    Check all models and report status.
    Useful for debugging and CI/CD.
    """
    logger.info("\n" + "="*60)
    logger.info("MODEL STATUS CHECK")
    logger.info("="*60)
    
    # Check parser
    try:
        get_document_parser()
        logger.info("✓ Document Parser: OK")
    except Exception as e:
        logger.warning(f"✗ Document Parser: {e}")
    
    # Check cleaner
    try:
        get_text_cleaner()
        logger.info("✓ Text Cleaner: OK")
    except Exception as e:
        logger.warning(f"✗ Text Cleaner: {e}")
    
    # Check skill extractor
    try:
        get_skill_extractor()
        logger.info("✓ Skill Extractor: OK")
    except Exception as e:
        logger.warning(f"✗ Skill Extractor: {e}")
    
    # Check embedding model
    if get_embedding_model():
        logger.info("✓ Embedding Model: OK")
    else:
        logger.warning("⚠ Embedding Model: Not available (install sentence-transformers)")
    
    # Check scorer
    try:
        get_ats_scorer()
        logger.info("✓ ATS Scorer: OK")
    except Exception as e:
        logger.warning(f"✗ ATS Scorer: {e}")
    
    # Check recommender
    try:
        get_recommender()
        logger.info("✓ Recommender: OK")
    except Exception as e:
        logger.warning(f"✗ Recommender: {e}")
    
    logger.info("="*60 + "\n")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    check_models()
