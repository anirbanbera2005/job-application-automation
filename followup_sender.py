import os
import time
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import make_msgid
from typing import Any, Dict

import pandas as pd

from constants import EMAIL_SEND_DELAY, FOLLOW_UP_HOURS, HISTORY_CSV
from csv_repository import CSVRepository
from email_templates import EmailTemplates
from gmail_sender import GmailSender
from imap_reply_detector import IMAPReplyDetector
from logger import sys_logger
from resume_customizer import ResumeCustomizer


class FollowupSender:
    """Sends one threaded follow-up after 24 hours only when no reply is recorded."""

    def __init__(self, clients_config: Dict[str, Any]):
        self.clients = clients_config
        self.gmail = GmailSender()
        self.customizer = ResumeCustomizer()

    def find_eligible_followups(self, now: datetime = None) -> pd.DataFrame:
        if not os.path.exists(HISTORY_CSV):
            return pd.DataFrame()

        try:
            df = pd.read_csv(HISTORY_CSV)
        except Exception as exc:
            sys_logger.error(f"Could not read follow-up history: {exc}")
            return pd.DataFrame()
        if df.empty:
            return df

        for column, default in {
            "email_sent_status": "",
            "followup_count": 0,
            "replied": 0,
            "timestamp": "",
        }.items():
            if column not in df.columns:
                df[column] = default

        df["timestamp_dt"] = pd.to_datetime(df["timestamp"], errors="coerce")
        df["followup_count"] = pd.to_numeric(
            df["followup_count"], errors="coerce"
        ).fillna(0).astype(int)
        df["replied"] = pd.to_numeric(df["replied"], errors="coerce").fillna(0).astype(int)

        cutoff = (now or datetime.now()) - timedelta(hours=FOLLOW_UP_HOURS)
        mask = (
            df["email_sent_status"].astype(str).str.lower().eq("sent")
            & df["followup_count"].eq(0)
            & df["replied"].eq(0)
            & df["timestamp_dt"].notna()
            & df["timestamp_dt"].le(cutoff)
        )
        return df[mask].copy()

    def _resolve_candidate(self, row: pd.Series) -> Dict[str, Any]:
        candidate_key = str(row.get("candidate_key", "") or "").strip()
        if candidate_key in self.clients:
            return self.clients[candidate_key]

        candidate_name = str(row.get("candidate", "") or "").strip().lower()
        for value in self.clients.values():
            if str(value.get("name", "")).strip().lower() == candidate_name:
                return value
        return None

    def send_followups(self, sync_replies: bool = True) -> int:
        if sync_replies:
            detector = IMAPReplyDetector()
            detector.check_replies(show_dashboard=False)
            if not detector.last_sync_success:
                sys_logger.error(
                    "Follow-ups stopped because Gmail replies could not be synchronized. "
                    "This prevents emailing a recruiter who already replied."
                )
                return 0

        eligible = self.find_eligible_followups()
        if eligible.empty:
            sys_logger.info("No unanswered outreach is eligible for a 24-hour follow-up.")
            return 0

        sys_logger.info(f"Found {len(eligible)} unanswered outreach record(s) eligible for follow-up.")
        sent_count = 0
        for _, row in eligible.iterrows():
            candidate_config = self._resolve_candidate(row)
            if not candidate_config:
                sys_logger.error(f"Candidate configuration missing for {row.get('candidate')}. Skipping.")
                continue

            ai_value_prop = self._generate_value_prop(row.get("role", ""), candidate_config)
            if self._dispatch_threaded_reply(row, candidate_config, ai_value_prop):
                sent_count += 1

        sys_logger.info(f"24-hour follow-up run complete. Sent: {sent_count}/{len(eligible)}")
        return sent_count

    def _generate_value_prop(self, role: str, candidate_config: Dict[str, Any]) -> str:
        prompt = (
            f"Role: {role}\nCandidate Experience: {candidate_config.get('experience')}\n"
            "Write one short, factual value-proposition sentence using only the supplied facts."
        )
        response = self.customizer._call_llm_with_fallback(prompt, require_json=False)
        if response:
            return str(response).strip().splitlines()[0][:400]
        return "I remain interested and believe my relevant experience aligns well with this requirement."

    def _dispatch_threaded_reply(
        self,
        row: pd.Series,
        candidate: Dict[str, Any],
        ai_value_prop: str,
    ) -> bool:
        msg = EmailMessage()
        original_msg_id = str(row.get("message_id", "") or "").strip()
        original_subject = str(row.get("subject", "") or row.get("role", "Opportunity"))
        sender_domain = str(self.gmail.email or "localhost").split("@")[-1]

        msg["Message-ID"] = make_msgid(domain=sender_domain)
        msg["Subject"] = original_subject if original_subject.lower().startswith("re:") else f"Re: {original_subject}"
        msg["From"] = self.gmail.email
        msg["To"] = row.get("recruiter_email")

        candidate_email = candidate.get("email")
        cc_list = ["quinn@jpitstaffing.com"]
        if candidate_email:
            cc_list.append(candidate_email)
        msg["Cc"] = ", ".join(cc_list)
        msg["Bcc"] = f"{self.gmail.email}, kim@jpitstaffing.com"

        if original_msg_id and original_msg_id.lower() != "unknown":
            msg["In-Reply-To"] = original_msg_id
            msg["References"] = original_msg_id

        template_values = {
            "recruiter_name": row.get("recruiter_name", "Hiring Team"),
            "role": row.get("role", "the opportunity"),
            "ai_value_prop": ai_value_prop,
            "candidate_name": candidate.get("name", "Candidate"),
        }
        msg.set_content(EmailTemplates.FOLLOWUP_PLAIN.format(**template_values))
        msg.add_alternative(EmailTemplates.FOLLOWUP_HTML.format(**template_values), subtype="html")

        attachment_path = str(row.get("attachment_path", "") or "").strip()
        if attachment_path and os.path.isfile(attachment_path) and attachment_path.lower().endswith(".pdf"):
            with open(attachment_path, "rb") as stream:
                msg.add_attachment(
                    stream.read(),
                    maintype="application",
                    subtype="pdf",
                    filename=os.path.basename(attachment_path),
                )

        server = None
        try:
            server = self.gmail._get_smtp_connection()
            server.send_message(msg)
            current_count = int(row.get("followup_count", 0) or 0)
            CSVRepository.update_history_status(
                email=row["recruiter_email"],
                message_id=original_msg_id,
                updates={
                    "followup_count": current_count + 1,
                    "last_followup_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                },
            )
            sys_logger.info(f"Follow-up sent to {row['recruiter_email']}.")
            time.sleep(EMAIL_SEND_DELAY)
            return True
        except Exception as exc:
            sys_logger.error(f"Follow-up failed for {row.get('recruiter_email')}: {exc}")
            return False
        finally:
            if server:
                try:
                    server.quit()
                except Exception:
                    pass
