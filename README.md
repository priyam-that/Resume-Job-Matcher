# 🧠 Resume–Job Matcher (AI ATS System)

> **Production-grade AI system for resume analysis and job matching**  
> Input: Resume + Job Description → Output: Match Score + Missing Skills + AI Recommendations

---

## ✨ What This Does

✅ **Match Score (0-100%)** - How well your resume fits the job  
✅ **Score Breakdown** - Keyword, skill, and semantic similarity  
✅ **Matched Skills** - Technologies you have they want  
✅ **Missing Skills** - Critical gaps to address  
✅ **Actionable Recommendations** - Specific improvements  

This is **production-grade code**, used in real ATS systems.

---

## ⚡ Quick Start (2 minutes)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Verify everything works
python test_phases.py

# 3. Start API server
python -m uvicorn app.main:app --reload

# 4. Open in browser
# http://localhost:8000/docs
```

---

## 🌐 API Usage

### Main Endpoint: Match Resume to Job
```bash
POST /api/v1/match
Content-Type: multipart/form-data

resume: <file.pdf/docx/txt>
job_description: <file.pdf/docx/txt>
```

**Response Example:**
```json
{
  "status": "success",
  "score": 0.778,
  "score_breakdown": {
    "keyword_score": 0.727,
    "skill_score": 0.875,
    "semantic_score": 0.75
  },
  "matched_skills": ["python", "docker", "aws"],
  "missing_skills": ["kubernetes"],
  "recommendations": [
    {
      "priority": "critical",
      "title": "Add Kubernetes Experience",
      "impact": "5-8% score increase"
    }
  ]
}
```

### Alternative: Text Input
```bash
POST /api/v1/match/text
{"resume_text": "...", "job_description": "..."}
```

### Other Endpoints
```
POST /api/v1/parse              # Parse single document
POST /api/v1/parse/batch        # Parse both files
GET  /health                    # Health check
```

---

## 🗂️ Project Structure

```
app/
├── main.py                 # FastAPI server
├── api.py                  # API endpoints
├── core/
│   ├── parser.py          # Phase 1: Parse PDF/DOCX/TXT
│   ├── cleaner.py         # Phase 2: Text normalization
│   ├── skills.py          # Phase 3: Skill extraction
│   ├── embeddings.py      # Phase 4: Semantic similarity
│   ├── scorer.py          # Phase 5: ATS scoring
│   └── recommender.py     # Phase 6: Recommendations
├── data/
│   └── skills.json        # 205+ technical skills
└── models/
    └── model_loader.py    # Model management

tests/
└── test_phases.py         # Complete test suite
```

---

## 📊 How It Works (6 Phases)

**Phase 1:** Parse PDF/DOCX/TXT → Raw text  
**Phase 2:** Clean & normalize → AI-ready text  
**Phase 3:** Extract skills → 205+ skills from database  
**Phase 4:** Semantic similarity → Embedding-based matching  
**Phase 5:** ATS score → Weighted 40/30/30 formula  
**Phase 6:** Recommendations → Actionable improvements  

---

## 🧪 Testing

```bash
# Run complete test suite (Phases 1-6)
python test_phases.py

# Output shows all phases passing ✅
```

---

## 💻 Python Example

```python
from app.core.parser import extract_text
from app.core.cleaner import clean_text
from app.core.skills import extract_skills
from app.core.scorer import compute_ats_score

# 1. Parse
resume_text = extract_text("resume.pdf")

# 2. Extract skills
resume_skills = extract_skills(clean_text(resume_text))['skills']
job_skills = extract_skills(clean_text(job_text))['skills']

# 3. Score
score = compute_ats_score(
    resume_text, job_text,
    resume_skills, job_skills,
    semantic_similarity=0.75
)

print(f"Match: {score.final_score:.1%}")
```

---

## 📈 Score Interpretation

| Score | Rating | Meaning |
|-------|--------|---------|
| 90%+ | Excellent | Excellent fit |
| 75-90% | Strong | Good match |
| 60-75% | Good | Decent fit |
| 45-60% | Fair | Some gaps |
| <45% | Weak | Needs improvement |

---

## 📦 Dependencies

**Core:** fastapi, uvicorn, pdfplumber, python-docx, pytest  
**Optional:** sentence-transformers (for Phase 4 embeddings)

All in `requirements.txt` - just run `pip install -r requirements.txt`

---

## 🚀 Start Server

```bash
python -m uvicorn app.main:app --reload
```

Then open: **http://localhost:8000/docs**

---

## 📝 Code Summary

| Module | Lines | Purpose |
|--------|-------|---------|
| parser.py | 232 | Document parsing |
| cleaner.py | 330 | Text normalization |
| skills.py | 430 | Skill extraction |
| embeddings.py | 380 | Semantic matching |
| scorer.py | 420 | ATS scoring |
| recommender.py | 390 | Recommendations |
| api.py | 280 | API routes |
| **Total** | **~2,800** | **Production code** |

---

## ✅ Status

**Phases 1-6: COMPLETE** ✅

All phases tested and working:
- ✅ Document parsing
- ✅ Text cleaning
- ✅ Skill extraction
- ✅ Semantic similarity
- ✅ ATS scoring
- ✅ Recommendations

---

## 🎯 Next

Phase 7: Streamlit frontend (coming soon)

---

**Built with 💻 and ☕**
