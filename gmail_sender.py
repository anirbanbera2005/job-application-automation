import smtplib
import os
import time
import re
import random
import pandas as pd
from email.message import EmailMessage
from email.utils import make_msgid
from typing import Dict, Any
from config import Config
from constants import SMTP_HOST, SMTP_PORT_STARTTLS, SMTP_PORT_SSL, EMAIL_SEND_DELAY, HISTORY_CSV
from logger import sys_logger
from email_templates import EmailTemplates
from csv_repository import CSVRepository
from document_converter import ResumePDFConverter

class GmailSender:
    """
    Handles SMTP secure dispatch of customized resumes and emails.
    Includes Human-Mimicry Deliverability delays to maximize inbox placement.
    """
    
    def __init__(self):
        self.email = Config.GMAIL_EMAIL
        self.password = Config.GMAIL_APP_PASSWORD

    def _get_smtp_connection(self) -> smtplib.SMTP:
        try:
            sys_logger.debug(f"Connecting to {SMTP_HOST}:{SMTP_PORT_STARTTLS} (STARTTLS)...")
            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT_STARTTLS, timeout=10)
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(self.email, self.password)
            return server
        except Exception as e:
            sys_logger.warning(f"STARTTLS failed: {e}. Falling back to SSL on {SMTP_PORT_SSL}...")
            server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT_SSL, timeout=10)
            server.login(self.email, self.password)
            return server

    def is_duplicate(self, recruiter_email: str, candidate_name: str = None) -> bool:
        if not os.path.exists(HISTORY_CSV):
            return False
            
        try:
            df = pd.read_csv(HISTORY_CSV)
            if df.empty or 'recruiter_email' not in df.columns:
                return False

            email_mask = (
                df['recruiter_email'].astype(str).str.strip().str.lower()
                == str(recruiter_email).strip().lower()
            )

            if candidate_name and 'candidate' in df.columns:
                candidate_mask = (
                    df['candidate'].astype(str).str.strip().str.lower()
                    == str(candidate_name).strip().lower()
                )
                return bool((email_mask & candidate_mask).any())

            return bool(email_mask.any())
        except Exception as e:
            sys_logger.debug(f"History check reset/healed due to: {e}")
            return False

    def build_message(self, recruiter: Dict[str, str], candidate: Dict[str, Any], hook_skills: str, attachment_path: str) -> EmailMessage:
        if not str(attachment_path).lower().endswith(".pdf"):
            raise ValueError("Outreach attachments must be converted to PDF before message creation.")

        msg = EmailMessage()
        
        raw_name = str(recruiter.get("recruiter_name", "Hiring Team")).strip()
        if raw_name.lower() in ["linkedin recruiter", "hiring team", "", "nan", "none"]:
            first_name = "Hiring Team"
        else:
            first_name = raw_name.title()
            
        msg['Subject'] = EmailTemplates.OUTREACH_SUBJECT.format(
            role=recruiter.get("role", "Open Role"),
            candidate_name=str(candidate.get("name", "Candidate")).title()
        )
        
        msg['From'] = self.email
        msg['To'] = recruiter.get("recruiter_email")
        sender_domain = str(self.email or "localhost").split("@")[-1]
        msg['Message-ID'] = make_msgid(domain=sender_domain)

        candidate_email = candidate.get("email")
        cc_list = ["quinn@jpitstaffing.com"]
        if candidate_email:
            cc_list.append(candidate_email)
            
        msg['Cc'] = ", ".join(cc_list)
        msg['Bcc'] = "kim@jpitstaffing.com"
            
        safe_post_url = str(recruiter.get("post_url", "")).strip()
        if safe_post_url.lower() in ["nan", "none", ""]:
            safe_post_url = "https://www.linkedin.com"
        
        raw_snippet = str(recruiter.get("job_description", "")).strip()
        if raw_snippet.lower() in ["nan", "none", ""]:
            job_snippet_html = "Role requirements mapped successfully."
            job_snippet_plain = "Role requirements mapped successfully."
        else:
            job_snippet_plain = raw_snippet
            job_snippet_html = raw_snippet.replace('\n', '<br>')
            
        html_body = EmailTemplates.OUTREACH_HTML.format(
            recruiter_name=first_name,
            role=recruiter.get("role", "the role"),
            post_url=safe_post_url,
            job_description=job_snippet_html, 
            candidate_name=str(candidate.get("name", "Candidate")).title(),
            location=str(candidate.get("location", "United States")).title(),
            relocation=str(candidate.get("relocation", "Open for relocation")).title(),
            availability=str(candidate.get("availability", "Immediate")),
            experience=str(candidate.get("experience", "4+ Years")).title(),
            work_auth=str(candidate.get("work_auth", "Not Specified")),
            phone=str(candidate.get("phone", "")),
            email=str(candidate.get("email", "")),
            linkedin=str(candidate.get("linkedin", ""))
        )
        
        plain_body = EmailTemplates.OUTREACH_PLAIN.format(
            recruiter_name=first_name,
            role=recruiter.get("role", "the role"),
            post_url=safe_post_url,
            job_description=job_snippet_plain, 
            candidate_name=str(candidate.get("name", "Candidate")).title(),
            location=str(candidate.get("location", "United States")).title(),
            relocation=str(candidate.get("relocation", "Open for relocation")).title(),
            availability=str(candidate.get("availability", "Immediate")),
            experience=str(candidate.get("experience", "4+ Years")).title(),
            work_auth=str(candidate.get("work_auth", "Not Specified")),
            phone=str(candidate.get("phone", "")),
            email=str(candidate.get("email", "")),
            linkedin=str(candidate.get("linkedin", ""))
        )
        
        msg.set_content(plain_body)
        msg.add_alternative(html_body, subtype='html')
        
        with open(attachment_path, 'rb') as f:
            file_data = f.read()
            
        original_filename = os.path.basename(attachment_path).encode('ascii', 'ignore').decode('ascii')
        base_name, ext = os.path.splitext(original_filename)
        unique_id = random.randint(100000, 999999)
        safe_filename = f"{base_name}_{unique_id}{ext}"
        
        msg.add_attachment(
            file_data,
            maintype='application',
            subtype='pdf',
            filename=safe_filename,
        )
            
        return msg

    def send_outreach(self, recruiter: Dict[str, str], candidate: Dict[str, Any], hook_skills: str, attachment_path: str) -> bool:
        target_email = recruiter.get("recruiter_email")
        
        if not attachment_path or not os.path.exists(attachment_path):
            sys_logger.error(f"[CRITICAL ERROR] Cannot find resume at '{attachment_path}'.")
            sys_logger.error(f"ABORTING EMAIL: Refusing to send a blank email to {target_email}.")
            return False
        
        candidate_name = candidate.get("name")
        if self.is_duplicate(target_email, candidate_name):
            sys_logger.warning(f"Skipping {target_email}: {candidate_name} was already submitted.")
            return False

        try:
            pdf_attachment_path = ResumePDFConverter.convert(
                attachment_path,
                output_dir=os.path.dirname(os.path.abspath(attachment_path)),
            )
        except Exception as exc:
            sys_logger.error(f"[RESUME PDF] {exc}")
            return False

        msg = self.build_message(recruiter, candidate, hook_skills, pdf_attachment_path)
        server = None
        
        try:
            server = self._get_smtp_connection()
            server.send_message(msg)
            
            sys_logger.info(f"Successfully sent email to {target_email}.")
            message_id = msg.get('Message-ID', '')
            
            history_record = {
                "recruiter_name": recruiter.get("recruiter_name"),
                "recruiter_email": target_email,
                "role": recruiter.get("role"),
                "post_url": recruiter.get("post_url"),
                "candidate": candidate.get("name"),
                "candidate_key": recruiter.get("candidate_key", candidate.get("candidate_key", "")),
                "platform": recruiter.get("platform", "LinkedIn"),
                "email_sent_status": "sent",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "subject": msg['Subject'],
                "message_id": message_id,
                "attachment_path": pdf_attachment_path,
                "followup_count": 0,
                "last_followup_at": "",
                "replied": 0,
                "replied_at": "",
                "reply_from": "",
                "reply_subject": "",
                "reply_message_id": "",
            }
            CSVRepository.save_history(history_record)
            
            # Random wait between 25 and 45 seconds to prevent Gmail spam-flagging
            mimic_delay = random.uniform(25.0, 45.0)
            sys_logger.info(f"Algorithmic delivery delay... waiting {mimic_delay:.1f}s before next operation to protect sender score.")
            time.sleep(mimic_delay)
            return True
            
        except Exception as e:
            sys_logger.error(f"Failed to send email to {target_email}: {e}")
            return False
        finally:
            if server:
                try:
                    server.quit()
                except Exception as e:
                    sys_logger.debug(f"SMTP connection cleanup warning: {e}")
