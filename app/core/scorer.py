"""
ATS Scoring Engine
-------------------
Phase 5: Compute match scores between resume and job description

Combines three scoring methods:
1. Keyword Score (40%): % of job keywords found in resume
2. Skill Score (30%): Hard skill overlap
3. Semantic Score (30%): Embedding-based similarity

Final Score = 0.4*keyword + 0.3*skill + 0.3*semantic

Production-grade scoring with detailed breakdowns.
"""

import logging
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ScoreBreakdown:
    """Detailed score breakdown for transparency."""
    keyword_score: float
    skill_score: float
    semantic_score: float
    final_score: float
    matched_keywords: List[str]
    missing_keywords: List[str]
    matched_skills: Set[str]
    missing_skills: Set[str]
    details: Dict[str, any]


class ATSScorer:
    """
    Production-grade ATS scoring engine.
    
    Scoring formula:
    Final = 0.4*keyword_score + 0.3*skill_score + 0.3*semantic_score
    
    Each component is normalized to [0, 1].
    """
    
    # Scoring weights
    WEIGHTS = {
        'keyword': 0.4,
        'skill': 0.3,
        'semantic': 0.3
    }
    
    # Keywords that are heavily weighted
    HIGH_PRIORITY_KEYWORDS = {
        'experience', 'years', 'proven', 'strong', 'expert',
        'lead', 'architect', 'design', 'develop', 'manage'
    }
    
    def __init__(self, 
                 keyword_weight: float = 0.4,
                 skill_weight: float = 0.3,
                 semantic_weight: float = 0.3):
        """
        Initialize scorer with custom weights.
        
        Args:
            keyword_weight: Weight for keyword score
            skill_weight: Weight for skill score
            semantic_weight: Weight for semantic score
        """
        # Normalize weights
        total = keyword_weight + skill_weight + semantic_weight
        self.weights = {
            'keyword': keyword_weight / total,
            'skill': skill_weight / total,
            'semantic': semantic_weight / total
        }
        
        logger.info(f"Scorer initialized with weights: {self.weights}")
    
    def score(self,
              resume_text: str,
              job_description: str,
              resume_skills: Set[str],
              job_skills: Set[str],
              semantic_similarity: float = None) -> ScoreBreakdown:
        """
        Compute ATS match score.
        
        Args:
            resume_text: Full resume text
            job_description: Full job description text
            resume_skills: Set of skills extracted from resume
            job_skills: Set of skills required by job
            semantic_similarity: Pre-computed semantic similarity (optional)
            
        Returns:
            ScoreBreakdown with detailed scoring information
        """
        
        # Component 1: Keyword Matching Score
        keyword_score, matched_kw, missing_kw = self._compute_keyword_score(
            resume_text, job_description
        )
        
        # Component 2: Skill Matching Score
        skill_score, matched_skills, missing_skills = self._compute_skill_score(
            resume_skills, job_skills
        )
        
        # Component 3: Semantic Similarity Score
        semantic_score = semantic_similarity if semantic_similarity is not None else 0.0
        
        # Weighted final score
        final_score = (
            self.weights['keyword'] * keyword_score +
            self.weights['skill'] * skill_score +
            self.weights['semantic'] * semantic_score
        )
        
        # Ensure final score is in [0, 1]
        final_score = max(0.0, min(1.0, final_score))
        
        breakdown = ScoreBreakdown(
            keyword_score=keyword_score,
            skill_score=skill_score,
            semantic_score=semantic_score,
            final_score=final_score,
            matched_keywords=matched_kw,
            missing_keywords=missing_kw,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            details={
                'weights': self.weights,
                'total_job_skills': len(job_skills),
                'matched_skills_count': len(matched_skills),
                'missing_skills_count': len(missing_skills),
                'keyword_matches': len(matched_kw),
                'keyword_misses': len(missing_kw)
            }
        )
        
        logger.info(
            f"Score computed: {final_score:.2%} "
            f"(keyword: {keyword_score:.2%}, skill: {skill_score:.2%}, semantic: {semantic_score:.2%})"
        )
        
        return breakdown
    
    def _compute_keyword_score(self, resume_text: str, job_text: str) -> Tuple[float, List[str], List[str]]:
        """
        Compute keyword matching score.
        
        Strategy:
        1. Extract key terms from job description
        2. Check if they appear in resume
        3. Score based on coverage percentage
        
        Returns:
            (keyword_score, matched_keywords, missing_keywords)
        """
        # Extract keywords from job description
        job_keywords = self._extract_keywords(job_text)
        
        # Check which ones appear in resume
        resume_lower = resume_text.lower()
        matched = []
        missing = []
        
        for keyword in job_keywords:
            # Simple substring check (works for multi-word keywords too)
            if keyword.lower() in resume_lower:
                matched.append(keyword)
            else:
                missing.append(keyword)
        
        # Calculate coverage percentage
        if len(job_keywords) == 0:
            keyword_score = 0.5  # Neutral score if no keywords found
        else:
            keyword_score = len(matched) / len(job_keywords)
        
        logger.debug(
            f"Keyword score: {len(matched)}/{len(job_keywords)} = {keyword_score:.2%}"
        )
        
        return keyword_score, matched, missing
    
    def _extract_keywords(self, text: str) -> List[str]:
        """
        Extract important keywords from text.
        
        Strategy:
        1. Split into words
        2. Filter by length (> 3 chars)
        3. Prioritize job-related terms
        4. Remove common stop words
        """
        # Common stop words (minimal set for resumes)
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
            'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these',
            'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'as'
        }
        
        # Split text into words and normalize
        words = text.lower().split()
        
        keywords = []
        for word in words:
            # Clean word (remove punctuation)
            clean_word = ''.join(c for c in word if c.isalnum() or c in ['-', '+'])
            
            # Filter
            if (len(clean_word) > 3 and 
                clean_word not in stop_words and
                not clean_word.isdigit()):
                keywords.append(clean_word)
        
        # Get unique keywords and sort by priority
        unique_keywords = list(set(keywords))
        
        # Prioritize high-value keywords
        high_priority = [kw for kw in unique_keywords if kw in self.HIGH_PRIORITY_KEYWORDS]
        others = [kw for kw in unique_keywords if kw not in self.HIGH_PRIORITY_KEYWORDS]
        
        # Return high priority first, limited to top terms
        result = high_priority + others
        
        logger.debug(f"Extracted {len(result)} keywords from text")
        return result[:50]  # Limit to top 50 keywords
    
    def _compute_skill_score(self, 
                           resume_skills: Set[str], 
                           job_skills: Set[str]) -> Tuple[float, Set[str], Set[str]]:
        """
        Compute skill matching score.
        
        Strategy:
        1. Find intersection of skills
        2. Score based on coverage of job requirements
        3. Weight by skill importance
        
        Returns:
            (skill_score, matched_skills, missing_skills)
        """
        # Find matching and missing skills
        matched = resume_skills & job_skills
        missing = job_skills - resume_skills
        
        # Calculate coverage
        if len(job_skills) == 0:
            skill_score = 0.5  # Neutral if no job skills found
        else:
            skill_score = len(matched) / len(job_skills)
        
        logger.debug(
            f"Skill score: {len(matched)}/{len(job_skills)} = {skill_score:.2%}"
        )
        
        return skill_score, matched, missing
    
    def score_multiple(self, 
                      resume_text: str,
                      resume_skills: Set[str],
                      jobs: List[Tuple[str, Set[str]]],
                      semantic_similarities: List[float] = None) -> List[ScoreBreakdown]:
        """
        Score resume against multiple job descriptions.
        Useful for comparing multiple opportunities.
        
        Args:
            resume_text: Resume text
            resume_skills: Resume skills
            jobs: List of (job_description, job_skills) tuples
            semantic_similarities: Optional list of pre-computed semantic scores
            
        Returns:
            List of ScoreBreakdown objects, sorted by final_score
        """
        results = []
        
        for i, (job_desc, job_skills) in enumerate(jobs):
            semantic_score = (semantic_similarities[i] 
                            if semantic_similarities and i < len(semantic_similarities)
                            else 0.0)
            
            score = self.score(
                resume_text, job_desc,
                resume_skills, job_skills,
                semantic_score
            )
            results.append(score)
        
        # Sort by final score descending
        results.sort(key=lambda x: x.final_score, reverse=True)
        
        logger.info(f"Scored {len(results)} jobs. Best match: {results[0].final_score:.2%}")
        
        return results
    
    def get_score_interpretation(self, score: float) -> Tuple[str, str]:
        """
        Interpret a score and provide guidance.
        
        Args:
            score: Final ATS score [0, 1]
            
        Returns:
            (label, interpretation) tuple
        """
        if score >= 0.9:
            return "Excellent Match", "This resume is an excellent fit for the job. High chance of ATS pass."
        elif score >= 0.75:
            return "Strong Match", "Good fit. Consider minor adjustments to highlight key skills."
        elif score >= 0.6:
            return "Good Match", "Decent fit. Emphasize relevant experience and add missing skills."
        elif score >= 0.45:
            return "Fair Match", "Some gaps. Consider gaining experience in required technologies."
        elif score >= 0.3:
            return "Weak Match", "Significant gaps. Substantial improvements needed."
        else:
            return "Poor Match", "Not well-suited. Consider retraining or applying for different roles."
    
    def generate_score_report(self, breakdown: ScoreBreakdown) -> str:
        """Generate a human-readable score report."""
        label, interpretation = self.get_score_interpretation(breakdown.final_score)
        
        report = f"""
╔════════════════════════════════════════════════════════════════╗
║                  ATS MATCHING REPORT                           ║
╚════════════════════════════════════════════════════════════════╝

📊 FINAL MATCH SCORE: {breakdown.final_score:.1%}
   Status: {label}
   
   {interpretation}

───────────────────────────────────────────────────────────────

SCORE BREAKDOWN:
  • Keyword Score:   {breakdown.keyword_score:.1%} (weight: {self.weights['keyword']:.0%})
  • Skill Score:     {breakdown.skill_score:.1%} (weight: {self.weights['skill']:.0%})
  • Semantic Score:  {breakdown.semantic_score:.1%} (weight: {self.weights['semantic']:.0%})

───────────────────────────────────────────────────────────────

MATCHED KEYWORDS: {len(breakdown.matched_keywords)}
  {', '.join(breakdown.matched_keywords[:10])}{'...' if len(breakdown.matched_keywords) > 10 else ''}

MISSING KEYWORDS: {len(breakdown.missing_keywords)}
  {', '.join(breakdown.missing_keywords[:10])}{'...' if len(breakdown.missing_keywords) > 10 else ''}

───────────────────────────────────────────────────────────────

MATCHED SKILLS: {len(breakdown.matched_skills)}
  {', '.join(sorted(breakdown.matched_skills)[:10])}{'...' if len(breakdown.matched_skills) > 10 else ''}

MISSING SKILLS: {len(breakdown.missing_skills)}
  {', '.join(sorted(breakdown.missing_skills)[:10])}{'...' if len(breakdown.missing_skills) > 10 else ''}

═══════════════════════════════════════════════════════════════════
"""
        return report


