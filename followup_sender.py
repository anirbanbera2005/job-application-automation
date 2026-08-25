import pandas as pd
import smtplib
import os
import time
import random
from datetime import datetime, timedelta
from email.message import EmailMessage
from typing import Dict, Any
from config import Config
from constants import HISTORY_CSV, FOLLOW_UP_DAYS, EMAIL_SEND_DELAY
from logger import sys_logger
from email_templates import EmailTemplates
from csv_repository import CSVRepository
from resume_customizer import ResumeCustomizer
from gmail_sender import GmailSender

class FollowupSender:
    """
    Automates follow-up tracking for unanswered applications.
    Uses threaded headers and generates AI value props.
    Includes CC and BCC routing for agency tracking.
    Randomizes resume filenames to bypass spam filters.
    """
    
    def __init__(self, clients_config: Dict[str, Any]):
        self.clients = clients_config
        self.gmail = GmailSender()
        self.customizer = ResumeCustomizer()
        
    def find_eligible_followups(self) -> pd.DataFrame:
        """
        Scans DB for eligible records.
        """
        if not os.path.exists(HISTORY_CSV):
            return pd.DataFrame()
            
        df = pd.read_csv(HISTORY_CSV)
        if df.empty:
            return df
            
        # Convert timestamp strings to datetime for comparison
        df['timestamp_dt'] = pd.to_datetime(df['timestamp'])
        cutoff_date = datetime.now() - timedelta(days=FOLLOW_UP_DAYS)
        
        mask = (
            (df['email_sent_status'] == 'sent') & 
            (df['followup_count'] == 0) & 
            (df['replied'] == 0) & 
            (df['timestamp_dt'] < cutoff_date)
        )
        return df[mask]

    def send_followups(self) -> None:
        """
        Executes the batch follow-up process.
        """
        eligible = self.find_eligible_followups()
        
        if eligible.empty:
            sys_logger.info("No eligible follow-ups found.")
            return
            
        sys_logger.info(f"Found {len(eligible)} eligible follow-ups.")
        
        for index, row in eligible.iterrows():
            target_email = row['recruiter_email']
            candidate_name = row['candidate']
            
            # Find candidate config
            candidate_config = None
            for key, val in self.clients.items():
                if val['name'] == candidate_name:
                    candidate_config = val
                    break
                    
            if not candidate_config:
                sys_logger.error(f"Config missing for candidate {candidate_name}. Skipping.")
                continue
                
            ai_value_prop = self._generate_value_prop(row['role'], candidate_config)
            
            self._dispatch_threaded_reply(row, candidate_config, ai_value_prop)

    def _generate_value_prop(self, role: str, candidate_config: Dict[str, Any]) -> str:
        """
        Uses OpenRouter via Customizer to generate 1-2 sentence pitch.
        """
        prompt = f"Role: {role}\nCandidate Experience: {candidate_config.get('experience')}\nWrite one short value proposition sentence."
        response = self.customizer._call_openrouter_fallback(prompt)
        if response and isinstance(response, dict):
            # Attempt to extract if JSON
            for k, v in response.items():
                if isinstance(v, str):
                    return v
        return "I believe my skills are an excellent match for this requirement."

    def _dispatch_threaded_reply(self, row: pd.Series, candidate: Dict[str, Any], ai_value_prop: str) -> None:
        msg = EmailMessage()
        
        # Setup threading headers
        original_msg_id = row['message_id']
        msg['Subject'] = f"Re: {row['subject']}"
        msg['From'] = self.gmail.email
        msg['To'] = row['recruiter_email']
        
        # Set CC and BCC routing based on agency rules
        candidate_email = candidate.get("email")
        cc_list = ["quinn@jpitstaffing.com"]
        if candidate_email:
            cc_list.append(candidate_email)
            
        msg['Cc'] = ", ".join(cc_list)
        msg['Bcc'] = f"{self.gmail.email}, kim@jpitstaffing.com"
        
        msg['In-Reply-To'] = original_msg_id
        msg['References'] = original_msg_id
        
        html_body = EmailTemplates.FOLLOWUP_HTML.format(
            recruiter_name=row['recruiter_name'],
            role=row['role'],
            ai_value_prop=ai_value_prop,
            candidate_name=candidate.get("name")
        )
        
        plain_body = EmailTemplates.FOLLOWUP_PLAIN.format(
            recruiter_name=row['recruiter_name'],
            role=row['role'],
            ai_value_prop=ai_value_prop,
            candidate_name=candidate.get("name")
        )
        
        msg.set_content(plain_body)
        msg.add_alternative(html_body, subtype='html')
        
        # We re-attach the original template (uncustomized here for simplicity, or re-run customizer)
        template_path = candidate.get("resume_template")
        if os.path.exists(template_path) and template_path.endswith('.pdf'):
            with open(template_path, 'rb') as f:
                pdf_data = f.read()
                
            # Append a unique 6-digit random number to bypass email spam/caching systems
            unique_id = random.randint(100000, 999999)
            base_name = candidate.get('name', 'Candidate').replace(' ', '_')
            filename = f"{base_name}_Resume_{unique_id}.pdf"
            
            msg.add_attachment(pdf_data, maintype='application', subtype='pdf', filename=filename)
            
        try:
            server = self.gmail._get_smtp_connection()
            server.send_message(msg)
            
            # Update history DB
            CSVRepository.update_history_status(
                email=row['recruiter_email'],
                message_id=original_msg_id,
                updates={
                    "followup_count": 1,
                    "last_followup_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
            )
            
            sys_logger.info(f"Follow-up sent to {row['recruiter_email']}.")
            time.sleep(EMAIL_SEND_DELAY)
            
        except Exception as e:
            sys_logger.error(f"Follow-up failed for {row['recruiter_email']}: {e}")
        finally:
            if 'server' in locals() and server:
                server.quit()