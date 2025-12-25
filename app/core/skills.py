"""
Skill Extraction Engine
-----------------------
Phase 3: Extract technical skills from resumes and job descriptions

Three layers of extraction:
1. Dictionary matching (against master skills.json)
2. spaCy NER (Named Entity Recognition for tech terms)
3. Phrase mining (extract common phrases like "REST APIs", "CI/CD")

Production-grade skill detection with confidence scoring.
"""

import json
import logging
import re
from typing import Dict, List, Set, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class SkillExtractor:
    """
    Production-grade skill extractor for tech resumes and JDs.
    
    Features:
    - Dictionary-based matching (high precision)
    - Pattern-based phrase mining (catches custom phrases)
    - Confidence scoring for matches
    - Handles variations and abbreviations
    """
    
    def __init__(self, skills_db_path: str = None):
        """
        Initialize skill extractor with master skills database.
        
        Args:
            skills_db_path: Path to skills.json. Auto-detected if None.
        """
        if skills_db_path is None:
            # Auto-detect skills.json location
            current_dir = Path(__file__).parent.parent
            skills_db_path = current_dir / "data" / "skills.json"
        
        self.skills_db_path = Path(skills_db_path)
        self.skills_database = self._load_skills_database()
        self.all_skills = self._flatten_skills_db()
        
        logger.info(f"Loaded {len(self.all_skills)} skills from database")
    
    def _load_skills_database(self) -> Dict[str, List[str]]:
        """Load master skills database from JSON."""
        try:
            with open(self.skills_db_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Skills database not found: {self.skills_db_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in skills database: {e}")
            raise
    
    def _flatten_skills_db(self) -> Dict[str, str]:
        """
        Flatten nested skills database into single dict for easy lookup.
        Returns: {skill: category}
        Example: {'python': 'programming_languages', 'docker': 'devops_ci_cd'}
        """
        flat_db = {}
        for category, skills in self.skills_database.items():
            for skill in skills:
                flat_db[skill.lower()] = category
        return flat_db
    
    def extract_skills(self, text: str) -> Dict[str, any]:
        """
        Extract all skills from text using multiple methods.
        
        Args:
            text: Cleaned text from resume or JD
            
        Returns:
            Dictionary with:
            - skills: Set of extracted skills
            - skills_with_confidence: List of (skill, confidence) tuples
            - by_category: Skills grouped by category
            - phrases: Extracted skill phrases
        """
        if not text:
            return {
                'skills': set(),
                'skills_with_confidence': [],
                'by_category': {},
                'phrases': []
            }
        
        # Lowercase for consistent matching
        text_lower = text.lower()
        
        # Method 1: Dictionary matching
        dict_matches = self._dictionary_matching(text_lower)
        
        # Method 2: Phrase mining
        phrases = self._extract_phrases(text_lower)
        
        # Combine results
        all_skills = set(dict_matches.keys()) | set(p[0] for p in phrases)
        
        # Group by category
        by_category = self._group_by_category(all_skills)
        
        # Build confidence-scored list
        skills_with_confidence = self._score_skills(dict_matches, phrases, text_lower)
        
        return {
            'skills': all_skills,
            'skills_with_confidence': sorted(
                skills_with_confidence,
                key=lambda x: x[1],
                reverse=True
            ),
            'by_category': by_category,
            'phrases': phrases,
            'count': len(all_skills)
        }
    
    def _dictionary_matching(self, text: str) -> Dict[str, Tuple[str, int]]:
        """
        Match skills from master database using word boundaries.
        
        Returns: {skill: (category, count)}
        """
        matches = {}
        
        for skill, category in self.all_skills.items():
            # Use word boundaries to avoid partial matches
            # e.g., match "python" but not "python-" in "python-dev"
            pattern = r'\b' + re.escape(skill) + r'\b'
            count = len(re.findall(pattern, text, re.IGNORECASE))
            
            if count > 0:
                matches[skill] = (category, count)
        
        logger.info(f"Dictionary matching found {len(matches)} skills")
        return matches
    
    def _extract_phrases(self, text: str) -> List[Tuple[str, float]]:
        """
        Extract skill phrases that might not be in dictionary.
        Examples: "REST APIs", "CI/CD pipelines", "microservices architecture"
        
        Returns: List of (phrase, confidence) tuples
        """
        phrases = []
        
        # Common technical phrases
        technical_phrases = [
            # APIs & Web
            (r'rest\s+api', 'rest api'),
            (r'graphql\s+api', 'graphql'),
            (r'rest\s+service', 'rest api'),
            
            # Cloud & Infrastructure
            (r'cloud\s+infrastructure', 'cloud infrastructure'),
            (r'containerization|container\s+orchestration', 'containerization'),
            
            # Architecture Patterns
            (r'microservice[s]?\s+architecture', 'microservices architecture'),
            (r'event\s+driven\s+architecture', 'event driven architecture'),
            (r'serverless\s+computing', 'serverless computing'),
            (r'distributed\s+system', 'distributed systems'),
            
            # Database
            (r'database\s+design|database\s+architect', 'database design'),
            (r'sql\s+optimization|query\s+optimization', 'query optimization'),
            (r'data\s+replication|database\s+replication', 'database replication'),
            
            # DevOps
            (r'continuous\s+integration|ci\s+cd|continuous\s+deploy', 'ci/cd'),
            (r'infrastructure\s+as\s+code|iac', 'infrastructure as code'),
            (r'configuration\s+management', 'configuration management'),
            
            # Development
            (r'software\s+architecture|system\s+design', 'system design'),
            (r'api\s+design|api\s+development', 'api design'),
            (r'web\s+development|full\s+stack', 'web development'),
            (r'mobile\s+development', 'mobile development'),
            (r'backend\s+development|backend\s+service', 'backend development'),
            (r'frontend\s+development', 'frontend development'),
            
            # Testing
            (r'unit\s+test|automated\s+test', 'unit testing'),
            (r'integration\s+test', 'integration testing'),
            (r'end\s+to\s+end\s+test|e2e\s+test', 'e2e testing'),
            
            # ML/Data
            (r'machine\s+learning', 'machine learning'),
            (r'deep\s+learning', 'deep learning'),
            (r'natural\s+language\s+processing|nlp', 'nlp'),
            (r'computer\s+vision', 'computer vision'),
            (r'data\s+science', 'data science'),
            (r'data\s+analysis|data\s+analytics', 'data analytics'),
            (r'data\s+engineering', 'data engineering'),
            (r'big\s+data', 'big data'),
        ]
        
        for pattern, phrase_name in technical_phrases:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                # Confidence: more occurrences = higher confidence
                confidence = min(len(matches) / 3.0, 1.0)  # Cap at 1.0
                phrases.append((phrase_name, confidence))
        
        # Remove duplicates, keeping highest confidence
        phrase_dict = {}
        for phrase, conf in phrases:
            if phrase not in phrase_dict or conf > phrase_dict[phrase]:
                phrase_dict[phrase] = conf
        
        result = [(phrase, conf) for phrase, conf in phrase_dict.items()]
        
        logger.info(f"Phrase mining found {len(result)} phrases")
        return sorted(result, key=lambda x: x[1], reverse=True)
    
    def _score_skills(self, dict_matches: Dict, phrases: List[Tuple], text: str) -> List[Tuple[str, float]]:
        """
        Score skills based on:
        - Frequency in text
        - Presence in dictionary
        - Context in job descriptions
        """
        scored_skills = []
        
        # Score dictionary matches
        for skill, (category, count) in dict_matches.items():
            # Confidence based on frequency (capped at 1.0)
            confidence = min(count / 5.0, 1.0)
            
            # Boost confidence for primary skills (programming, frameworks)
            if category in ['programming_languages', 'web_frameworks', 'databases']:
                confidence = min(confidence * 1.2, 1.0)
            
            scored_skills.append((skill, confidence))
        
        # Add phrase scores (already scored)
        for phrase, conf in phrases:
            scored_skills.append((phrase, conf))
        
        return scored_skills
    
    def _group_by_category(self, skills: Set[str]) -> Dict[str, List[str]]:
        """Group extracted skills by category."""
        grouped = {}
        
        for skill in skills:
            # Check if it's in database
            if skill in self.all_skills:
                category = self.all_skills[skill]
            else:
                # For phrases not in database, assign to generic category
                category = 'technical_skills'
            
            if category not in grouped:
                grouped[category] = []
            
            grouped[category].append(skill)
        
        return {
            cat: sorted(skills) 
            for cat, skills in grouped.items()
        }
    
    def get_missing_skills(self, resume_skills: Set[str], job_skills: Set[str]) -> Set[str]:
        """
        Find skills required by job but missing from resume.
        
        Args:
            resume_skills: Set of skills extracted from resume
            job_skills: Set of skills extracted from job description
            
        Returns:
            Set of missing skills
        """
        missing = job_skills - resume_skills
        logger.info(f"Resume missing {len(missing)} skills from job")
        return missing
    
    def get_matching_skills(self, resume_skills: Set[str], job_skills: Set[str]) -> Set[str]:
        """Find skills that match between resume and job."""
        matching = resume_skills & job_skills
        logger.info(f"Found {len(matching)} matching skills")
        return matching


# Convenience function
def extract_skills(text: str) -> Dict[str, any]:
    """
    Quick function to extract skills from text.
    
    Usage:
        result = extract_skills(resume_text)
        print(result['skills'])  # Set of skills
        print(result['by_category'])  # Dict of skills by category
    """
    extractor = SkillExtractor()
    return extractor.extract_skills(text)


if __name__ == "__main__":
    # Test the extractor
    test_resume = """
    Senior Python Developer with 5 years of experience.
    
    Skills:
    - Python, JavaScript, TypeScript
    - FastAPI, Django, React, Vue.js
    - PostgreSQL, MongoDB, Redis
    - Docker, Kubernetes, Jenkins
    - AWS, Google Cloud Platform
    - Machine Learning with TensorFlow and PyTorch
    - RESTful APIs, GraphQL
    - Git, GitHub, GitLab
    """
    
    print("TEST RESUME:")
    print(test_resume)
    print("\n" + "="*60 + "\n")
    
    result = extract_skills(test_resume)
    
    print(f"EXTRACTED SKILLS: ({result['count']})")
    for skill, confidence in result['skills_with_confidence'][:10]:
        print(f"  • {skill:30} {confidence:.2%}")
    
    print(f"\nBY CATEGORY:")
    for category, skills in result['by_category'].items():
        print(f"  {category}:")
        for skill in skills[:5]:
            print(f"    - {skill}")
