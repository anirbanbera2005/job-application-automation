import os
import time
from urllib.parse import urlparse, parse_qs
import random
import string
from constants import SCRATCH_DIR, CLIENTS_DIR

class SystemHelpers:
    """
    Miscellaneous system and data formatting utilities.
    """

    @staticmethod
    def clean_linkedin_url(url: str) -> str:
        """
        Removes tracking parameters from LinkedIn URLs to keep database clean.
        """
        if not url:
            return ""
        parsed = urlparse(url)
        clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        return clean_url

    @staticmethod
    def extract_name_from_linkedin(url: str) -> str:
        """
        Attempts to extract a readable name from a LinkedIn profile URL.
        """
        if not url or "/in/" not in url:
            return "Recruiter"
            
        try:
            parts = url.split("/in/")
            if len(parts) > 1:
                profile_id = parts[1].split("/")[0]
                # Clean up typical LinkedIn ID formatting (e.g., john-doe-12345)
                name_parts = profile_id.split("-")
                clean_name = " ".join([p.capitalize() for p in name_parts if not p.isdigit() and len(p) > 1])
                return clean_name if clean_name else "Recruiter"
        except Exception:
            pass
        return "Recruiter"

    @staticmethod
    def generate_random_filename(base_name: str, extension: str = ".pdf") -> str:
        """
        Generates a randomized timestamped filename to bypass Gmail attachment caching.
        """
        timestamp = int(time.time())
        random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        safe_base = "".join(c for c in base_name if c.isalnum() or c in (' ', '_')).rstrip()
        safe_base = safe_base.replace(" ", "_")
        
        return f"{safe_base}_{timestamp}_{random_str}{extension}"

    @staticmethod
    def ensure_directories() -> None:
        """
        Ensures all required runtime directories exist.
        """
        dirs = [SCRATCH_DIR, CLIENTS_DIR, "logs", "reports", "analytics"]
        for directory in dirs:
            os.makedirs(directory, exist_ok=True)

    @staticmethod
    def clean_scratch_space() -> None:
        """
        Empties the scratch directory of temporary converted files.
        """
        if not os.path.exists(SCRATCH_DIR):
            return
            
        for filename in os.listdir(SCRATCH_DIR):
            file_path = os.path.join(SCRATCH_DIR, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    if filename != ".keep":
                        os.unlink(file_path)
            except Exception as e:
                pass