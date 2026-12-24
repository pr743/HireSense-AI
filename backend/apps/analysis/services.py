import logging
import re
from io import BytesIO

import pymupdf  # type: ignore
from docx import Document  # type: ignore
from docx.table import Table  # type: ignore
from docx.text.paragraph import Paragraph  # type: ignore


logger = logging.getLogger(__name__)




def extract_text_from_pdf(file_content):
    """Extract readable text from PDF bytes."""

    if not isinstance(file_content, bytes) or not file_content:
        raise ValueError("PDF file content is empty or invalid.")

    extracted_text = []

    try:
        with pymupdf.open(
            stream=file_content,
            filetype="pdf"
        ) as pdf_document:

            if pdf_document.is_encrypted:
                raise ValueError(
                    "Password-protected PDF files are not supported."
                )

            if pdf_document.page_count == 0:
                raise ValueError("PDF contains no pages.")

            for page in pdf_document:
                page_text = page.get_text("text")

                if page_text:
                    extracted_text.append(page_text)

    except ValueError:
        raise

    except Exception as exc:
        logger.exception("PDF text extraction failed.")

        raise ValueError(
            "Unable to read the uploaded PDF file."
        ) from exc

    result = "\n".join(extracted_text).strip()

    if not result:
        raise ValueError(
            "No readable text was found in the PDF. "
            "Scanned PDFs require OCR processing."
        )

    return result


def extract_text_from_docx(file_content):
    """Extract paragraphs and tables from DOCX bytes."""

    if not isinstance(file_content, bytes) or not file_content:
        raise ValueError("DOCX file content is empty or invalid.")

    extracted_text = []

    try:
        document = Document(BytesIO(file_content))

        for element in document.iter_inner_content():

            if isinstance(element, Paragraph):
                text = element.text.strip()

                if text:
                    extracted_text.append(text)

            elif isinstance(element, Table):

                for row in element.rows:

                    row_text = [
                        cell.text.strip().replace("\n", " ")
                        for cell in row.cells
                    ]

                    row_text = [
                        text for text in row_text if text
                    ]

                    if row_text:
                        extracted_text.append(" | ".join(row_text))

    except Exception as exc:
        logger.exception("DOCX text extraction failed.")

        raise ValueError(
            "Unable to read the uploaded DOCX file."
        ) from exc

    result = "\n".join(extracted_text).strip()

    if not result:
        raise ValueError(
            "No readable text was found in the DOCX file."
        )

    return result


def extract_resume_text(file_content, file_type):
    """Select the extraction method using the file extension."""

    if not isinstance(file_type, str):
        raise ValueError("Invalid resume file format.")

    extension = file_type.lower().lstrip(".")

    if extension == "pdf":
        return extract_text_from_pdf(file_content)

    if extension == "docx":
        return extract_text_from_docx(file_content)

    raise ValueError("Unsupported resume file format.")




SECTION_HEADINGS = {
    "PROFESSIONAL SUMMARY": "SUMMARY",
    "CAREER SUMMARY": "SUMMARY",
    "PROFILE SUMMARY": "SUMMARY",
    "SUMMARY": "SUMMARY",
    "PROFILE": "SUMMARY",
    "OBJECTIVE": "SUMMARY",
    "CAREER OBJECTIVE": "SUMMARY",

    "TECHNICAL SKILLS": "SKILLS",
    "CORE SKILLS": "SKILLS",
    "KEY SKILLS": "SKILLS",
    "SKILLS": "SKILLS",
    "TECHNOLOGIES": "SKILLS",
    "TECHNICAL EXPERTISE": "SKILLS",

    "WORK EXPERIENCE": "EXPERIENCE",
    "PROFESSIONAL EXPERIENCE": "EXPERIENCE",
    "EMPLOYMENT HISTORY": "EXPERIENCE",
    "WORK HISTORY": "EXPERIENCE",
    "EXPERIENCE": "EXPERIENCE",
    "INTERNSHIP EXPERIENCE": "EXPERIENCE",
    "INTERNSHIPS": "EXPERIENCE",

    "PROJECTS": "PROJECTS",
    "ACADEMIC PROJECTS": "PROJECTS",
    "PERSONAL PROJECTS": "PROJECTS",
    "KEY PROJECTS": "PROJECTS",
    "PROJECT EXPERIENCE": "PROJECTS",

    "EDUCATION": "EDUCATION",
    "ACADEMIC QUALIFICATIONS": "EDUCATION",
    "EDUCATIONAL QUALIFICATIONS": "EDUCATION",
    "ACADEMIC BACKGROUND": "EDUCATION",

    "CERTIFICATIONS": "CERTIFICATIONS",
    "CERTIFICATES": "CERTIFICATIONS",
    "LICENSES AND CERTIFICATIONS": "CERTIFICATIONS",

    "ADDITIONAL INFORMATION": "ADDITIONAL",
    "ACHIEVEMENTS": "ADDITIONAL",
    "AWARDS": "ADDITIONAL",
    "LANGUAGES": "ADDITIONAL",
    "INTERESTS": "ADDITIONAL",
    "HOBBIES": "ADDITIONAL",
}


