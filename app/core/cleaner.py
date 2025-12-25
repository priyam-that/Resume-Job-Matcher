"""
Text Cleaning & Normalization Engine
-------------------------------------
Phase 2: Prepare raw text for AI processing

Transforms:
- Resume & JD text → AI-readable format
- Removes noise: bullets, extra spaces, special chars
- Normalizes tech terminology (JS → JavaScript)
- Handles edge cases for production systems

Production-grade text processing pipeline.
"""

import re
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class TextCleaner:
    """
    Production-grade text cleaner for resumes and job descriptions.
    
    Normalization rules:
    1. Lowercase (for consistency)
    2. Remove markdown/PDF artifacts
    3. Normalize tech terminology
    4. Fix spacing and line breaks
    5. Remove special Unicode characters
    """
    
    # Tech term normalization dictionary
    TECH_SYNONYMS = {
        'js': 'javascript',
        'ts': 'typescript',
        'py': 'python',
        'c#': 'csharp',
        'c++': 'cplusplus',
        'node': 'nodejs',
        'react.js': 'react',
        'vue.js': 'vue',
        'ml': 'machine learning',
        'ai': 'artificial intelligence',
        'llm': 'large language model',
        'nlp': 'natural language processing',
        'gpt': 'generative pretrained transformer',
        'cv': 'computer vision',
        'rnn': 'recurrent neural network',
        'lstm': 'long short term memory',
        'rest api': 'rest apis',
        'sql': 'structured query language',
        'nosql': 'nosql database',
        'cicd': 'ci/cd',
        'oop': 'object oriented programming',
        'fp': 'functional programming',
        'aws': 'amazon web services',
        'gcp': 'google cloud platform',
        'db': 'database',
        'db2': 'database',
        'er diagram': 'entity relationship diagram',
        'orm': 'object relational mapping',
        'http': 'hypertext transfer protocol',
        'ssl': 'secure socket layer',
        'tls': 'transport layer security',
        'jwt': 'json web token',
        'oauth': 'open authorization',
        'api': 'application programming interface',
        'sdk': 'software development kit',
        'cli': 'command line interface',
        'ui': 'user interface',
        'ux': 'user experience',
        'qa': 'quality assurance',
        'git': 'version control',
        'scm': 'source code management',
        'ci': 'continuous integration',
        'cd': 'continuous deployment',
        'devops': 'devops',
        'microservice': 'microservices',
        'rdbms': 'relational database',
        'etl': 'extract transform load',
        'bi': 'business intelligence',
        'dw': 'data warehouse',
        'oltp': 'online transaction processing',
        'olap': 'online analytical processing',
    }
    
    # Common bullet point markers
    BULLET_PATTERNS = [
        r'^\s*[\•\-\*\+]\s+',  # Bullet points
        r'^\s*\d+\.\s+',        # Numbered lists (1. 2. 3.)
        r'^\s*[a-z]\.\s+',      # Letter lists (a. b. c.)
    ]
    
    @staticmethod
    def clean(text: str) -> str:
        """
        Main cleaning pipeline. Applies all normalization steps.
        
        Args:
            text: Raw extracted text
            
        Returns:
            Cleaned, normalized text ready for AI processing
        """
        if not text or not isinstance(text, str):
            logger.warning(f"Invalid input: {type(text)}")
            return ""
        
        # Step 1: Remove URLs
        text = TextCleaner._remove_urls(text)
        
        # Step 2: Remove emails (optional - keep context if needed)
        text = TextCleaner._remove_emails(text)
        
        # Step 3: Remove extra whitespace and normalize line breaks
        text = TextCleaner._normalize_whitespace(text)
        
        # Step 4: Remove/normalize bullet points
        text = TextCleaner._normalize_bullets(text)
        
        # Step 5: Remove special Unicode characters (keep ASCII + common accents)
        text = TextCleaner._remove_special_chars(text)
        
        # Step 6: Lowercase for consistency
        text = text.lower()
        
        # Step 7: Normalize tech terminology
        text = TextCleaner._normalize_tech_terms(text)
        
        # Step 8: Remove extra spaces again (after normalization)
        text = " ".join(text.split())
        
        logger.info(f"Cleaned text: {len(text)} characters")
        return text
    
    @staticmethod
    def _remove_urls(text: str) -> str:
        """Remove URLs and links."""
        # Matches http, https, ftp, www
        url_pattern = r'https?://\S+|www\.\S+|ftp://\S+'
        return re.sub(url_pattern, '', text, flags=re.IGNORECASE)
    
    @staticmethod
    def _remove_emails(text: str) -> str:
        """Remove email addresses."""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        return re.sub(email_pattern, '', text)
    
    @staticmethod
    def _normalize_whitespace(text: str) -> str:
        """
        Normalize whitespace:
        - Convert multiple spaces to single space
        - Convert tabs to spaces
        - Preserve paragraph breaks (double newlines)
        """
        # Convert tabs to spaces
        text = text.replace('\t', '  ')
        
        # Preserve paragraph breaks, then clean up
        paragraphs = text.split('\n\n')
        cleaned_paragraphs = []
        
        for para in paragraphs:
            # Clean individual paragraph
            lines = para.split('\n')
            cleaned_lines = [' '.join(line.split()) for line in lines]
            cleaned_para = ' '.join(cleaned_lines)
            if cleaned_para.strip():
                cleaned_paragraphs.append(cleaned_para)
        
        return '\n\n'.join(cleaned_paragraphs)
    
    @staticmethod
    def _normalize_bullets(text: str) -> str:
        """Remove bullet point markers, convert to plain text."""
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Remove bullet markers
            cleaned_line = line
            for pattern in TextCleaner.BULLET_PATTERNS:
                cleaned_line = re.sub(pattern, '', cleaned_line)
            
            if cleaned_line.strip():
                cleaned_lines.append(cleaned_line.strip())
        
        return '\n'.join(cleaned_lines)
    
    @staticmethod
    def _remove_special_chars(text: str) -> str:
        """
        Remove problematic Unicode characters while preserving meaning.
        Keeps: ASCII letters/numbers, spaces, common punctuation, accented chars
        """
        # Keep alphanumeric, spaces, and common punctuation
        # This regex is permissive: [^\x00-\x7F] removes non-ASCII
        # We'll be more selective
        
        # Remove common garbage characters
        garbage_chars = ['\x00', '\x01', '\x02', '\x03', '\x04', '\x05', 
                        '\x06', '\x07', '\x08', '\x0b', '\x0c', '\x0e', 
                        '\x0f', '\x1a']
        
        for char in garbage_chars:
            text = text.replace(char, '')
        
        # Convert common smart quotes and dashes to ASCII equivalents
        replacements = {
            '"': '"',   # Smart double quote to straight
            '"': '"',   # Smart double quote to straight
            ''': "'",   # Smart single quote to straight
            ''': "'",   # Smart single quote to straight
            '–': '-',   # En dash to hyphen
            '—': '-',   # Em dash to hyphen
            '…': '...',  # Ellipsis to dots
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text
    
    @staticmethod
    def _normalize_tech_terms(text: str) -> str:
        """
        Normalize common tech terminology abbreviations.
        Example: "JS" → "javascript", "ML" → "machine learning"
        """
        # Sort by length (longest first) to avoid partial replacements
        sorted_synonyms = sorted(
            TextCleaner.TECH_SYNONYMS.items(),
            key=lambda x: len(x[0]),
            reverse=True
        )
        
        for old_term, new_term in sorted_synonyms:
            # Use word boundaries to match whole words only
            pattern = r'\b' + re.escape(old_term) + r'\b'
            text = re.sub(pattern, new_term, text, flags=re.IGNORECASE)
        
        return text
    
    @staticmethod
    def clean_chunk(text: str, max_length: int = 512) -> List[str]:
        """
        Split long text into semantic chunks for embedding.
        Useful for splitting long resumes/JDs into smaller pieces.
        
        Args:
            text: Text to chunk
            max_length: Max characters per chunk
            
        Returns:
            List of text chunks
        """
        cleaned = TextCleaner.clean(text)
        
        if len(cleaned) <= max_length:
            return [cleaned]
        
        # Split by sentences/periods
        sentences = cleaned.split('. ')
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            test_chunk = current_chunk + sentence + ". "
            
            if len(test_chunk) <= max_length:
                current_chunk = test_chunk
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks


# Convenience function
def clean_text(text: str) -> str:
    """
    Quick function to clean text.
    
    Usage:
        cleaned = clean_text(raw_resume_text)
    """
    return TextCleaner.clean(text)


if __name__ == "__main__":
    # Test the cleaner
    test_text = """
    Here's a PROFESSIONAL resume with:
    • JavaScript & TypeScript expertise
    • REST API development
    • CI/CD pipelines using Jenkins
    
    Contact: john@example.com | https://github.com/john
    
    Experience:
    1. Built ML models for recommendation systems
    2. Worked with AWS & GCP cloud platforms
    3. Designed Database architectures
    """
    
    print("ORIGINAL TEXT:")
    print(test_text)
    print("\n" + "="*60 + "\n")
    
    cleaned = clean_text(test_text)
    
    print("CLEANED TEXT:")
    print(cleaned)
