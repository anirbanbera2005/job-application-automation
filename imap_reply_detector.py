import imaplib
import email
import os
import pandas as pd
from datetime import datetime, timedelta
from email.utils import parseaddr
from config import Config
from constants import IMAP_HOST, IMAP_PORT_SSL, HISTORY_CSV
from logger import sys_logger
from csv_repository import CSVRepository

class IMAPReplyDetector:
    """
    Connects to Gmail IMAP, fetches recent headers, and matches 
    them against the database to mark 'replied = 1'.
    Includes Auto-Healing for corrupted CSV headers.
    """
    
    def __init__(self):
        self.email = Config.GMAIL_EMAIL
        self.password = Config.GMAIL_APP_PASSWORD

    def _normalize_email(self, raw_address: str) -> str:
        _, email_address = parseaddr(raw_address or "")
        return email_address.strip().lower()

    def _normalize_message_id(self, raw_id: str) -> str:
        if not raw_id:
            return ""
        return raw_id.strip().strip("<>").lower()

    def _migrate_schema(self, df: pd.DataFrame, required_schema: list) -> pd.DataFrame:
        try:
            CSVRepository._backup_file(HISTORY_CSV)
        except Exception as backup_error:
            sys_logger.debug(f"Schema migration backup failed: {backup_error}")

        for column in required_schema:
            if column not in df.columns:
                df[column] = 0 if column in ("followup_count", "replied") else ""

        df = df.reindex(columns=required_schema)
        df.to_csv(HISTORY_CSV, index=False)
        sys_logger.info("Migrated history database to expected schema.")
        return df

    def _load_and_heal_db(self) -> pd.DataFrame:
        """
        Safely loads the history database and repairs schema drift.
        """
        if not os.path.exists(HISTORY_CSV) or os.path.getsize(HISTORY_CSV) == 0:
            return pd.DataFrame(columns=CSVRepository.HISTORY_SCHEMA)

        try:
            df = pd.read_csv(HISTORY_CSV)
            if set(CSVRepository.HISTORY_SCHEMA).issubset(df.columns):
                if list(df.columns) != CSVRepository.HISTORY_SCHEMA:
                    df = df[CSVRepository.HISTORY_SCHEMA]
                return df

            sys_logger.warning("History database schema mismatch detected. Attempting auto-heal...")
            raw_df = pd.read_csv(HISTORY_CSV, header=None)

            if len(raw_df.columns) == len(CSVRepository.HISTORY_SCHEMA):
                first_row = raw_df.iloc[0].astype(str).str.strip().str.lower().tolist()
                schema_lower = [col.lower() for col in CSVRepository.HISTORY_SCHEMA]

                if first_row == schema_lower:
                    raw_df.columns = CSVRepository.HISTORY_SCHEMA
                    raw_df = raw_df.iloc[1:].reset_index(drop=True)
                    raw_df.to_csv(HISTORY_CSV, index=False)
                    sys_logger.info("Successfully restored database headers from the first row.")
                    return raw_df

                raw_df.columns = CSVRepository.HISTORY_SCHEMA
                raw_df.to_csv(HISTORY_CSV, index=False)
                sys_logger.info("Re-applied expected history schema to database.")
                return raw_df

            return self._migrate_schema(df, CSVRepository.HISTORY_SCHEMA)
        except Exception as e:
            sys_logger.debug(f"DB Load/Heal error: {e}")
            return pd.DataFrame(columns=CSVRepository.HISTORY_SCHEMA)

    def _get_since_date(self) -> str:
        """
        Calculates the search window to optimize IMAP queries.
        """
        df = self._load_and_heal_db()
        if df.empty or 'replied' not in df.columns:
            cutoff = datetime.now() - timedelta(days=30)
        else:
            try:
                pending = df[df['replied'] == 0]
                if pending.empty:
                    cutoff = datetime.now() - timedelta(days=30)
                else:
                    timestamps = pd.to_datetime(pending['timestamp'], errors='coerce')
                    oldest = timestamps.min()
                    if pd.isna(oldest):
                        cutoff = datetime.now() - timedelta(days=30)
                    else:
                        cutoff = oldest - timedelta(days=1)
            except Exception:
                cutoff = datetime.now() - timedelta(days=30)

        return cutoff.strftime("%d-%b-%Y")

    def check_replies(self) -> None:
        """
        Executes the IMAP scan and updates the DB.
        """
        sys_logger.info("Connecting to IMAP to check for replies...")
        mail = None

        try:
            mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT_SSL)
            mail.login(self.email, self.password)
            mail.select("INBOX", readonly=True)
            
            since_date = self._get_since_date()
            sys_logger.info(f"Querying inbox for emails SINCE {since_date}...")
            
            status, messages = mail.search(None, f'(SINCE "{since_date}")')
            
            if status != "OK":
                sys_logger.error("IMAP Search failed.")
                return
                
            email_ids = messages[0].split()
            if not email_ids:
                sys_logger.info("No new emails found in timeframe.")
                return

            batch_ids = [eid.decode() if isinstance(eid, bytes) else eid for eid in email_ids]
            sys_logger.info(f"Found {len(batch_ids)} emails to process in {len(batch_ids) // 100 + 1} batch(es).")

            df = self._load_and_heal_db()
            if df.empty or 'recruiter_email' not in df.columns or 'message_id' not in df.columns:
                sys_logger.error("Cannot process replies: History database is empty or irrecoverably corrupted.")
                return

            replied_count = 0
            for start in range(0, len(batch_ids), 100):
                chunk = batch_ids[start:start + 100]
                # FIX: IMAP sequence sets must be comma-separated, not space-separated.
                search_set = ",".join(chunk)
                res, msg_data = mail.fetch(search_set, '(BODY.PEEK[HEADER.FIELDS (FROM IN-REPLY-TO REFERENCES)])')
                if res != "OK":
                    sys_logger.warning(f"IMAP fetch failed for batch starting at {start}. Skipping batch.")
                    continue

                for response_part in msg_data:
                    if not isinstance(response_part, tuple):
                        continue

                    msg = email.message_from_bytes(response_part[1])
                    clean_email = self._normalize_email(msg.get('From', ''))
                    if not clean_email:
                        continue

                    in_reply_to = self._normalize_message_id(msg.get('In-Reply-To', '') or msg.get('References', ''))
                    candidates = df[
                        (df['recruiter_email'].str.lower() == clean_email) &
                        (df['replied'] == 0)
                    ]

                    if candidates.empty:
                        continue

                    if in_reply_to:
                        normalized_ids = candidates['message_id'].astype(str).apply(self._normalize_message_id)
                        candidates = candidates[normalized_ids == in_reply_to]
                        if candidates.empty:
                            continue

                    for _, row in candidates.iterrows():
                        CSVRepository.update_history_status(
                            email=row['recruiter_email'],
                            message_id=row['message_id'],
                            updates={"replied": 1}
                        )
                        replied_count += 1
                        sys_logger.info(f"Reply detected from {clean_email}! Matched message id {row['message_id']}")

            sys_logger.info(f"IMAP sync complete. Marked {replied_count} new replies.")
        except Exception as e:
            sys_logger.error(f"IMAP operation failed: {e}")
        finally:
            if mail:
                try:
                    mail.close()
                except Exception:
                    pass
                try:
                    mail.logout()
                except Exception:
                    pass