def normalize_heading(line):
    """Normalize a potential resume section heading."""

    return re.sub(
        r"[^A-Z0-9 ]",
        "",
        line.upper()
    ).strip()


def get_section_heading(line):
    """Return the normalized section name when a heading is recognized."""

    heading = normalize_heading(line)

    return SECTION_HEADINGS.get(heading)



SKILL_LIST = [
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "C",
    "C++",
    "C#",
    "PHP",
    "Ruby",
    "Go",
    "Rust",
    "Django",
    "Django REST Framework",
    "Flask",
    "FastAPI",
    "Spring Boot",
    "HTML",
    "CSS",
    "React",
    "Next.js",
    "Node.js",
    "Express.js",
    "Angular",
    "Vue.js",
    "SQL",
    "PostgreSQL",
    "MySQL",
    "SQLite",
    "MongoDB",
    "Redis",
    "Firebase",
    "Git",
    "GitHub",
    "GitLab",
    "Docker",
    "Kubernetes",
    "AWS",
    "Azure",
    "Google Cloud",
    "Machine Learning",
    "Deep Learning",
    "Artificial Intelligence",
    "Data Science",
    "Data Analysis",
    "Data Structures",
    "Algorithms",
    "REST APIs",
    "GraphQL",
    "Microservices",
    "Pandas",
    "NumPy",
    "Matplotlib",
    "Seaborn",
    "TensorFlow",
    "PyTorch",
    "Scikit-learn",
    "Linux",
    "Bootstrap",
    "Tailwind CSS",
    "Postman",
    "Jenkins",
    "CI/CD",
    "Agile",
    "Scrum",
    "Unit Testing",
    "Pytest",
    "Jest",
    "Power BI",
    "Tableau",
    "Excel",
]


def extract_skills(resume_text):
    """Extract recognized technical skills using boundary-aware matching."""

    if not isinstance(resume_text, str) or not resume_text.strip():
        return []

    extracted_skills = []

    for skill in SKILL_LIST:

        pattern = (
            r"(?<!\w)"
            + re.escape(skill)
            + r"(?!\w)"
        )

        if re.search(pattern, resume_text, re.IGNORECASE):
            extracted_skills.append(skill)

    return extracted_skills




EDUCATION_KEYWORDS = [
    "BCA",
    "MCA",
    "B.Tech",
    "M.Tech",
    "B.E.",
    "M.E.",
    "Bachelor",
    "Master",
    "PhD",
    "Diploma",
    "Higher Secondary",
    "Secondary School",
    "Associate Degree",
    "B.Sc",
    "M.Sc",
    "B.Com",
    "M.Com",
    "MBA",
    "BBA",
    "B.A.",
    "M.A.",
    "B.Arch",
    "M.Arch",
    "LLB",
    "LLM",
    "MBBS",
    "M.Pharm",
]


def extract_education(resume_text):
    """Extract education-related lines, prioritizing the education section."""

    if not isinstance(resume_text, str) or not resume_text.strip():
        return []

    extracted_education = []
    seen = set()

    current_section = None

    for line in resume_text.splitlines():

        line = line.strip()

        if not line:
            continue

        heading = get_section_heading(line)

        if heading:
            current_section = heading
            continue

        if current_section != "EDUCATION":
            continue

        for keyword in EDUCATION_KEYWORDS:

            pattern = (
                r"(?<!\w)"
                + re.escape(keyword)
                + r"(?!\w)"
            )

            if re.search(pattern, line, re.IGNORECASE):

                normalized = line.casefold()

                if normalized not in seen:
                    seen.add(normalized)
                    extracted_education.append(line)

                break

    return extracted_education




def extract_experience(resume_text):
    """Extract lines from recognized work-experience sections."""

    if not isinstance(resume_text, str) or not resume_text.strip():
        return []

    extracted_experience = []
    inside_experience_section = False

    for line in resume_text.splitlines():

        line = line.strip()

        if not line:
            continue

        heading = get_section_heading(line)

        if heading == "EXPERIENCE":
            inside_experience_section = True
            continue

        if heading:
            inside_experience_section = False
            continue

        if inside_experience_section:
            extracted_experience.append(line)

    return extracted_experience



