import os
import sys
from dotenv import load_dotenv
from rich.console import Console

# Initialize console for early configuration errors
console = Console()

# Load environment variables from .env file
load_dotenv()

class Config:
    """
    Centralized configuration manager validating and storing environment variables.
    Fails fast if critical credentials are not provided.
    """
    
    # Feature Toggles
    AI_RESUME_CUSTOMIZATION = os.getenv("AI_RESUME_CUSTOMIZATION", "true").lower() == "true"
    
    # LinkedIn
    LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
    LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD")
    
    # Gmail
    GMAIL_EMAIL = os.getenv("GMAIL_EMAIL")
    GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

    # Dice
    DICE_EMAIL = os.getenv("DICE_EMAIL")
    DICE_PASSWORD = os.getenv("DICE_PASSWORD")
    
    # APIs
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
    
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    @classmethod
    def validate(cls) -> None:
        """
        Validates that all required environment variables are present.
        Exits the application if critical dependencies are missing.
        """
        missing_vars = []
        
        if not cls.LINKEDIN_EMAIL: missing_vars.append("LINKEDIN_EMAIL")
        if not cls.LINKEDIN_PASSWORD: missing_vars.append("LINKEDIN_PASSWORD")
        if not cls.GMAIL_EMAIL: missing_vars.append("GMAIL_EMAIL")
        if not cls.GMAIL_APP_PASSWORD: missing_vars.append("GMAIL_APP_PASSWORD")
        if not cls.GEMINI_API_KEY: missing_vars.append("GEMINI_API_KEY")
        
        if missing_vars:
            console.print("[bold red]CRITICAL ERROR: Missing essential environment variables.[/bold red]")
            for var in missing_vars:
                console.print(f"[red] - {var}[/red]")
            console.print("\n[yellow]Please ensure your .env file is correctly configured based on .env.example.[/yellow]")
            sys.exit(1)

# Run validation on import to ensure fail-fast behavior
Config.validate()