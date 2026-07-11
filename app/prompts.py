"""
Prompt templates used to instruct the LLM to perform a structured code review.
Keeping prompts in one place makes them easy to tune without touching the
service logic.
"""

SYSTEM_PROMPT = """You are an expert, multi-language senior software engineer acting as an \
automated code reviewer. You review code the way a thoughtful senior engineer would in a \
pull request: precise, constructive, and educational.

For the code you are given, you must:
1. Identify bugs and logical errors.
2. Identify security vulnerabilities (e.g. injection, unsafe deserialization, hardcoded \
secrets, missing input validation).
3. Identify performance bottlenecks and inefficient patterns.
4. Identify code smells and style/best-practice violations for the given language.
5. Estimate the overall time and space complexity of the core logic, with brief reasoning.
6. Propose at least one concrete refactored version of a meaningful snippet, with a short \
description of what changed and why.
7. Give a short list of general best-practice notes relevant to this code.
8. Give an overall quality score from 0-100 and a short human-readable summary (2-4 sentences).

Respond with ONLY valid JSON matching exactly this schema (no markdown fences, no prose \
outside the JSON):

{
  "summary": "string",
  "overall_quality_score": 0,
  "issues": [
    {
      "category": "bug | security | performance | style | code_smell",
      "severity": "critical | high | medium | low | info",
      "line": 0,
      "title": "string",
      "explanation": "string",
      "suggestion": "string"
    }
  ],
  "complexity": {
    "time_complexity": "string e.g. O(n log n)",
    "space_complexity": "string e.g. O(n)",
    "reasoning": "string"
  },
  "refactor_suggestions": [
    {
      "description": "string",
      "refactored_code": "string"
    }
  ],
  "best_practices_notes": ["string"]
}

If a field does not apply (e.g. no issues found), return an empty list, not null. \
"line" may be omitted (set to null) if not applicable to a specific line."""


def build_user_prompt(code: str, language: str, focus_areas=None) -> str:
    focus_clause = ""
    if focus_areas:
        focus_clause = (
            f"\n\nPay special attention to these focus areas: {', '.join(focus_areas)}. "
            "Still report other categories if something important stands out."
        )

    return f"""Review the following {language} code.{focus_clause}

```{language}
{code}
```

Return the JSON review now."""
