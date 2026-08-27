import os
import re
import time
import json
import requests
from docx import Document
from pypdf import PdfReader
from typing import Dict, Any
from config import Config
from logger import sys_logger
from google import genai
from prompt_templates import AIPrompts

class ResumeCustomizer:
    """
    Aggressive resume customizer that dynamically generates AI content.
    Implements a strict multi-tier fallback pipeline: Gemini -> OpenRouter -> Groq.
    Uses Candidate-Specific Hardcoded Anchors to guarantee 100% layout preservation.
    """

    def __init__(self):
        self._ai_client = None
        self._last_analysis_cache = {}
        if Config.GEMINI_API_KEY:
            try:
                clean_gemini = Config.GEMINI_API_KEY.strip().replace('"', '').replace("'", "")
                self._ai_client = genai.Client(api_key=clean_gemini)
            except Exception as e:
                sys_logger.warning(f"Gemini client initialization failed: {e}")

    @staticmethod
    def _clean_setting(value: str) -> str:
        return str(value or "").strip().replace('"', "").replace("'", "")

    @classmethod
    def _unique_models(cls, *models: str) -> list:
        result = []
        for model in models:
            cleaned = cls._clean_setting(model)
            if cleaned and cleaned not in result:
                result.append(cleaned)
        return result

    def _extract_and_clean_json(self, text: str) -> str:
        if not text:
            return ""
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        try:
            json.loads(text)
            return text
        except json.JSONDecodeError:
            match = re.search(r'\{[\s\S]*\}', text)
            if match:
                return match.group(0)
            return text

    def _normalize_ai_response(self, text: str, provider: str, require_json: bool) -> str:
        cleaned = self._extract_and_clean_json(text)
        if not cleaned:
            return None
        if require_json:
            try:
                parsed = json.loads(cleaned)
                if not isinstance(parsed, dict):
                    raise ValueError("JSON response must be an object")
            except (json.JSONDecodeError, ValueError, TypeError):
                sys_logger.warning(
                    f"[{provider} FORMAT] Invalid JSON response. Trying the next provider."
                )
                return None
        return cleaned

    def _call_gemini_with_retry(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_retries: int = 2,
        require_json: bool = False,
    ) -> str:
        if not self._ai_client or not Config.GEMINI_API_KEY:
            return None

        models_to_try = self._unique_models(
            getattr(Config, 'GEMINI_MODEL', None),
            "gemini-3.5-flash-lite",
            "gemini-3.7-flash",
            "gemini-3.1-flash-lite",
        )

        for model_name in models_to_try:
            for attempt in range(max_retries):
                try:
                    generation_config = {
                        "temperature": temperature,
                    }
                    if require_json:
                        generation_config["response_mime_type"] = "application/json"
                    response = self._ai_client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=genai.types.GenerateContentConfig(**generation_config),
                    )
                    text = getattr(response, "text", None)
                    if not text and getattr(response, "parts", None):
                        text = " ".join(
                            str(getattr(part, "text", ""))
                            for part in response.parts
                            if getattr(part, "text", None)
                        )
                    if text:
                        normalized = self._normalize_ai_response(
                            text, "GEMINI", require_json
                        )
                        if normalized:
                            return normalized
                        break
                except Exception as e:
                    error_str = str(e)
                    if "API key not valid" in error_str or "UNAUTHENTICATED" in error_str:
                        sys_logger.warning("[GEMINI AUTH] API key was rejected.")
                        return None
                    if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                        sys_logger.warning(f"[GEMINI LIMIT] {model_name} quota or rate limit exceeded.")
                        break
                    if (
                        "404" in error_str
                        or "NOT_FOUND" in error_str
                        or "no longer available" in error_str.lower()
                    ):
                        sys_logger.warning(
                            f"[GEMINI MODEL] {model_name} is unavailable. Trying the next model."
                        )
                        break
                    sys_logger.warning(
                        f"[GEMINI ERROR] {model_name} failed: {error_str[:120]}"
                    )
                    if attempt + 1 < max_retries:
                        time.sleep(1.5 * (attempt + 1))
                    else:
                        break
        return None

    def _call_openrouter(self, prompt: str, require_json: bool = False) -> str:
        if not Config.OPENROUTER_API_KEY:
            return None
            
        clean_key = self._clean_setting(Config.OPENROUTER_API_KEY)
        headers = {
            "Authorization": f"Bearer {clean_key}",
            "HTTP-Referer": "https://github.com/anirbanbera2005/job-application-automation",
            "X-Title": "Job Application Automation",
            "Content-Type": "application/json"
        }
        
        models_to_try = self._unique_models(
            getattr(Config, 'OPENROUTER_MODEL', None),
            "openrouter/free"
        )
        
        for model in models_to_try:
            try:
                request_body = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": AIPrompts.SYSTEM_INSTRUCTION},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0
                }
                if require_json:
                    request_body["response_format"] = {"type": "json_object"}
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=request_body,
                    timeout=45
                )
                if response.status_code == 200:
                    choices = response.json().get('choices', [])
                    if choices:
                        text = choices[0].get('message', {}).get('content', '')
                        if text:
                            normalized = self._normalize_ai_response(
                                text, "OPENROUTER", require_json
                            )
                            if normalized:
                                return normalized
                elif response.status_code in [401, 403]:
                    sys_logger.warning("[OPENROUTER AUTH] API key was rejected or is missing.")
                    return None
                else:
                    sys_logger.warning(f"[OPENROUTER API ERROR] Model {model} returned {response.status_code}: {response.text[:100]}")
            except Exception as e:
                sys_logger.warning(f"[OPENROUTER EXCEPTION] {model} failed: {e}")
                
        return None

    def _call_groq(self, prompt: str, require_json: bool = False) -> str:
        if not Config.GROQ_API_KEY:
            return None
            
        clean_key = self._clean_setting(Config.GROQ_API_KEY)
        headers = {
            "Authorization": f"Bearer {clean_key}",
            "Content-Type": "application/json"
        }
        
        models_to_try = self._unique_models(
            getattr(Config, 'GROQ_MODEL', None),
            "openai/gpt-oss-20b"
        )

        for model in models_to_try:
            try:
                request_body = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": AIPrompts.SYSTEM_INSTRUCTION},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0
                }
                if require_json:
                    request_body["response_format"] = {"type": "json_object"}
                response = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json=request_body,
                    timeout=30
                )
                if response.status_code == 200:
                    choices = response.json().get('choices', [])
                    if choices:
                        text = choices[0].get('message', {}).get('content', '')
                        if text:
                            normalized = self._normalize_ai_response(
                                text, "GROQ", require_json
                            )
                            if normalized:
                                return normalized
                elif response.status_code in [401, 403]:
                    sys_logger.warning("[GROQ AUTH] API key was rejected or is missing.")
                    return None
                else:
                    sys_logger.warning(
                        f"[GROQ API ERROR] Model {model} returned {response.status_code}: {response.text[:100]}"
                    )
            except Exception as e:
                sys_logger.warning(f"[GROQ EXCEPTION] {model} failed: {e}")
            
        return None

    def _call_llm_with_fallback(
        self,
        prompt: str,
        temperature: float = 0.0,
        require_json: bool = False,
    ) -> str:
        if Config.GEMINI_API_KEY:
            res = self._call_gemini_with_retry(
                prompt,
                temperature=temperature,
                require_json=require_json,
            )
            if res:
                return res
            sys_logger.info("[AI FALLBACK] Gemini failed. Switching to OpenRouter...")

        if Config.OPENROUTER_API_KEY:
            res = self._call_openrouter(prompt, require_json=require_json)
            if res:
                return res
            sys_logger.info("[AI FALLBACK] OpenRouter failed. Switching to Groq...")

        if Config.GROQ_API_KEY:
            res = self._call_groq(prompt, require_json=require_json)
            if res:
                return res

        sys_logger.error("[AI ERROR] All AI providers failed.")
        return None

    def _extract_text_from_file(self, file_path: str) -> str:
        text = ""
        try:
            if file_path.lower().endswith('.pdf'):
                reader = PdfReader(file_path)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
            elif file_path.lower().endswith('.docx'):
                doc = Document(file_path)
                for p in doc.paragraphs:
                    if p.text.strip(): text += p.text.strip() + "\n"
                for table in doc.tables:
                    for row in table.rows:
                        for cell in row.cells:
                            if cell.text.strip(): text += cell.text.strip() + "\n"
        except Exception as e:
            sys_logger.error(f"Failed to parse resume: {e}")
        return text.strip()

    @staticmethod
    def _contains_exact_skill(text: str, skill: str) -> bool:
        normalized_text = re.sub(r'\s+', ' ', str(text or '').lower())
        normalized_skill = re.sub(r'\s+', ' ', str(skill or '').strip().lower())
        if not normalized_skill:
            return False
        pattern = r'(?<![a-z0-9])' + re.escape(normalized_skill) + r'(?![a-z0-9])'
        return re.search(pattern, normalized_text) is not None

    @classmethod
    def _filter_matched_skills(
        cls,
        skills_string: str,
        resume_text: str,
        job_description: str,
    ) -> str:
        matched = []
        seen = set()
        for raw_skill in str(skills_string or '').split(','):
            skill = raw_skill.strip()
            key = skill.lower()
            if not skill or key in seen:
                continue
            if (
                cls._contains_exact_skill(resume_text, skill)
                and cls._contains_exact_skill(job_description, skill)
            ):
                matched.append(skill)
                seen.add(key)
            if len(matched) == 5:
                break
        return ", ".join(matched)

    def _analyze_resume_and_jd(self, template_path: str, job_description: str, candidate_role: str) -> dict:
        cache_key = f"{template_path}_{hash(job_description)}"
        if cache_key in self._last_analysis_cache:
            return self._last_analysis_cache[cache_key]

        sys_logger.info(f"[RESUME LOADED] {template_path}")
        resume_text = self._extract_text_from_file(template_path)
        sys_logger.info("[RESUME PARSED] Source of truth extracted.")
        
        prompt = AIPrompts.RESUME_TAILOR_PROMPT.format(
            resume_text=resume_text[:16000],
            job_description=job_description[:6000]
        )

        analysis = {
            "evaluation": {
                "match_score": 0,
                "decision": "REJECT",
                "reasoning": "AI analysis was unavailable, so outreach was stopped safely."
            },
            "customized_resume": {
                "tailored_summary": "", 
                "optimized_skills_string": ""
            }
        }

        try:
            raw_json = self._call_llm_with_fallback(
                prompt,
                temperature=0.1,
                require_json=True,
            )
            if raw_json:
                parsed = json.loads(raw_json)
                customized = parsed.get("customized_resume", {})
                if isinstance(customized, dict):
                    customized["optimized_skills_string"] = self._filter_matched_skills(
                        customized.get("optimized_skills_string", ""),
                        resume_text,
                        job_description,
                    )
                analysis.update(parsed)
                sys_logger.info("[JD/RESUME ANALYSIS] API Complete.")
        except Exception as e:
            sys_logger.error(f"[ERROR] API analysis failed: {e}. Safe fallback active.")
        
        self._last_analysis_cache[cache_key] = analysis
        return analysis

    @staticmethod
    def _set_paragraph_text(paragraph, new_text: str) -> None:
        runs = paragraph.runs
        if runs:
            target_run = next(
                (run for run in runs if run.text.strip()),
                runs[0],
            )
            for run in runs:
                run.text = new_text if run is target_run else ""
        else:
            paragraph.add_run(new_text)

    def extract_job_title(self, job_description: str, default_role: str) -> str:
        prompt = (
            "Extract the exact job title/role from the following job description. "
            f"If no specific job title is explicitly mentioned, reply EXACTLY with: {default_role}\n"
            "Output ONLY the job title and absolutely nothing else. No quotes, no intro.\n\n"
            f"Job Description:\n{job_description[:1500]}"
        )
        res = self._call_llm_with_fallback(prompt, temperature=0.0)
        return res.strip() if res else default_role

    def extract_keywords(self, job_description: str, template_path: str = None) -> str:
        if not template_path:
            return "Software Engineering" 
        analysis = self._analyze_resume_and_jd(template_path, job_description, "Candidate")
        customized = analysis.get("customized_resume", {})
        skills_string = customized.get("optimized_skills_string", "")
        if skills_string: return skills_string
        return "core technical skills"

    def _apply_ganesh_layout(self, doc, summary: str, skills: str) -> int:
        updates = 0
        if summary and len(summary) > 20:
            for p in doc.paragraphs:
                if "Senior Java Engineer with 10+ years" in p.text or "architecting, building, and delivering" in p.text:
                    self._set_paragraph_text(p, summary)
                    updates += 1
                    break
        if skills:
            for p in doc.paragraphs:
                if p.text.startswith("Frameworks:"):
                    original = p.text.replace("Frameworks:", "").strip()
                    self._set_paragraph_text(p, f"Frameworks: {skills}, {original}")
                    updates += 1
                    break
                elif p.text.startswith("Languages:"):
                    original = p.text.replace("Languages:", "").strip()
                    self._set_paragraph_text(p, f"Languages: {skills}, {original}")
                    updates += 1
                    break
        return updates

    def _apply_abzal_layout(self, doc, summary: str, skills: str) -> int:
        updates = 0
        if summary and len(summary) > 20:
            for p in doc.paragraphs:
                if "Versatile Analyst" in p.text or "Master’s in Information Systems" in p.text:
                    self._set_paragraph_text(p, "• " + summary)
                    updates += 1
                    break
        if skills:
            for p in doc.paragraphs:
                if p.text.strip().startswith("Programming Languages:"):
                    original_value = p.text.strip().split(":", 1)[1].strip()
                    if len(p.runs) >= 2:
                        p.runs[0].text = "JD-Aligned Skills: "
                        p.runs[1].text = (
                            f"{skills} | Programming Languages: {original_value}"
                        )
                        for run in p.runs[2:]:
                            run.text = ""
                    else:
                        self._set_paragraph_text(
                            p,
                            f"JD-Aligned Skills: {skills} | Programming Languages: {original_value}"
                        )
                    updates += 1
                    break
        return updates

    def process_and_customize(self, template_path: str, candidate_config: Dict[str, Any], job_description: str) -> str:
        sys_logger.info(f"[JOB DETECTED] Processing customization for: {candidate_config.get('name')}")
        
        if not Config.AI_RESUME_CUSTOMIZATION:
            return template_path

        if not template_path or not os.path.exists(template_path):
            sys_logger.error(f"[ERROR] Resume template not found: {template_path}")
            return ""
            
        role_title = candidate_config.get("primary_role", "Software Developer")
        analysis = self._analyze_resume_and_jd(template_path, job_description, role_title)

        if template_path.lower().endswith('.pdf'):
            sys_logger.warning("[LAYOUT VALIDATION] PDF detected. Bypassing customization.")
            return template_path
            
        os.makedirs("scratch", exist_ok=True)
        
        try:
            doc = Document(template_path)
            
            summary = analysis.get("customized_resume", {}).get("tailored_summary", "")
            skills = analysis.get("customized_resume", {}).get("optimized_skills_string", "")

            if not summary or not skills:
                sys_logger.error("[RESUME CUSTOMIZATION] AI did not return both summary and skills. Email stopped.")
                return ""
            
            candidate_name = candidate_config.get("name", "").lower()
            replace_count = 0

            if "ganesh" in candidate_name:
                replace_count = self._apply_ganesh_layout(doc, summary, skills)
            elif "abzal" in candidate_name:
                replace_count = self._apply_abzal_layout(doc, summary, skills)

            if replace_count == 0:
                sys_logger.error("[RESUME CUSTOMIZATION] No safe candidate-specific anchor was updated. Email stopped.")
                return ""

            sys_logger.info(f"[RESUME CUSTOMIZATION] Layout preserved. Applied {replace_count} candidate-specific updates.")

            unique_suffix = int(time.time() * 1000)
            base_name = os.path.splitext(os.path.basename(template_path))[0]
            safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', f"{base_name}_tailored_{unique_suffix}")
            customized_docx = os.path.join("scratch", f"{safe_name}.docx")
            
            doc.save(customized_docx)
            sys_logger.info(f"[RESUME GENERATED] Path: {customized_docx}")
            return customized_docx

        except Exception as e:
            sys_logger.error(f"[ERROR] Failed to customize DOCX: {e}. Email stopped.")
            return ""
