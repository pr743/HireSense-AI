
import re
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

from django.db import transaction # type: ignore

from .models import JobMatch


SKILL_ALIASES = {
    "drf": "django rest framework",
    "django rest framework": "django rest framework",
    "postgres": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "node": "node.js",
    "nodejs": "node.js",
    "reactjs": "react",
    "react.js": "react",
    "vue.js": "vue",
    "ml": "machine learning",
    "ai": "artificial intelligence",
    "rest api": "rest apis",
    "restful api": "rest apis",
}

EXPERIENCE_LEVELS = {
    "ENTRY": 1,
    "JUNIOR": 2,
    "MID": 3,
    "SENIOR": 4,
    "LEAD": 5,
}

EXPERIENCE_YEARS = {
    1: Decimal("0"),
    2: Decimal("1"),
    3: Decimal("2"),
    4: Decimal("5"),
    5: Decimal("8"),
}

EDUCATION_LEVELS = {
    "diploma": 1,
    "associate": 2,
    "bachelor": 3,
    "b.tech": 3,
    "b.e": 3,
    "b.sc": 3,
    "master": 4,
    "m.tech": 4,
    "m.e": 4,
    "m.sc": 4,
    "phd": 5,
    "doctorate": 5,
}

FIELD_ALIASES = {
    "computer science": [
        "computer science and engineering",
        "computer science",
        "cse",
    ],
    "information technology": [
        "information technology",
        "it",
    ],
    "software engineering": [
        "software engineering",
        "software development",
    ],
    "electronics": [
        "electronics and communication",
        "electronics",
        "ece",
    ],
}


