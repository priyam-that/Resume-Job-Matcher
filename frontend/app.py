"""
Resume-Job Matcher Frontend
Streamlit Web UI

User uploads resume + job description → Gets match score + recommendations
"""

import sys
from pathlib import Path

# Ensure project root is in Python path for imports like `app.core.*`
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import requests
import json
from io import BytesIO
from app.core.parser import DocumentParser

# Page config
st.set_page_config(
    page_title="Resume-Job Matcher AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS styling
st.markdown("""
    <style>
    .main {
        padding: 0rem 1rem;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border: 2px solid #ddd;
    }
    .match-excellent { color: #00d084; font-weight: bold; font-size: 24px; }
    .match-strong { color: #0099ff; font-weight: bold; font-size: 24px; }
    .match-good { color: #ffa500; font-weight: bold; font-size: 24px; }
    .match-fair { color: #ff6b6b; font-weight: bold; font-size: 24px; }
    .match-poor { color: #cc0000; font-weight: bold; font-size: 24px; }
    </style>
""", unsafe_allow_html=True)

# API Base URL
API_URL = "http://localhost:8000/api/v1"
API_ROOT = "http://localhost:8000"


def get_score_color(score):
    """Get color based on score"""
    if score >= 0.9:
        return "🟢"
    elif score >= 0.75:
        return "🟢"
    elif score >= 0.6:
        return "🟡"
    elif score >= 0.45:
        return "🟠"
    else:
        return "🔴"


def get_score_label(score):
    """Get interpretation label"""
    if score >= 0.9:
        return "Excellent Match ✨"
    elif score >= 0.75:
        return "Strong Match ✓"
    elif score >= 0.6:
        return "Good Match"
    elif score >= 0.45:
        return "Fair Match"
    else:
        return "Poor Match"


def match_files(resume_upload, job_upload):
    """Send files to API for matching using real filename + mimetype."""
    try:
        files = {
            'resume': (resume_upload.name, resume_upload.getvalue(), resume_upload.type or 'application/octet-stream'),
            'job_description': (job_upload.name, job_upload.getvalue(), job_upload.type or 'application/octet-stream')
        }

        response = requests.post(f"{API_URL}/match", files=files, timeout=30)
        response.raise_for_status()
        return response.json()

    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to API. Make sure the server is running:\n`python -m uvicorn app.main:app --reload`")
        return None
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
        return None


def post_snapshot(endpoint: str, payload: dict):
    """Post JSON snapshot to simple endpoints for browser viewing."""
    try:
        requests.post(f"{API_ROOT}/{endpoint}", json=payload, timeout=10)
    except Exception:
        # Don't block UI on snapshot errors
        pass


def match_text(resume_text, job_text):
    """Send text to API for matching"""
    try:
        payload = {
            'resume_text': resume_text,
            'job_description_text': job_text
        }
        
        response = requests.post(f"{API_URL}/match/text", json=payload, timeout=30)
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to API. Make sure the server is running:\n`python -m uvicorn app.main:app --reload`")
        return None
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
        return None


# Header
st.title("🎯 Resume-Job Matcher AI")
st.write("### Match your resume to job descriptions and get AI-powered feedback")
st.write("---")

# Sidebar
with st.sidebar:
    st.header("ℹ️ About")
    st.write("""
    This tool analyzes your resume against job descriptions using AI:
    
    1. **Skill Extraction** - Finds technical skills
    2. **Keyword Matching** - Checks job requirements
    3. **Semantic Analysis** - Understands context
    4. **Fair Scoring** - Combines all signals
    5. **Recommendations** - Suggests improvements
    """)
    
    st.write("---")
    st.write("**Scoring Formula:**")
    st.write("40% Keywords + 30% Skills + 30% Semantic")
    st.write("---")
    
    if st.button("🔄 View API Docs"):
        st.write("Visit: http://localhost:8000/docs")

# Main content
col1, col2 = st.columns(2)

with col1:
    st.header("📄 Resume")
    
    # Option selector
    resume_mode = st.radio(
        "Input Method:",
        ["Upload File", "Paste Text"],
        key="resume_mode",
        horizontal=True
    )
    
    resume_file = None
    resume_text = None
    
    if resume_mode == "Upload File":
        resume_file = st.file_uploader("Upload Resume", type=["pdf", "docx", "txt"], key="resume_upload")
        if resume_file:
            st.success(f"✓ {resume_file.name} uploaded")
    else:
        resume_text = st.text_area(
            "Paste Resume Content:",
            height=300,
            placeholder="Paste your resume text here...",
            key="resume_text"
        )
        if resume_text:
            st.success(f"✓ {len(resume_text)} characters entered")

with col2:
    st.header("📋 Job Description")
    
    # Option selector
    job_mode = st.radio(
        "Input Method:",
        ["Upload File", "Paste Text"],
        key="job_mode",
        horizontal=True
    )
    
    job_file = None
    job_text = None
    
    if job_mode == "Upload File":
        job_file = st.file_uploader("Upload Job Description", type=["pdf", "docx", "txt"], key="job_upload")
        if job_file:
            st.success(f"✓ {job_file.name} uploaded")
    else:
        job_text = st.text_area(
            "Paste Job Description:",
            height=300,
            placeholder="Paste job description text here...",
            key="job_text"
        )
        if job_text:
            st.success(f"✓ {len(job_text)} characters entered")

st.write("---")

# Analysis button
if st.button("🚀 Analyze Match", use_container_width=True):
    # Check if both inputs are provided
    resume_provided = (resume_mode == "Upload File" and resume_file) or (resume_mode == "Paste Text" and resume_text)
    job_provided = (job_mode == "Upload File" and job_file) or (job_mode == "Paste Text" and job_text)
    
    if not resume_provided or not job_provided:
        st.error("Please provide both resume and job description")
    else:
        with st.spinner("🔍 Analyzing..."):
            # Build text snapshots for posting to /resume and /requirements
            resume_text_snapshot = None
            job_text_snapshot = None
            resume_filename = None
            resume_filetype = None
            job_filename = None
            job_filetype = None

            if resume_mode == "Upload File" and resume_file is not None:
                resume_filename = resume_file.name
                resume_filetype = "." + resume_file.name.split(".")[-1].lower()
                resume_text_snapshot = DocumentParser.extract_text(
                    BytesIO(resume_file.getvalue()), file_type=resume_filetype
                )
            else:
                resume_text_snapshot = resume_text or ""

            if job_mode == "Upload File" and job_file is not None:
                job_filename = job_file.name
                job_filetype = "." + job_file.name.split(".")[-1].lower()
                job_text_snapshot = DocumentParser.extract_text(
                    BytesIO(job_file.getvalue()), file_type=job_filetype
                )
            else:
                job_text_snapshot = job_text or ""

            # Post snapshots so they are viewable at /resume and /requirements
            post_snapshot("resume", {
                "text": resume_text_snapshot,
                "source": resume_mode,
                "filename": resume_filename,
                "file_type": resume_filetype,
            })
            post_snapshot("requirements", {
                "text": job_text_snapshot,
                "source": job_mode,
                "filename": job_filename,
                "file_type": job_filetype,
            })

            # Determine which API to call for analysis
            if resume_mode == "Upload File" and job_mode == "Upload File":
                # Both files - use file API (send real names/mime)
                result = match_files(resume_file, job_file)
            else:
                # At least one text input - use text API
                result = match_text(resume_text_snapshot, job_text_snapshot)
        
        if result and result.get('status') == 'success':
            score = result['score']
            breakdown = result['score_breakdown']
            
            # Score display
            st.write("---")
            st.write("## 📊 Match Score")
            
            # Main score
            col1, col2, col3 = st.columns([2, 1, 1])
            with col1:
                st.metric(
                    "Overall Match",
                    f"{score:.1%}",
                    delta=get_score_label(score)
                )
            
            with col2:
                st.metric("Keywords", f"{breakdown['keyword_score']:.1%}")
            
            with col3:
                st.metric("Skills", f"{breakdown['skill_score']:.1%}")
            
            # Score bar
            st.progress(score)
            
            # Score interpretation
            if score >= 0.9:
                st.success("🟢 **Excellent Match!** This resume is a great fit for the position.")
            elif score >= 0.75:
                st.success("🟢 **Strong Match!** You have most of the required skills.")
            elif score >= 0.6:
                st.info("🟡 **Good Match.** Consider addressing the gaps below.")
            elif score >= 0.45:
                st.warning("🟠 **Fair Match.** Significant improvements needed.")
            else:
                st.error("🔴 **Poor Match.** Major skill gaps to address.")
            
            # Skills section
            st.write("---")
            st.write("## ✅ Skills Analysis")
            
            col1, col2 = st.columns(2)
            
            with col1:
                matched_skills = result.get('matched_skills', [])
                st.success(f"**Matched Skills ({len(matched_skills)})**")
                if matched_skills:
                    skill_text = ", ".join(matched_skills[:15])
                    if len(matched_skills) > 15:
                        skill_text += f", +{len(matched_skills)-15} more"
                    st.write(skill_text)
                else:
                    st.write("None")
            
            with col2:
                missing_skills = result.get('missing_skills', [])
                st.error(f"**Missing Skills ({len(missing_skills)})**")
                if missing_skills:
                    skill_text = ", ".join(missing_skills[:15])
                    if len(missing_skills) > 15:
                        skill_text += f", +{len(missing_skills)-15} more"
                    st.write(skill_text)
                else:
                    st.write("None")
            
            # Recommendations
            recommendations = result.get('recommendations', [])
            if recommendations:
                st.write("---")
                st.write("## 💡 Recommendations")
                
                # Group by priority
                critical = [r for r in recommendations if r['priority'] == 'critical']
                high = [r for r in recommendations if r['priority'] == 'high']
                medium = [r for r in recommendations if r['priority'] == 'medium']
                
                # Show critical
                if critical:
                    st.write("### 🔴 Critical")
                    for rec in critical[:3]:
                        with st.expander(f"{rec['title']} → {rec['impact']}"):
                            st.write(rec['description'])
                            if rec.get('example'):
                                st.code(rec['example'])
                
                # Show high
                if high:
                    st.write("### 🟠 High Priority")
                    for rec in high[:3]:
                        with st.expander(f"{rec['title']} → {rec['impact']}"):
                            st.write(rec['description'])
                            if rec.get('example'):
                                st.code(rec['example'])
                
                # Show medium
                if medium:
                    st.write("### 🟡 Medium Priority")
                    for rec in medium[:2]:
                        with st.expander(f"{rec['title']} → {rec['impact']}"):
                            st.write(rec['description'])
                            if rec.get('example'):
                                st.code(rec['example'])
            
            # Export results
            st.write("---")
            st.write("## 📥 Export Results")
            
            results_json = json.dumps(result, indent=2)
            st.download_button(
                label="Download Full Results (JSON)",
                data=results_json,
                file_name="match_results.json",
                mime="application/json"
            )
        
        else:
            st.error("Analysis failed. Check the server is running.")

# Footer
st.write("---")
st.write("""
**🚀 How to use:**
1. Choose your input method (Upload File or Paste Text)
2. Provide your resume (PDF, DOCX, TXT, or paste text)
3. Provide the job description (any format)
4. Click "Analyze Match"
5. Review your score and recommendations
6. Update your resume based on feedback
7. Re-analyze to see improvement!

**Made with Python • FastAPI • Streamlit • AI/ML**
""")
