from flask import Flask, request, jsonify
from flask_cors import CORS
from pypdf import PdfReader
import re
import io

app = Flask(__name__)
CORS(app)

SKILLS = [
    "python", "java", "c", "c++", "javascript", "html", "css",
    "react", "node.js", "flask", "django", "sql", "mysql",
    "mongodb", "machine learning", "deep learning", "artificial intelligence",
    "data analysis", "data visualization", "excel", "power bi",
    "tableau", "git", "github", "cloud computing", "aws",
    "communication", "leadership", "problem solving", "teamwork",
    "project management", "networking", "cybersecurity",
    "operating systems", "data structures", "algorithms",
    "tensorflow", "pandas", "numpy", "scikit-learn",
    "bootstrap", "php", "azure", "docker"
]


def extract_resume_text(pdf_file):
    reader = PdfReader(io.BytesIO(pdf_file))
    text = ""

    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"

    return text


def find_skills(text):
    text = text.lower()
    found = []

    for skill in SKILLS:
        pattern = r"(?<!\w)" + re.escape(skill.lower()) + r"(?!\w)"

        if re.search(pattern, text):
            found.append(skill)

    return found


def calculate_ats_score(resume_text, job_description):
    resume_lower = resume_text.lower()
    jd_lower = job_description.lower()

    jd_skills = find_skills(jd_lower)
    resume_skills = find_skills(resume_lower)

    if jd_skills:
        keyword_score = (
            len(set(jd_skills) & set(resume_skills))
            / len(set(jd_skills))
        ) * 50
    else:
        keyword_score = 25

    sections = [
        "education", "experience", "skills",
        "projects", "certifications"
    ]

    section_score = (
        sum(1 for section in sections if section in resume_lower)
        / len(sections)
    ) * 30

    word_count = len(resume_text.split())

    if word_count >= 300:
        length_score = 20
    elif word_count >= 150:
        length_score = 15
    elif word_count >= 75:
        length_score = 10
    else:
        length_score = 5

    ats_score = round(keyword_score + section_score + length_score)

    return min(ats_score, 100)


def calculate_match_score(resume_skills, jd_skills):
    if not jd_skills:
        return 0

    matched = set(resume_skills) & set(jd_skills)

    return round((len(matched) / len(set(jd_skills))) * 100)


def generate_suggestions(resume_text, missing_skills):
    suggestions = []
    resume_lower = resume_text.lower()

    if len(resume_text.split()) < 150:
        suggestions.append(
            "Your resume appears short. Add more details about "
            "projects, education and achievements."
        )

    if "projects" not in resume_lower:
        suggestions.append(
            "Add a Projects section describing academic or personal projects."
        )

    if "experience" not in resume_lower:
        suggestions.append(
            "Add internship, volunteering or practical experience if applicable."
        )

    if "certifications" not in resume_lower:
        suggestions.append(
            "Include relevant courses or certifications you have completed."
        )

    if missing_skills:
        suggestions.append(
            "Consider learning these job-related skills: "
            + ", ".join(missing_skills[:8])
        )

    if not suggestions:
        suggestions.append(
            "Your resume looks well structured. Keep achievements specific "
            "and tailor your resume to each job."
        )

    return suggestions


def recommend_roles(skills):
    skill_set = set(skills)
    roles = []

    if {"python", "machine learning"} & skill_set:
        roles.append("Machine Learning Engineer")

    if {"python", "data analysis", "sql"} & skill_set:
        roles.append("Data Analyst")

    if {"html", "css", "javascript"} <= skill_set:
        roles.append("Frontend Developer")

    if {"java", "sql"} & skill_set:
        roles.append("Software Developer")

    if {"react", "javascript"} & skill_set:
        roles.append("Web Developer")

    if {"networking", "cybersecurity"} & skill_set:
        roles.append("Cybersecurity Analyst")

    if not roles:
        roles = ["Entry-Level Software Developer", "IT Support Associate"]

    return roles[:5]


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "CareerLens AI Backend is running!",
        "status": "success"
    })


@app.route("/api/analyze", methods=["POST"])
def analyze_resume():

    if "resume" not in request.files:
        return jsonify({"error": "Please upload a resume PDF."}), 400

    resume_file = request.files["resume"]
    job_description = request.form.get("job_description", "").strip()

    if not resume_file.filename:
        return jsonify({"error": "No resume file selected."}), 400

    if not resume_file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Please upload a PDF file."}), 400

    if not job_description:
        return jsonify({"error": "Please enter a job description."}), 400

    try:
        resume_bytes = resume_file.read()
        resume_text = extract_resume_text(resume_bytes)

        if not resume_text.strip():
            return jsonify({
                "error": "Could not extract text from this PDF. "
                         "Please upload a text-based PDF resume."
            }), 400

        resume_skills = find_skills(resume_text)
        jd_skills = find_skills(job_description)

        matched_skills = sorted(
            set(resume_skills) & set(jd_skills)
        )

        missing_skills = sorted(
            set(jd_skills) - set(resume_skills)
        )

        ats_score = calculate_ats_score(
            resume_text, job_description
        )

        match_score = calculate_match_score(
            resume_skills, jd_skills
        )

        suggestions = generate_suggestions(
            resume_text, missing_skills
        )

        roles = recommend_roles(resume_skills)

        result = {
            "status": "success",
            "ats_score": ats_score,
            "match_score": match_score,
            "resume_skills": resume_skills,
            "job_skills": jd_skills,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "suggestions": suggestions,
            "recommended_roles": roles,
            "resume_word_count": len(resume_text.split()),
            "resume_text": resume_text[:5000]
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({
            "error": "An error occurred while analyzing the resume.",
            "details": str(e)
        }), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)