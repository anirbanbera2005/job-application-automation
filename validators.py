import re
from typing import List, Dict, Any
from constants import EMAIL_REGEX
from logger import sys_logger

class JobValidator:
    """
    Validates LinkedIn posts against strict recruitment filtering rules,
    ensuring hiring intent, role relevance, and C2C compatibility.
    """

    @staticmethod
    def extract_emails(text: str) -> List[str]:
        """Extract valid email addresses from raw text."""
        if not text:
            return []
        matches = EMAIL_REGEX.findall(text)
        return list({m.lower() for m in matches})

    @staticmethod
    def is_usa_job(post_text: str) -> bool:
        """Return True only if the post appears to be a USA-based opportunity."""
        if not post_text:
            return False

        lower_text = post_text.lower()
        non_usa_indicators = [
            "pune", "noida", "hyderabad", "bangalore", "bengaluru", "chennai",
            "mumbai", "delhi", "gurgaon", "india", "uk", "london", "canada",
            "toronto", "vancouver", "remote india", "onsite india"
        ]
        for indicator in non_usa_indicators:
            if indicator in lower_text:
                sys_logger.warning(f"Rejected: Non-USA indicator '{indicator}' detected.")
                return False
        return True

    @staticmethod
    def is_bench_spam(post_text: str) -> bool:
        """Detect bench marketing, candidates seeking jobs, or related spammy posts."""
        if not post_text:
            return False

        lower_text = post_text.lower()
        bench_markers = [
            "on my bench", "candidate available", "marketing my consultant",
            "our bench", "looking for c2c requirements", "bench resources",
            "looking for a new role", "looking for a job", "actively looking",
            "hire me", "my resume", "available for new opportunities",
            "seeking a new position", "open to work"
        ]
        for marker in bench_markers:
            if marker in lower_text:
                sys_logger.warning(f"Rejected: Spam/Candidate keyword '{marker}' detected.")
                return True
        return False

    @staticmethod
    def is_c2c_h1b_compatible(post_text: str) -> bool:
        """
        Ensures the post does not explicitly forbid C2C or H1B candidates.
        """
        if not post_text:
            return False
            
        lower_text = post_text.lower()
        blockers = [
            "w2 only", "no c2c", "no corp to corp", "no corp-to-corp",
            "no c-2-c", "no h1b", "no h1-b", "no opt", "usc/gc only", 
            "green card only", "us citizens only", "no third party", 
            "no 3rd party", "no agencies", "direct hire only", "independent only"
        ]
        for blocker in blockers:
            if blocker in lower_text:
                sys_logger.warning(f"Rejected: Anti-C2C/H1B keyword '{blocker}' detected.")
                return False
        return True

    @staticmethod
    def has_hiring_intent_and_role(post_text: str, candidate_config: Dict[str, Any]) -> bool:
        """
        Validates that the post actually contains hiring intent keywords
        (like "hiring", "require") AND explicitly mentions the target role or C2C.
        """
        if not post_text:
            return False
            
        lower_text = post_text.lower()
        
        # 1. Verify general hiring or C2C intent
        intent_keywords = [
            "hiring", "require", "looking for", "need", "opportunity",
            "c2c", "corp to corp", "contract", "requirement", "open position"
        ]
        has_intent = any(keyword in lower_text for keyword in intent_keywords)
        
        if not has_intent:
            sys_logger.warning("Rejected: No hiring intent or C2C keywords found.")
            return False

        # 2. Verify the specific role/skills are actually mentioned in the text
        primary_role = candidate_config.get("primary_role", "").lower()
        search_roles = [r.lower() for r in candidate_config.get("search_roles", [])]
        
        # A generic fallback just in case the role is titled weirdly, but we check for "developer" / "engineer"
        role_indicators = [primary_role] + search_roles + ["developer", "engineer", "architect"]
        
        has_role = any(role_term in lower_text for role_term in role_indicators if role_term)
        
        if not has_role:
            sys_logger.warning(f"Rejected: Target role '{primary_role}' or relevant tech not mentioned in post.")
            return False
            
        return True

    @classmethod
    def validate_post(cls, text: str, candidate_config: Dict[str, Any]) -> bool:
        """Validate the post text against all location, intent, C2C, and exclusion rules."""
        if not text:
            return False

        if not cls.is_usa_job(text):
            return False

        if cls.is_bench_spam(text):
            return False
            
        if not cls.is_c2c_h1b_compatible(text):
            return False
            
        if not cls.has_hiring_intent_and_role(text, candidate_config):
            return False

        exclusions = candidate_config.get("exclusion_keywords", [])
        lower_text = text.lower()
        for excluded in exclusions:
            if excluded.lower() in lower_text:
                sys_logger.warning(f"Rejected: exclusion keyword '{excluded}' detected.")
                return False

        return bool(cls.extract_emails(text))