def calculate_quality_score(
    resume_text,
    extracted_skills,
    extracted_education,
    extracted_experience
):
    """
    Calculate resume completeness using a transparent 100-point system.

    This score measures resume structure and completeness.
    It does not measure candidate suitability for a specific job.
    """

    if not isinstance(resume_text, str) or not resume_text.strip():
        return 0

    score = 0
    text = resume_text.lower()

   

    has_email = bool(
        re.search(
            r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
            resume_text,
            re.IGNORECASE
        )
    )

    has_phone = bool(
        re.search(
            r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)",
            resume_text
        )
    )

    if has_email:
        score += 5

    if has_phone:
        score += 5

    

    has_summary = any(
        heading == "SUMMARY"
        for heading in (
            get_section_heading(line)
            for line in resume_text.splitlines()
        )
    )

    if has_summary:
        score += 10

   

    skill_count = len(set(extracted_skills or []))

    if skill_count >= 10:
        score += 15
    elif skill_count >= 7:
        score += 12
    elif skill_count >= 5:
        score += 9
    elif skill_count >= 3:
        score += 6
    elif skill_count > 0:
        score += 3

   

    if extracted_education:
        score += 15

 

    meaningful_experience = [
        line.strip()
        for line in (extracted_experience or [])
        if len(line.strip()) >= 20
        and not re.fullmatch(
            r"[\d\s./–—-]+",
            line.strip()
        )
    ]

    if len(meaningful_experience) >= 4:
        score += 20
    elif len(meaningful_experience) >= 2:
        score += 15
    elif meaningful_experience:
        score += 10

   

    has_projects = any(
        get_section_heading(line) == "PROJECTS"
        for line in resume_text.splitlines()
    )

    if has_projects:
        score += 10

   

    achievement_pattern = (
        r"\b\d+\s*(%|percent|users|projects|"
        r"clients|employees|hours|days|months|years|"
        r"requests|records|transactions)\b"
    )

    if re.search(achievement_pattern, text):
        score += 10

   

    word_count = len(resume_text.split())

    if 150 <= word_count <= 1500:
        score += 10
    elif 80 <= word_count <= 2000:
        score += 5

    return min(score, 100)



def generate_improvement_suggestions(
    resume_text,
    extracted_skills,
    extracted_education,
    extracted_experience
):
    """Generate rule-based suggestions based on resume completeness."""

    if not isinstance(resume_text, str) or not resume_text.strip():
        return ["Unable to analyze the resume text."]

    suggestions = []

   

    has_email = bool(
        re.search(
            r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
            resume_text,
            re.IGNORECASE
        )
    )

    has_phone = bool(
        re.search(
            r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)",
            resume_text
        )
    )

    if not has_email:
        suggestions.append(
            "Add a professional email address to your contact information."
        )

    if not has_phone:
        suggestions.append(
            "Include a reachable phone number in your resume."
        )

  

    has_summary = any(
        get_section_heading(line) == "SUMMARY"
        for line in resume_text.splitlines()
    )

    if not has_summary:
        suggestions.append(
            "Add a professional summary highlighting your "
            "experience, skills, and career goals."
        )

   

    if len(extracted_skills or []) < 5:
        suggestions.append(
            "Include more relevant technical skills that demonstrate "
            "your knowledge and capabilities."
        )

   

    if not extracted_education:
        suggestions.append(
            "Add an education section with your qualifications, "
            "degree, institution, and graduation year."
        )

    

    if not extracted_experience:
        suggestions.append(
            "Add relevant work experience, internships, or practical training."
        )
    else:
        meaningful_experience = [
            line for line in extracted_experience
            if len(line.strip()) >= 20
        ]

        if len(meaningful_experience) < 2:
            suggestions.append(
                "Expand your experience section with more details "
                "about your responsibilities and contributions."
            )

    

    has_projects = any(
        get_section_heading(line) == "PROJECTS"
        for line in resume_text.splitlines()
    )

    if not has_projects:
        suggestions.append(
            "Include practical or academic projects to demonstrate "
            "your technical abilities."
        )

   

    achievement_pattern = (
        r"\b\d+\s*(%|percent|users|projects|"
        r"clients|employees|hours|days|months|years|"
        r"requests|records|transactions)\b"
    )

    if not re.search(achievement_pattern, resume_text, re.IGNORECASE):
        suggestions.append(
            "Add measurable achievements, such as performance "
            "improvements, project results, or completed tasks."
        )

    

    word_count = len(resume_text.split())

    if word_count < 150:
        suggestions.append(
            "Expand your resume with relevant details about "
            "your skills, projects, education, and experience."
        )
    elif word_count > 1500:
        suggestions.append(
            "Consider making your resume more concise by removing "
            "repetitive or less relevant information."
        )

    if not suggestions:
        suggestions.append(
            "Your resume covers the main sections. Continue improving "
            "it with measurable achievements and job-specific skills."
        )

    return suggestions
