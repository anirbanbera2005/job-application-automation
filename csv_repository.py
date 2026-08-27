import pandas as pd
import os
import shutil
from datetime import datetime
from threading import Lock
from constants import (
    RECRUITERS_CSV,
    HISTORY_CSV,
    DICE_HISTORY_CSV,
    ANALYTICS_DIR,
)
from logger import sys_logger

class CSVRepository:
    """
    Manages flat CSV database interactions.
    Prevents schema drift and automatically migrates headers during runtime.
    Uses locks to ensure thread safety across IO operations.
    """
    
    _io_lock = Lock()
    
    RECRUITER_SCHEMA = [
        "recruiter_name", "recruiter_email", "role", "candidate_key", "post_url",
        "job_description", "email_sent_status", "timestamp", "platform"
    ]  #

    HISTORY_SCHEMA = [
        "recruiter_name", "recruiter_email", "role", "post_url",
        "candidate", "candidate_key", "platform", "email_sent_status", "timestamp",
        "subject", "message_id", "attachment_path", "followup_count",
        "last_followup_at", "replied", "replied_at", "reply_from",
        "reply_subject", "reply_message_id"
    ]  #

    DICE_HISTORY_SCHEMA = [
        "job_url", "job_title", "company", "location", "candidate",
        "candidate_key", "platform", "status", "match_score", "applied_at",
        "resume_path", "notes"
    ]

    NUMERIC_COLUMNS = {"followup_count", "replied", "match_score"}

    @classmethod
    def initialize_databases(cls) -> None:
        """
        Creates or updates CSV databases based on defined schemas.
        Backs up existing databases before modifying.
        """
        with cls._io_lock:
            cls._verify_and_migrate(RECRUITERS_CSV, cls.RECRUITER_SCHEMA)
            cls._verify_and_migrate(HISTORY_CSV, cls.HISTORY_SCHEMA)
            cls._verify_and_migrate(DICE_HISTORY_CSV, cls.DICE_HISTORY_SCHEMA)

    @classmethod
    def _verify_and_migrate(cls, filepath: str, required_schema: list) -> None:
        """
        Verifies the structure of a CSV file. If missing, creates it.
        If existing but mismatched, backs it up and migrates it.
        """
        if not os.path.exists(filepath):
            df = pd.DataFrame(columns=required_schema)
            df.to_csv(filepath, index=False)
            sys_logger.info(f"Created new database: {filepath}")
            return

        try:
            df = pd.read_csv(filepath)
            missing_cols = [col for col in required_schema if col not in df.columns]
            
            if missing_cols:
                cls._backup_file(filepath)
                for col in missing_cols:
                    if col in cls.NUMERIC_COLUMNS:
                        df[col] = 0
                    elif col == "platform":
                        df[col] = "LinkedIn" if filepath != DICE_HISTORY_CSV else "Dice"
                    else:
                        df[col] = ""
                
                # Reorder to match exact schema
                df = df[required_schema]
                df.to_csv(filepath, index=False)
                sys_logger.info(f"Migrated database schema for {filepath}. Added {missing_cols}")
        except Exception as e:
            sys_logger.error(f"Failed to read/migrate {filepath}: {e}")

    @staticmethod
    def _backup_file(filepath: str) -> None:
        """
        Creates a timestamped backup of the target file.
        """
        if not os.path.exists(ANALYTICS_DIR):
            os.makedirs(ANALYTICS_DIR, exist_ok=True)
            
        timestamp = datetime.now().strftime("%Y%md%H%M%S")
        filename = os.path.basename(filepath)
        backup_path = os.path.join(ANALYTICS_DIR, f"{filename}.{timestamp}.bak")
        shutil.copy2(filepath, backup_path)
        sys_logger.info(f"Created backup: {backup_path}")

    @classmethod
    def save_recruiter(cls, data: dict) -> None:
        """
        Appends a newly scraped recruiter to recruiters.csv.
        """
        with cls._io_lock:
            data = dict(data)
            data.setdefault("platform", "LinkedIn")
            df = pd.DataFrame([data], columns=cls.RECRUITER_SCHEMA)
            df.to_csv(RECRUITERS_CSV, mode='a', header=not os.path.exists(RECRUITERS_CSV), index=False)
            
    @classmethod
    def save_history(cls, data: dict) -> None:
        """
        Appends an email outreach event to email_sent_history.csv.
        """
        with cls._io_lock:
            data = dict(data)
            data.setdefault("platform", "LinkedIn")
            df = pd.DataFrame([data], columns=cls.HISTORY_SCHEMA)
            df.to_csv(HISTORY_CSV, mode='a', header=not os.path.exists(HISTORY_CSV), index=False)

    @classmethod
    def save_dice_application(cls, data: dict) -> None:
        """Appends a Dice application/attempt event for deduplication and analytics."""
        with cls._io_lock:
            data = dict(data)
            data.setdefault("platform", "Dice")
            df = pd.DataFrame([data], columns=cls.DICE_HISTORY_SCHEMA)
            df.to_csv(
                DICE_HISTORY_CSV,
                mode="a",
                header=not os.path.exists(DICE_HISTORY_CSV),
                index=False,
            )

    @classmethod
    def has_successful_dice_application(cls, job_url: str, candidate: str) -> bool:
        """Returns True only when this candidate already submitted this exact Dice job."""
        with cls._io_lock:
            if not os.path.exists(DICE_HISTORY_CSV):
                return False
            try:
                df = pd.read_csv(DICE_HISTORY_CSV)
                if df.empty:
                    return False
                urls = df.get("job_url", pd.Series(dtype=str)).astype(str).str.strip()
                candidates = df.get("candidate", pd.Series(dtype=str)).astype(str).str.strip().str.lower()
                statuses = df.get("status", pd.Series(dtype=str)).astype(str).str.strip().str.lower()
                return bool(
                    (
                        (urls == str(job_url).strip())
                        & (candidates == str(candidate).strip().lower())
                        & (statuses == "applied")
                    ).any()
                )
            except Exception as exc:
                sys_logger.warning(f"Could not check Dice history: {exc}")
                return False
            
    @classmethod
    def update_history_status(cls, email: str, message_id: str, updates: dict) -> None:
        """
        Updates an existing history record (e.g., marked replied, or incremented followup).
        """
        with cls._io_lock:
            try:
                df = pd.read_csv(HISTORY_CSV)
                mask = (df['recruiter_email'] == email) & (df['message_id'] == message_id)
                
                if not df[mask].empty:
                    for key, value in updates.items():
                        df.loc[mask, key] = value
                    df.to_csv(HISTORY_CSV, index=False)
                    sys_logger.info(f"Updated history for {email} - {updates}")
            except Exception as e:
                sys_logger.error(f"Error updating history for {email}: {e}")
