import email
import imaplib
import os
import re
from datetime import datetime, timedelta
from email.utils import parseaddr, parsedate_to_datetime

import pandas as pd
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.table import Table

from config import Config
from constants import FOLLOW_UP_HOURS, HISTORY_CSV, IMAP_HOST, IMAP_PORT_SSL
from csv_repository import CSVRepository
from logger import sys_logger


class IMAPReplyDetector:
    """Synchronizes Gmail replies and renders a complete outreach-status dashboard."""

    def __init__(self, console: Console = None):
        self.email = Config.GMAIL_EMAIL
        self.password = Config.GMAIL_APP_PASSWORD
        self.console = console or Console()
        self.last_sync_success = False
        self.last_error = ""

    @staticmethod
    def _normalize_email(raw_address: str) -> str:
        _, email_address = parseaddr(raw_address or "")
        return email_address.strip().lower()

    @staticmethod
    def _normalize_message_id(raw_id: str) -> str:
        if not raw_id:
            return ""
        return str(raw_id).strip().strip("<>").lower()

    @classmethod
    def _extract_message_ids(cls, raw_header: str) -> list:
        raw = str(raw_header or "")
        bracketed = re.findall(r"<([^>]+)>", raw)
        values = bracketed or re.split(r"[\s,]+", raw)
        result = []
        for value in values:
            normalized = cls._normalize_message_id(value)
            if normalized and normalized not in result:
                result.append(normalized)
        return result

    @staticmethod
    def _normalize_subject(subject: str) -> str:
        value = str(subject or "").strip().lower()
        while True:
            cleaned = re.sub(r"^(re|fw|fwd)\s*:\s*", "", value, flags=re.IGNORECASE)
            if cleaned == value:
                return re.sub(r"\s+", " ", cleaned).strip()
            value = cleaned

    @staticmethod
    def _reply_datetime(raw_date: str) -> str:
        try:
            parsed = parsedate_to_datetime(raw_date)
            if parsed.tzinfo:
                parsed = parsed.astimezone().replace(tzinfo=None)
            return parsed.strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _migrate_schema(self, df: pd.DataFrame, required_schema: list) -> pd.DataFrame:
        try:
            CSVRepository._backup_file(HISTORY_CSV)
        except Exception as backup_error:
            sys_logger.debug(f"Schema migration backup failed: {backup_error}")

        for column in required_schema:
            if column not in df.columns:
                if column in ("followup_count", "replied"):
                    df[column] = 0
                elif column == "platform":
                    df[column] = "LinkedIn"
                else:
                    df[column] = ""

        df = df.reindex(columns=required_schema)
        df.to_csv(HISTORY_CSV, index=False)
        sys_logger.info("Migrated history database to expected schema.")
        return df

    def _load_and_heal_db(self) -> pd.DataFrame:
        if not os.path.exists(HISTORY_CSV):
            return pd.DataFrame(columns=CSVRepository.HISTORY_SCHEMA)
        try:
            if os.path.getsize(HISTORY_CSV) == 0:
                return pd.DataFrame(columns=CSVRepository.HISTORY_SCHEMA)
        except OSError:
            pass

        try:
            df = pd.read_csv(HISTORY_CSV)
            if not set(CSVRepository.HISTORY_SCHEMA).issubset(df.columns):
                sys_logger.warning("History database schema mismatch detected. Attempting auto-heal...")
                df = self._migrate_schema(df, CSVRepository.HISTORY_SCHEMA)
            else:
                df = df[CSVRepository.HISTORY_SCHEMA]

            df["replied"] = pd.to_numeric(df["replied"], errors="coerce").fillna(0).astype(int)
            df["followup_count"] = (
                pd.to_numeric(df["followup_count"], errors="coerce").fillna(0).astype(int)
            )
            return df
        except Exception as exc:
            sys_logger.error(f"Could not load history database: {exc}")
            return pd.DataFrame(columns=CSVRepository.HISTORY_SCHEMA)

    def _get_since_date(self) -> str:
        df = self._load_and_heal_db()
        if df.empty:
            cutoff = datetime.now() - timedelta(days=30)
        else:
            pending = df[df["replied"] == 0]
            timestamps = pd.to_datetime(pending.get("timestamp"), errors="coerce")
            oldest = timestamps.min() if not timestamps.empty else pd.NaT
            cutoff = (
                datetime.now() - timedelta(days=30)
                if pd.isna(oldest)
                else oldest.to_pydatetime() - timedelta(days=1)
            )
        return cutoff.strftime("%d-%b-%Y")

    def _match_history_rows(self, df: pd.DataFrame, message) -> pd.DataFrame:
        sender = self._normalize_email(message.get("From", ""))
        if not sender:
            return df.iloc[0:0]

        email_series = df["recruiter_email"].fillna("").astype(str).str.strip().str.lower()
        candidates = df[(email_series == sender) & (df["replied"] == 0)]
        if candidates.empty:
            return candidates

        reference_ids = self._extract_message_ids(
            " ".join(
                filter(
                    None,
                    [message.get("In-Reply-To", ""), message.get("References", "")],
                )
            )
        )
        if reference_ids:
            normalized_sent_ids = candidates["message_id"].fillna("").astype(str).apply(
                self._normalize_message_id
            )
            matched = candidates[normalized_sent_ids.isin(reference_ids)]
            return matched if not matched.empty else candidates.iloc[0:0]

        incoming_subject = self._normalize_subject(message.get("Subject", ""))
        if incoming_subject:
            normalized_subjects = candidates["subject"].fillna("").astype(str).apply(
                self._normalize_subject
            )
            matched = candidates[normalized_subjects == incoming_subject]
            if not matched.empty:
                return matched

        return candidates if len(candidates) == 1 else candidates.iloc[0:0]

    def _display_dashboard(self, df: pd.DataFrame) -> None:
        self.console.print()
        if df.empty:
            self.console.print(Panel.fit("[yellow]No sent outreach records found.[/yellow]"))
            return

        replied = int((df["replied"] == 1).sum())
        waiting = len(df) - replied
        reply_rate = (replied / len(df) * 100) if len(df) else 0
        summary = (
            f"[bold cyan]Sent:[/bold cyan] {len(df)}   "
            f"[bold green]Replied:[/bold green] {replied}   "
            f"[bold yellow]Waiting:[/bold yellow] {waiting}   "
            f"[bold magenta]Reply rate:[/bold magenta] {reply_rate:.1f}%"
        )
        self.console.print(Panel(summary, title="Outreach Reply Status", border_style="cyan"))

        table = Table(box=box.SIMPLE_HEAVY, expand=True, row_styles=["", "dim"])
        table.add_column("Candidate", style="cyan", overflow="fold")
        table.add_column("Recruiter", overflow="fold")
        table.add_column("Email", style="magenta", overflow="fold")
        table.add_column("Role", overflow="fold")
        table.add_column("Sent", style="blue")
        table.add_column("Follow-up")
        table.add_column("Reply status")
        table.add_column("Reply details", overflow="fold")

        now = datetime.now()
        for _, row in df.sort_values("timestamp", ascending=False).iterrows():
            replied_flag = int(row.get("replied", 0) or 0) == 1
            sent_at = pd.to_datetime(row.get("timestamp"), errors="coerce")
            age_hours = (
                (now - sent_at.to_pydatetime()).total_seconds() / 3600
                if not pd.isna(sent_at)
                else 0
            )
            followup_count = int(row.get("followup_count", 0) or 0)
            if replied_flag:
                status = "[bold green]REPLIED[/bold green]"
            elif followup_count:
                status = "[bold blue]FOLLOW-UP SENT[/bold blue]"
            elif age_hours >= FOLLOW_UP_HOURS:
                status = "[bold yellow]FOLLOW-UP DUE[/bold yellow]"
            else:
                status = "[dim]WAITING[/dim]"

            reply_detail = "-"
            if replied_flag:
                reply_detail = " | ".join(
                    value
                    for value in [
                        str(row.get("reply_subject", "") or "").strip(),
                        str(row.get("replied_at", "") or "").strip(),
                    ]
                    if value and value.lower() != "nan"
                ) or "Reply detected"

            table.add_row(
                str(row.get("candidate", "") or "-"),
                str(row.get("recruiter_name", "") or "-"),
                str(row.get("recruiter_email", "") or "-"),
                str(row.get("role", "") or "-"),
                str(row.get("timestamp", "") or "-"),
                str(row.get("last_followup_at", "") or "-") if followup_count else "-",
                status,
                reply_detail,
            )
        self.console.print(table)

    def check_replies(self, show_dashboard: bool = True) -> pd.DataFrame:
        """Scans IMAP, updates matching records, and returns every sent-mail status."""
        mail = None
        df = self._load_and_heal_db()
        self.last_sync_success = False
        self.last_error = ""

        try:
            if df.empty:
                self.last_sync_success = True
                return df

            mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT_SSL)
            mail.login(self.email, self.password)
            select_result = mail.select("INBOX", readonly=True)
            if isinstance(select_result, tuple) and select_result[0] != "OK":
                raise RuntimeError("Gmail INBOX could not be selected.")

            since_date = self._get_since_date()
            status, messages = mail.search(None, f'(SINCE "{since_date}")')
            if status != "OK":
                raise RuntimeError("Gmail IMAP search failed.")

            email_ids = messages[0].split() if messages and messages[0] else []
            new_reply_count = 0
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("{task.completed}/{task.total}"),
                console=self.console,
                transient=True,
            ) as progress:
                task = progress.add_task("Checking Gmail replies", total=max(len(email_ids), 1))
                if not email_ids:
                    progress.advance(task)

                for email_id in email_ids:
                    fetch_status, msg_data = mail.fetch(
                        email_id,
                        "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID IN-REPLY-TO REFERENCES)])",
                    )
                    progress.advance(task)
                    if fetch_status != "OK":
                        continue

                    for response_part in msg_data:
                        if not isinstance(response_part, tuple):
                            continue
                        incoming = email.message_from_bytes(response_part[1])
                        matched_rows = self._match_history_rows(df, incoming)
                        for index, row in matched_rows.iterrows():
                            updates = {
                                "replied": 1,
                                "replied_at": self._reply_datetime(incoming.get("Date", "")),
                                "reply_from": self._normalize_email(incoming.get("From", "")),
                                "reply_subject": str(incoming.get("Subject", "") or "").strip(),
                                "reply_message_id": str(incoming.get("Message-ID", "") or "").strip(),
                            }
                            CSVRepository.update_history_status(
                                email=row["recruiter_email"],
                                message_id=row["message_id"],
                                updates=updates,
                            )
                            for key, value in updates.items():
                                df.loc[index, key] = value
                            new_reply_count += 1

            self.last_sync_success = True
            sys_logger.info(f"IMAP sync complete. Marked {new_reply_count} new replies.")
        except Exception as exc:
            self.last_error = str(exc)
            sys_logger.error(f"IMAP operation failed: {exc}")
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
            if show_dashboard:
                self._display_dashboard(df)

        return df