def to_decimal(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Invalid numerical score.")

    if not result.is_finite():
        raise ValueError("Score must be a finite number.")

    return result


def round_score(value):
    return to_decimal(value).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def validate_score(score, name="Score"):
    score = to_decimal(score)

    if not Decimal("0") <= score <= Decimal("100"):
        raise ValueError(
            f"{name} must be between 0 and 100."
        )

    return score


def normalize_skill(skill):
    if not isinstance(skill, str):
        return ""

    normalized = " ".join(
        skill.strip().casefold().split()
    )

    return SKILL_ALIASES.get(
        normalized,
        normalized,
    )


def prepare_skills(skills):
    if not isinstance(skills, list):
        raise ValueError(
            "Skills must be provided as a list."
        )

    result = {}

    for skill in skills:
        if not isinstance(skill, str) or not skill.strip():
            continue

        normalized = normalize_skill(skill)

        if normalized:
            result.setdefault(
                normalized,
                skill.strip(),
            )

    return result


def calculate_skill_match(
    candidate_skills,
    required_skills,
    optional_skills,
):
    candidate_map = prepare_skills(candidate_skills)
    required_map = prepare_skills(required_skills)
    optional_map = prepare_skills(optional_skills)

    if not required_map and not optional_map:
        raise ValueError(
            "The job has no required or optional skills. "
            "Skill matching cannot be calculated."
        )

    candidate_set = set(candidate_map)

    matched_required = [
        original
        for normalized, original in required_map.items()
        if normalized in candidate_set
    ]

    missing_required = [
        original
        for normalized, original in required_map.items()
        if normalized not in candidate_set
    ]

    matched_optional = [
        original
        for normalized, original in optional_map.items()
        if normalized in candidate_set
    ]

    required_count = len(required_map)
    optional_count = len(optional_map)

    if required_count and optional_count:
        required_weight = Decimal("80")
        optional_weight = Decimal("20")
    elif required_count:
        required_weight = Decimal("100")
        optional_weight = Decimal("0")
    else:
        required_weight = Decimal("0")
        optional_weight = Decimal("100")

    required_score = (
        Decimal(len(matched_required))
        / Decimal(required_count)
        * required_weight
        if required_count else Decimal("0")
    )

    optional_score = (
        Decimal(len(matched_optional))
        / Decimal(optional_count)
        * optional_weight
        if optional_count else Decimal("0")
    )

    return {
        "skills_score": round_score(
            required_score + optional_score
        ),
        "matched_skills": (
            matched_required + matched_optional
        ),
        "missing_skills": missing_required,
        "matched_required_skills": matched_required,
        "matched_optional_skills": matched_optional,
    }


def flatten_text(value):
    if isinstance(value, str):
        return value

    if isinstance(value, dict):
        return " ".join(
            flatten_text(item)
            for item in value.values()
            if isinstance(item, (str, dict, list))
        )

    if isinstance(value, list):
        return " ".join(
            flatten_text(item)
            for item in value
        )

    return ""


def extract_experience_years(candidate_experience):
    if not isinstance(candidate_experience, list):
        raise ValueError(
            "Candidate experience must be a list."
        )

    if not candidate_experience:
        return None

    years_found = []

  
    exclusion_patterns = (
        r"\brequired\b",
        r"\brequirement\b",
        r"\blooking for\b",
        r"\bminimum\b",
        r"\bmust have\b",
        r"\bjob description\b",
        r"\bseeking\b",
    )

    duration_pattern = re.compile(
        r"(?<![\w.])"
        r"(\d+(?:\.\d+)?)"
        r"\s*\+?\s*years?"
        r"(?!\w)",
        re.IGNORECASE,
    )

    for item in candidate_experience:
        if not isinstance(item, (str, dict)):
            continue

        text = flatten_text(item)

        if not text.strip():
            continue

        normalized = text.casefold()

        if any(
            re.search(pattern, normalized)
            for pattern in exclusion_patterns
        ):
            continue

        for value in duration_pattern.findall(text):
            try:
                years = Decimal(value)
            except InvalidOperation:
                continue

            if Decimal("0") <= years <= Decimal("60"):
                years_found.append(years)

    if not years_found:
        return None

    return max(years_found)


def calculate_experience_match(
    candidate_experience,
    job_experience_level,
):
    level = str(job_experience_level).upper()

    if level not in EXPERIENCE_LEVELS:
        raise ValueError(
            "Invalid job experience level."
        )

    candidate_years = extract_experience_years(
        candidate_experience
    )

    required_years = EXPERIENCE_YEARS[
        EXPERIENCE_LEVELS[level]
    ]

    if candidate_years is None:
        return {
            "experience_score": None,
            "candidate_years": None,
            "required_years": required_years,
            "confidence": "INSUFFICIENT_DATA",
        }

    if required_years == 0:
        score = Decimal("100")
    else:
        score = min(
            candidate_years / required_years * 100,
            Decimal("100"),
        )

    return {
        "experience_score": round_score(score),
        "candidate_years": candidate_years,
        "required_years": required_years,
        "confidence": "ESTIMATED",
    }



def normalize_text(value):
    return " ".join(
        str(value).casefold().split()
    )


def extract_education_level(text):
    normalized = normalize_text(text)

    for keyword, level in sorted(
        EDUCATION_LEVELS.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    ):
        pattern = (
            r"(?<!\w)"
            + re.escape(keyword)
            + r"(?!\w)"
        )

        if re.search(pattern, normalized):
            return level

    return None


def find_education_field(text):
    normalized = normalize_text(text)

    for field, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            pattern = (
                r"(?<!\w)"
                + re.escape(alias.casefold())
                + r"(?!\w)"
            )

            if re.search(pattern, normalized):
                return field

    return None


def calculate_education_match(
    candidate_education,
    job_qualifications,
):
    if not isinstance(candidate_education, list):
        raise ValueError(
            "Candidate education must be a list."
        )

    if not job_qualifications or not str(
        job_qualifications
    ).strip():
        return {
            "education_score": None,
            "confidence": "NO_REQUIREMENT",
            "matched_qualification": False,
            "matched_field": False,
        }

    if not candidate_education:
        return {
            "education_score": None,
            "confidence": "INSUFFICIENT_DATA",
            "matched_qualification": False,
            "matched_field": False,
        }

    qualification_text = normalize_text(
        job_qualifications
    )

    candidate_text = " ".join(
        normalize_text(flatten_text(item))
        for item in candidate_education
    )

    required_level = extract_education_level(
        qualification_text
    )

    candidate_level = extract_education_level(
        candidate_text
    )

    required_field = find_education_field(
        qualification_text
    )

    candidate_field = find_education_field(
        candidate_text
    )

    if required_level is None and required_field is None:
        return {
            "education_score": None,
            "confidence": "UNSUPPORTED_REQUIREMENT",
            "matched_qualification": False,
            "matched_field": False,
        }

    qualification_score = None
    field_score = None

    if required_level is not None:
        if candidate_level is None:
            qualification_score = Decimal("0")
        else:
            qualification_score = (
                Decimal("100")
                if candidate_level >= required_level
                else (
                    Decimal(candidate_level)
                    / Decimal(required_level)
                    * Decimal("100")
                )
            )

    if required_field is not None:
        field_score = (
            Decimal("100")
            if candidate_field == required_field
            else Decimal("0")
        )

    components = [
        score
        for score in (qualification_score, field_score)
        if score is not None
    ]

    score = sum(components) / Decimal(len(components))

    return {
        "education_score": round_score(score),
        "confidence": "ESTIMATED",
        "matched_qualification": (
            qualification_score == Decimal("100")
            if qualification_score is not None
            else False
        ),
        "matched_field": (
            field_score == Decimal("100")
            if field_score is not None
            else False
        ),
    }


def calculate_overall_match(
    skills_score,
    experience_score,
    education_score,
):
    weights = {
        "skills": Decimal("0.60"),
        "experience": Decimal("0.25"),
        "education": Decimal("0.15"),
    }

    scores = {
        "skills": validate_score(
            skills_score,
            "Skills score",
        ),
        "experience": (
            validate_score(
                experience_score,
                "Experience score",
            )
            if experience_score is not None
            else None
        ),
        "education": (
            validate_score(
                education_score,
                "Education score",
            )
            if education_score is not None
            else None
        ),
    }

    available = [
        name
        for name, score in scores.items()
        if score is not None
    ]

    total_weight = sum(
        weights[name]
        for name in available
    )

    if total_weight == 0:
        raise ValueError(
            "Insufficient data to calculate overall matching."
        )

    weighted_score = sum(
        scores[name] * weights[name]
        for name in available
    )

    return round_score(
        weighted_score / total_weight
    )


def generate_match_explanation(
    overall_score,
    skills_score,
    experience_score,
    education_score,
    matched_skills,
    missing_skills,
):
    experience_text = (
        f"{experience_score}%"
        if experience_score is not None
        else "Not enough data"
    )

    education_text = (
        f"{education_score}%"
        if education_score is not None
        else "Not enough data"
    )

    return (
        f"Overall compatibility: {overall_score}%. "
        f"Skills score: {skills_score}%. "
        f"Experience score: {experience_text}. "
        f"Education score: {education_text}. "
        f"Matched skills: {len(matched_skills)}. "
        f"Missing required skills: {len(missing_skills)}. "
        "Scores are estimates based on available resume "
        "and job information and require human review."
    )



@transaction.atomic
def generate_job_match(resume, job, analysis):

    if analysis.resume_id != resume.id:
        raise ValueError(
            "The analysis does not belong to the supplied resume."
        )

    if analysis.status != "COMPLETED":
        raise ValueError(
            "Resume analysis must be completed before matching."
        )

    if resume.candidate_id != analysis.resume.candidate_id:
        raise ValueError(
            "Resume ownership validation failed."
        )

    skill_result = calculate_skill_match(
        candidate_skills=analysis.extracted_skills,
        required_skills=job.required_skills,
        optional_skills=job.optional_skills,
    )

    experience_result = calculate_experience_match(
        candidate_experience=analysis.extracted_experience,
        job_experience_level=job.experience_level,
    )

    education_result = calculate_education_match(
        candidate_education=analysis.extracted_education,
        job_qualifications=job.qualifications,
    )

    experience_score = experience_result[
        "experience_score"
    ]

    education_score = education_result[
        "education_score"
    ]

    overall_score = calculate_overall_match(
        skills_score=skill_result["skills_score"],
        experience_score=experience_score,
        education_score=education_score,
    )

    explanation = generate_match_explanation(
        overall_score=overall_score,
        skills_score=skill_result["skills_score"],
        experience_score=experience_score,
        education_score=education_score,
        matched_skills=skill_result["matched_skills"],
        missing_skills=skill_result["missing_skills"],
    )

    match, _ = JobMatch.objects.update_or_create(
        resume=resume,
        job=job,
        defaults={
            "overall_score": overall_score,
            "skills_score": skill_result["skills_score"],
            "experience_score": experience_score,
            "education_score": education_score,
            "matched_skills": skill_result["matched_skills"],
            "missing_skills": skill_result["missing_skills"],
            "explanation": explanation,
        },
    )

    return match