# Convenience function
def compute_ats_score(resume_text: str,
                     job_description: str,
                     resume_skills: Set[str],
                     job_skills: Set[str],
                     semantic_similarity: float = None) -> ScoreBreakdown:
    """
    Quick function to compute ATS score.
    
    Usage:
        score = compute_ats_score(resume, job_desc, resume_skills, job_skills)
        print(f"Match: {score.final_score:.1%}")
    """
    scorer = ATSScorer()
    return scorer.score(
        resume_text, job_description,
        resume_skills, job_skills,
        semantic_similarity
    )


if __name__ == "__main__":
    # Test the scorer
    resume_text = """
    Senior Software Developer with 5 years experience.
    Strong Python and JavaScript skills.
    Proficient with FastAPI, Django, React.
    Experience with PostgreSQL and Redis databases.
    AWS and Docker expertise.
    """
    
    job_description = """
    We're looking for a Senior Developer.
    Required: Python, JavaScript, React
    Nice to have: FastAPI, Docker, AWS, Kubernetes
    Years of experience: 5+
    """
    
    resume_skills = {'python', 'javascript', 'fastapi', 'django', 'react', 'postgresql', 'redis', 'aws', 'docker'}
    job_skills = {'python', 'javascript', 'react', 'fastapi', 'docker', 'aws', 'kubernetes'}
    
    scorer = ATSScorer()
    breakdown = scorer.score(
        resume_text, job_description,
        resume_skills, job_skills,
        semantic_similarity=0.75
    )
    
    print(scorer.generate_score_report(breakdown))
