### 32. `docs/api_documentation.md`
```markdown
# API Documentation

## Generative AI Interfaces

### 1. Gemini Configuration (`resume_customizer.py`)
- **Endpoint:** Uses `google-genai` SDK.
- **Model:** `gemini-2.0-flash` (Default)
- **Prompting Strategy:** System prompt forces the AI to return raw JSON matching:
  ```json
  {
      "rewritten_summary": "string",
      "rewritten_skills": ["skill1"],
      "rewritten_paragraphs": [{"original_text": "str", "new_text": "str"}]
  }