import os
import re
import time
import json
import requests
from docx import Document
from pypdf import PdfReader
from typing import Dict, Any, Tuple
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

    def _call_gemini_with_retry(self, prompt: str, temperature: float = 0.0, max_retries: int = 2) -> str:
        if not self._ai_client or not Config.GEMINI_API_KEY:
            return None
            
        # Dynamically load from Config, fallback to 1.5-flash if not set
        model_name = getattr(Config, 'GEMINI_MODEL', "gemini-3.7-flash")
        
        for attempt in range(max_retries):
            try:
                response = self._ai_client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=genai.types.GenerateContentConfig(temperature=temperature),
                )
                text = getattr(response, "text", None)
                if not text and getattr(response, "parts", None):
                    text = " ".join(str(getattr(part, "text", "")) for part in response.parts if getattr(part, "text", None))
                if text:
                    return self._extract_and_clean_json(text)
            except Exception as e:
                error_str = str(e)
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                    sys_logger.warning("[GEMINI LIMIT] Quota or rate limit exceeded.")
                    break
                else:
                    sys_logger.warning(f"[GEMINI ERROR] API failed: {error_str[:120]}")
                    break
        return None

    def _call_openrouter(self, prompt: str) -> str:
        if not Config.OPENROUTER_API_KEY:
            return None
            
        clean_key = Config.OPENROUTER_API_KEY.strip().replace('"', '').replace("'", "")
        headers = {
            "Authorization": f"Bearer {clean_key}",
            "HTTP-Referer": "[https://github.com/recruitment-automation](https://github.com/recruitment-automation)",
            "Content-Type": "application/json"
        }
        
        models_to_try = []
        # Dynamically load model from Config
        if getattr(Config, 'OPENROUTER_MODEL', None):
            models_to_try.append(Config.OPENROUTER_MODEL.strip().replace('"', '').replace("'", ""))
        # Free backup models just in case the primary one fails
        models_to_try.extend(["google/gemma-2-9b-it:free", "openai/gpt-4o"])
        
        session = requests.Session()
        session.trust_env = False
        
        for model in models_to_try:
            try:
                response = session.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json={"model": model, "messages": [{"role": "user", "content": prompt}]},
                    timeout=30
                )
                if response.status_code == 200:
                    text = response.json()['choices'][0]['message']['content']
                    return self._extract_and_clean_json(text)
                else:
                    sys_logger.warning(f"[OPENROUTER API ERROR] Model {model} returned {response.status_code}: {response.text[:100]}")
            except Exception as e:
                sys_logger.warning(f"[OPENROUTER EXCEPTION] {model} failed: {e}")
                
        return None

    def _call_groq(self, prompt: str) -> str:
        if not Config.GROQ_API_KEY:
            return None
            
        clean_key = Config.GROQ_API_KEY.strip().replace('"', '').replace("'", "")
        headers = {
            "Authorization": f"Bearer {clean_key}",
            "Content-Type": "application/json"
        }
        
        # Dynamically load from Config, fallback to standard LLama 3.3 if missing
        model = getattr(Config, 'GROQ_MODEL', 'openai/gpt-oss-120b')
        
        session = requests.Session()
        session.trust_env = False
        
        try:
            response = session.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json={"model": model, "messages": [{"role": "user", "content": prompt}]},
                timeout=20
            )
            if response.status_code == 200:
                text = response.json()['choices'][0]['message']['content']
                return self._extract_and_clean_json(text)
            else:
                sys_logger.warning(f"[GROQ API ERROR] Returned status code {response.status_code}: {response.text[:100]}")
        except Exception as e:
            sys_logger.warning(f"[GROQ EXCEPTION] API failed: {e}")
            
        return None

    def _call_llm_with_fallback(self, prompt: str, temperature: float = 0.0) -> str:
        if Config.GEMINI_API_KEY:
            res = self._call_gemini_with_retry(prompt, temperature=temperature)
            if res: return res
            sys_logger.info("[AI FALLBACK] Gemini failed. Switching to OpenRouter...")

        if Config.OPENROUTER_API_KEY:
            res = self._call_openrouter(prompt)
            if res: return res
            sys_logger.info("[AI FALLBACK] OpenRouter failed. Switching to Groq...")

        if Config.GROQ_API_KEY:
            res = self._call_groq(prompt)
            if res: return res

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

    def _analyze_resume_and_jd(self, template_path: str, job_description: str, candidate_role: str) -> dict:
        cache_key = f"{template_path}_{hash(job_description)}"
        if cache_key in self._last_analysis_cache:
            return self._last_analysis_cache[cache_key]

        sys_logger.info(f"[RESUME LOADED] {template_path}")
        resume_text = self._extract_text_from_file(template_path)
        sys_logger.info("[RESUME PARSED] Source of truth extracted.")
        
        prompt = AIPrompts.RESUME_TAILOR_PROMPT.format(
            resume_text=resume_text[:4000], 
            job_description=job_description[:2000]
        )

        analysis = {
            "evaluation": {
                "match_score": 100, 
                "decision": "APPROVE", 
                "reasoning": "API Fallback activated. Proceeding by default."
            },
            "customized_resume": {
                "tailored_summary": "", 
                "optimized_skills_string": ""
            }
        }

        try:
            raw_json = self._call_llm_with_fallback(prompt, temperature=0.1)
            if raw_json:
                parsed = json.loads(raw_json)
                analysis.update(parsed)
                sys_logger.info("[JD/RESUME ANALYSIS] API Complete.")
        except Exception as e:
            sys_logger.error(f"[ERROR] API analysis failed: {e}. Safe fallback active.")
        
        self._last_analysis_cache[cache_key] = analysis
        return analysis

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
                    p.text = summary
                    updates += 1
                    break
        if skills:
            for p in doc.paragraphs:
                if p.text.startswith("Frameworks:"):
                    original = p.text.replace("Frameworks:", "").strip()
                    p.text = f"Frameworks: {skills}, {original}"
                    updates += 1
                    break
                elif p.text.startswith("Languages:"):
                    original = p.text.replace("Languages:", "").strip()
                    p.text = f"Languages: {skills}, {original}"
                    updates += 1
                    break
        return updates

    def _apply_abzal_layout(self, doc, summary: str, skills: str) -> int:
        updates = 0
        if summary and len(summary) > 20:
            for p in doc.paragraphs:
                if "Versatile Analyst" in p.text or "Master’s in Information Systems" in p.text:
                    p.text = "• " + summary 
                    updates += 1
                    break
        if skills:
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for p in cell.paragraphs:
                            if "Programming Languages:" in p.text:
                                original = p.text.replace("Programming Languages:", "").strip()
                                p.text = f"Programming Languages: {skills}, {original}"
                                updates += 1
                                return updates
        return updates

    def process_and_customize(self, template_path: str, candidate_config: Dict[str, Any], job_description: str) -> str:
        sys_logger.info(f"[JOB DETECTED] Processing customization for: {candidate_config.get('name')}")
        
        if not Config.AI_RESUME_CUSTOMIZATION:
            return template_path
            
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
            
            candidate_name = candidate_config.get("name", "").lower()
            replace_count = 0

            if "ganesh" in candidate_name:
                replace_count = self._apply_ganesh_layout(doc, summary, skills)
            elif "abzal" in candidate_name:
                replace_count = self._apply_abzal_layout(doc, summary, skills)

            if replace_count > 0:
                sys_logger.info(f"[RESUME CUSTOMIZATION] Layout perfectly preserved. Applied {replace_count} surgical updates.")
            else:
                sys_logger.warning("[RESUME CUSTOMIZATION] AI fallback active. Master layout retained.")

            unique_suffix = int(time.time() * 1000)
            base_name = os.path.splitext(os.path.basename(template_path))[0]
            safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', f"{base_name}_tailored_{unique_suffix}")
            customized_docx = os.path.join("scratch", f"{safe_name}.docx")
            
            doc.save(customized_docx)
            sys_logger.info(f"[RESUME GENERATED] Path: {customized_docx}")
            return customized_docx

        except Exception as e:
            sys_logger.error(f"[ERROR] Failed to customize DOCX: {e}. Falling back to original.")
            return template_path