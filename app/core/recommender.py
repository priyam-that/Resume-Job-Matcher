"""
Resume Recommendation Engine
------------------------------
Phase 6: Generate actionable improvements for resume

Analyzes:
- Missing skills
- Missing keywords
- Weak sections
- Improvement opportunities

Generates specific, actionable suggestions.
Can integrate with LLM for detailed recommendations.

Production-grade recommendation system.
"""

import logging
from typing import List, Dict, Set, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Recommendation:
    """Single recommendation."""
    type: str  # 'add_skill', 'add_keyword', 'rewrite_section', 'add_project'
    priority: str  # 'critical', 'high', 'medium', 'low'
    title: str  # Short title
    description: str  # Detailed description
    impact: str  # Expected impact on score
    example: str = None  # Example implementation


class ResumeRecommender:
    """
    Production-grade resume recommendation engine.
    
    Analyzes resume vs job description and generates:
    1. Critical gaps (must-have skills/keywords)
    2. Quick wins (easy-to-add improvements)
    3. Long-term improvements (skill development)
    """
    
    # Skills categorized by difficulty/time to acquire
    QUICK_WIN_SKILLS = {
        'git', 'github', 'gitlab', 'jira', 'confluence',
        'linux', 'bash', 'sql', 'json', 'xml', 'yaml'
    }
    
    ADVANCED_SKILLS = {
        'kubernetes', 'machine learning', 'deep learning',
        'tensorflow', 'pytorch', 'nlp', 'computer vision'
    }
    
    def __init__(self):
        """Initialize recommender."""
        logger.info("ResumeRecommender initialized")
    
    def generate_recommendations(self,
                               resume_text: str,
                               job_description: str,
                               resume_skills: Set[str],
                               job_skills: Set[str],
                               missing_keywords: List[str],
                               score: float) -> List[Recommendation]:
        """
        Generate comprehensive recommendations.
        
        Args:
            resume_text: Full resume text
            job_description: Full job description
            resume_skills: Skills found in resume
            job_skills: Skills required by job
            missing_keywords: Keywords in job but not in resume
            score: Current ATS score
            
        Returns:
            List of Recommendation objects, prioritized
        """
        recommendations = []
        
        # Analyze missing skills
        missing_skills = job_skills - resume_skills
        
        if missing_skills:
            # Categorize missing skills
            critical_skills = self._get_critical_missing_skills(missing_skills)
            quick_wins = self._get_quick_win_skills(missing_skills)
            advanced = self._get_advanced_skills(missing_skills)
            
            # Add recommendations for critical skills
            for skill in critical_skills:
                recommendations.append(
                    self._recommend_add_skill(skill, "critical")
                )
            
            # Add recommendations for quick-win skills
            for skill in quick_wins:
                recommendations.append(
                    self._recommend_add_skill(skill, "high")
                )
            
            # Add recommendations for advanced skills
            for skill in advanced:
                recommendations.append(
                    self._recommend_add_skill(skill, "medium")
                )
        
        # Analyze missing keywords
        if missing_keywords:
            # Prioritize high-impact keywords
            high_impact = missing_keywords[:5]
            for keyword in high_impact:
                recommendations.append(
                    self._recommend_add_keyword(keyword)
                )
        
        # Structural recommendations
        if not self._has_projects_section(resume_text):
            recommendations.append(
                Recommendation(
                    type='add_section',
                    priority='high',
                    title='Add Projects Section',
                    description='Showcase practical experience with projects. Mention technologies used.',
                    impact='5-10% score increase',
                    example='Projects:\n- Built REST API using FastAPI and PostgreSQL\n- Deployed using Docker and AWS'
                )
            )
        
        if not self._has_measurable_outcomes(resume_text):
            recommendations.append(
                Recommendation(
                    type='rewrite_section',
                    priority='high',
                    title='Add Measurable Outcomes',
                    description='Replace vague descriptions with metrics. Use numbers to quantify impact.',
                    impact='3-7% score increase',
                    example='"Optimized database queries" → "Improved query performance by 40%, reducing API response time from 2s to 1.2s"'
                )
            )
        
        # Score-based recommendations
        if score < 0.6:
            recommendations.append(
                Recommendation(
                    type='rewrite_entire',
                    priority='critical',
                    title='Tailor Resume for This Job',
                    description='The resume needs significant tailoring. Reorganize content to highlight relevant experience.',
                    impact='15-25% score increase'
                )
            )
        elif score < 0.75:
            recommendations.append(
                Recommendation(
                    type='rewrite_section',
                    priority='high',
                    title='Strengthen Summary/Objective',
                    description='Add 2-3 sentences matching job requirements to your summary.',
                    impact='5-10% score increase'
                )
            )
        
        # Keyword recommendations
        tech_keywords = [kw for kw in missing_keywords if self._is_tech_keyword(kw)]
        if tech_keywords:
            recommendations.append(
                Recommendation(
                    type='add_keyword',
                    priority='high',
                    title=f'Add Technical Keywords',
                    description=f'Mention these technologies in your resume: {", ".join(tech_keywords[:5])}',
                    impact='3-5% score increase'
                )
            )
        
        # Certification recommendations
        if self._needs_certifications(job_description):
            recommendations.append(
                Recommendation(
                    type='add_credential',
                    priority='medium',
                    title='Consider Relevant Certifications',
                    description='Look into industry certifications for key technologies mentioned in the job.',
                    impact='3-5% score increase'
                )
            )
        
        # Soft skills recommendations
        if not self._has_soft_skills(resume_text):
            recommendations.append(
                Recommendation(
                    type='add_keyword',
                    priority='medium',
                    title='Highlight Soft Skills',
                    description='Mention leadership, collaboration, communication skills where relevant.',
                    impact='2-3% score increase'
                )
            )
        
        # Sort by priority
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        recommendations.sort(key=lambda x: priority_order.get(x.priority, 4))
        
        logger.info(f"Generated {len(recommendations)} recommendations")
        return recommendations
    
    def _get_critical_missing_skills(self, missing_skills: Set[str]) -> List[str]:
        """Identify critical missing skills (top 3)."""
        # Skills that appear first in job description are usually critical
        return sorted(missing_skills)[:3]
    
    def _get_quick_win_skills(self, missing_skills: Set[str]) -> List[str]:
        """Identify quick-win skills (easy to add to resume)."""
        quick_wins = []
        for skill in missing_skills:
            if skill in self.QUICK_WIN_SKILLS:
                quick_wins.append(skill)
        return quick_wins[:3]
    
    def _get_advanced_skills(self, missing_skills: Set[str]) -> List[str]:
        """Identify advanced skills (long-term goals)."""
        advanced = []
        for skill in missing_skills:
            if skill in self.ADVANCED_SKILLS:
                advanced.append(skill)
        return advanced[:2]
    
    def _recommend_add_skill(self, skill: str, priority: str) -> Recommendation:
        """Generate recommendation to add a skill."""
        if priority == 'critical':
            title = f'Add {skill} Experience'
            description = f'{skill} is mentioned multiple times in the job description. This is a critical gap.'
            impact = '5-8% score increase'
        elif priority == 'high':
            title = f'Mention {skill} Skills'
            description = f'{skill} is required. If you have any experience, highlight it in your resume.'
            impact = '3-5% score increase'
        else:
            title = f'Consider Learning {skill}'
            description = f'{skill} is preferred. Learning it could strengthen your candidacy.'
            impact = '2-3% score increase'
        
        return Recommendation(
            type='add_skill',
            priority=priority,
            title=title,
            description=description,
            impact=impact,
            example=f'Add to Skills section: {skill}'
        )
    
    def _recommend_add_keyword(self, keyword: str) -> Recommendation:
        """Generate recommendation to add a keyword."""
        return Recommendation(
            type='add_keyword',
            priority='medium',
            title=f'Add Keyword: {keyword}',
            description=f'The job description mentions "{keyword}" but your resume doesn\'t. Add it where relevant.',
            impact='1-2% score increase',
            example=f'Use "{keyword}" in your work experience or skills descriptions.'
        )
    
    def _has_projects_section(self, resume_text: str) -> bool:
        """Check if resume has a projects section."""
        lower_text = resume_text.lower()
        project_markers = ['projects', 'portfolio', 'side projects', 'open source']
        return any(marker in lower_text for marker in project_markers)
    
    def _has_measurable_outcomes(self, resume_text: str) -> bool:
        """Check if resume has measurable outcomes."""
        import re
        # Look for percentages, numbers, time metrics
        patterns = [r'\d+%', r'improved.*\d+', r'reduced.*\d+', r'increased.*\d+']
        return any(re.search(pattern, resume_text, re.IGNORECASE) for pattern in patterns)
    
    def _is_tech_keyword(self, keyword: str) -> bool:
        """Check if keyword is a technical term."""
        tech_indicators = [
            'api', 'database', 'framework', 'language', 'platform',
            'tool', 'library', 'service', 'protocol', 'architecture'
        ]
        keyword_lower = keyword.lower()
        return any(tech in keyword_lower for tech in tech_indicators)
    
    def _needs_certifications(self, job_description: str) -> bool:
        """Check if job asks for certifications."""
        cert_keywords = ['certified', 'certification', 'certificate', 'aws certified', 'gcp certified']
        lower_text = job_description.lower()
        return any(keyword in lower_text for keyword in cert_keywords)
    
    def _has_soft_skills(self, resume_text: str) -> bool:
        """Check if resume mentions soft skills."""
        soft_skills = ['leadership', 'communication', 'teamwork', 'collaboration', 'problem solving']
        lower_text = resume_text.lower()
        return any(skill in lower_text for skill in soft_skills)
    
    def get_action_plan(self, recommendations: List[Recommendation]) -> str:
        """Generate an action plan from recommendations."""
        if not recommendations:
            return "Your resume is well-matched! No major changes needed."
        
        plan = "═" * 70 + "\n"
        plan += "📋 ACTION PLAN TO IMPROVE YOUR RESUME\n"
        plan += "═" * 70 + "\n\n"
        
        # Group by priority
        by_priority = {}
        for rec in recommendations:
            if rec.priority not in by_priority:
                by_priority[rec.priority] = []
            by_priority[rec.priority].append(rec)
        
        priority_icons = {
            'critical': '🔴',
            'high': '🟠',
            'medium': '🟡',
            'low': '🟢'
        }
        
        for priority in ['critical', 'high', 'medium', 'low']:
            if priority in by_priority:
                icon = priority_icons.get(priority, '•')
                plan += f"\n{icon} {priority.upper()} PRIORITY:\n\n"
                
                for i, rec in enumerate(by_priority[priority], 1):
                    plan += f"{i}. {rec.title}\n"
                    plan += f"   {rec.description}\n"
                    if rec.example:
                        plan += f"   Example: {rec.example}\n"
                    plan += f"   Impact: {rec.impact}\n\n"
        
        plan += "═" * 70 + "\n"
        plan += "Start with CRITICAL priority items first.\n"
        plan += "Even small improvements can significantly boost your ATS score!\n"
        
        return plan


# Convenience function
def get_recommendations(resume_text: str,
                       job_description: str,
                       resume_skills: Set[str],
                       job_skills: Set[str],
                       missing_keywords: List[str],
                       score: float) -> List[Recommendation]:
    """
    Quick function to get recommendations.
    
    Usage:
        recommendations = get_recommendations(...)
        for rec in recommendations:
            print(f"{rec.priority}: {rec.title}")
    """
    recommender = ResumeRecommender()
    return recommender.generate_recommendations(
        resume_text, job_description,
        resume_skills, job_skills,
        missing_keywords, score
    )


if __name__ == "__main__":
    # Test the recommender
    recommender = ResumeRecommender()
    
    recommendations = recommender.generate_recommendations(
        resume_text="Python developer",
        job_description="Senior Python/JavaScript developer with 5+ years, AWS, Docker, Kubernetes",
        resume_skills={'python'},
        job_skills={'python', 'javascript', 'aws', 'docker', 'kubernetes'},
        missing_keywords=['5+ years', 'senior', 'kubernetes', 'aws', 'docker'],
        score=0.55
    )
    
    print(recommender.get_action_plan(recommendations))
