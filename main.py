import sys
import os
import time
import pandas as pd
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from config import Config
from constants import RECRUITERS_CSV
from logger import sys_logger
from csv_repository import CSVRepository
from helpers import SystemHelpers
from linkedin_login import LinkedInAuthenticator
from linkedin_scraper import LinkedInScraper
from resume_customizer import ResumeCustomizer
from gmail_sender import GmailSender
from followup_sender import FollowupSender
from imap_reply_detector import IMAPReplyDetector
from analytics import AnalyticsGenerator
from client_config import CLIENTS, CANDIDATE_ROLES
from dice_applier import DiceApplier

console = Console()

class AutomationOrchestrator:
    """
    Provides the CLI dashboard and wires all sub-systems together.
    """
    
    def __init__(self):
        SystemHelpers.ensure_directories()
        CSVRepository.initialize_databases()
        
    def display_menu(self) -> None:
        console.clear()
        console.print(Panel.fit("[bold blue]Recruitment & Outreach Automation System[/bold blue]", subtitle="v1.0 Production"))
        console.print("\n[1] Setup Environment (Validate API & Configs)")
        console.print("[2] LinkedIn Login (Update Session)")
        console.print("[3] Scrape Recruiters (Interactive)")
        console.print("[4] View Scraped Recruiters")
        console.print("[5] Customize Resume Test")
        console.print("[6] Send Emails (Interactive Pipeline)")
        console.print("[7] Check Replies (IMAP Sync)")
        console.print("[8] Automated Batch Mode (Scrape -> Customize -> Send)")
        console.print("[9] Send Follow-ups")
        console.print("[10] Generate Analytics Dashboard")
        console.print("[11] Export Reports (CSV Backup)")
        console.print("[12] Settings & Cleanup")
        console.print("[13] Exit")
        console.print("[14] [bold green]Dice Auto-Applier (Platform Native)[/bold green]\n")

    def _select_client_persona(self):
        """Dynamic multi-step selection wizard for grouping candidates and their roles."""
        candidates = {}
        for key, data in CLIENTS.items():
            name = data['name']
            if name not in candidates:
                candidates[name] = []
            candidates[name].append(key)
            
        console.print("\n[bold cyan]Select Candidate:[/bold cyan]")
        candidate_names = list(candidates.keys())
        for i, name in enumerate(candidate_names):
            console.print(f"[{i+1}] {name}")
        console.print(f"[{len(candidate_names)+1}] All Candidates (Run for everyone)")
        
        cand_choice = Prompt.ask("Select an option", choices=[str(i) for i in range(1, len(candidate_names)+2)])
        selected_keys = []
        
        if cand_choice == str(len(candidate_names)+1):
            selected_cands = candidate_names
        else:
            selected_cands = [candidate_names[int(cand_choice)-1]]
            
        for cand_name in selected_cands:
            console.print(f"\n[bold cyan]Select Target Job Role for {cand_name}:[/bold cyan]")
            cand_keys = candidates[cand_name]
            
            for i, key in enumerate(cand_keys):
                role_key = CLIENTS[key]['target_role_key']
                role_name = CANDIDATE_ROLES[role_key]['primary_role']
                console.print(f"[{i+1}] {role_name}")
            console.print(f"[{len(cand_keys)+1}] All roles for {cand_name}")
            
            role_choice = Prompt.ask("Select an option", choices=[str(i) for i in range(1, len(cand_keys)+2)])
            
            if role_choice == str(len(cand_keys)+1):
                selected_keys.extend(cand_keys)
            else:
                selected_keys.append(cand_keys[int(role_choice)-1])
                
        return selected_keys

    def run(self) -> None:
        while True:
            self.display_menu()
            choice = Prompt.ask("Select an option", choices=[str(i) for i in range(1, 15)])
            
            if choice == "1":
                Config.validate()
                console.print("[green]Environment fully configured and valid.[/green]")
                input("Press Enter to continue...")
                
            elif choice == "2":
                auth = LinkedInAuthenticator()
                auth.establish_session()
                input("Press Enter to continue...")
                
            elif choice == "3":
                self._interactive_scrape()
                input("Press Enter to continue...")
                
            elif choice == "4":
                self._view_recruiters()
                input("Press Enter to continue...")
                
            elif choice == "5":
                self._test_customize_resume()
                input("Press Enter to continue...")
                
            elif choice == "6":
                self._interactive_send()
                input("Press Enter to continue...")
                
            elif choice == "7":
                detector = IMAPReplyDetector()
                detector.check_replies()
                input("Press Enter to continue...")
                
            elif choice == "8":
                self._run_batch_mode()
                input("Press Enter to continue...")
                
            elif choice == "9":
                sender = FollowupSender(CLIENTS)
                sender.send_followups()
                input("Press Enter to continue...")
                
            elif choice == "10":
                AnalyticsGenerator.generate_report()
                input("Press Enter to continue...")
                
            elif choice == "12":
                SystemHelpers.clean_scratch_space()
                console.print("[green]Scratch directory cleaned.[/green]")
                input("Press Enter to continue...")
                
            elif choice == "13":
                console.print("[yellow]Exiting system...[/yellow]")
                sys.exit(0)
                
            elif choice == "14":
                self._run_dice_applier()
                input("Press Enter to continue...")
            else:
                console.print("[yellow]Feature under implementation or requires config setup.[/yellow]")
                input("Press Enter to continue...")

    def _interactive_scrape(self):
        selected_keys = self._select_client_persona()
        
        for client_key in selected_keys:
            client_config = CLIENTS[client_key]
            role_key = client_config["target_role_key"]
            search_config = CANDIDATE_ROLES[role_key]
            
            console.print(f"\n[bold green]--- Starting Scraper for Role: {search_config['primary_role']} ---[/bold green]")
            scraper = LinkedInScraper(search_config)
            records = scraper.run_scraper()
            
            for r in records:
                CSVRepository.save_recruiter(r)

    def _view_recruiters(self) -> None:
        if not os.path.exists(RECRUITERS_CSV):
            console.print("[yellow]No scraped recruiters found (database missing). Run Option 3 first.[/yellow]")
            return
            
        try:
            df = pd.read_csv(RECRUITERS_CSV)
            if df.empty:
                console.print("[yellow]No recruiters found in the database. Run Option 3 first.[/yellow]")
                return
                
            table = Table(title="Scraped Recruiters Database (Latest 50)")
            table.add_column("Name", style="cyan")
            table.add_column("Email", style="magenta")
            table.add_column("Role", style="green")
            table.add_column("Status", style="yellow")
            table.add_column("Scraped At", style="blue")
            
            for index, row in df.tail(50).iterrows():
                table.add_row(
                    str(row.get("recruiter_name", "N/A")),
                    str(row.get("recruiter_email", "N/A")),
                    str(row.get("role", "N/A")),
                    str(row.get("email_sent_status", "N/A")),
                    str(row.get("timestamp", "N/A"))
                )
                
            console.print(table)
            console.print(f"\n[dim]Total records in database: {len(df)}[/dim]")
            
        except Exception as e:
            console.print(f"[bold red]Error reading database: {e}[/bold red]")

    def _test_customize_resume(self):
        console.print("[cyan]Running local AI Customization Test...[/cyan]")
        client_key = list(CLIENTS.keys())[0]
        client_config = CLIENTS[client_key]
        
        mock_job_description = "We are looking for a strong developer with excellent experience in Java, Spring Boot, microservices, and AWS. Must have good communication skills and handle databases like PostgreSQL."
        
        customizer = ResumeCustomizer()
        try:
            docx_path = customizer.process_and_customize(client_config["resume_template"], client_config, mock_job_description)
            console.print(f"[bold green]Success! Customized Word resume saved to:[/bold green] {docx_path}")
            console.print("[dim]You can find this file in your 'scratch/' directory.[/dim]")
        except Exception as e:
            console.print(f"[bold red]Test failed: {e}[/bold red]")

    def _interactive_send(self):
        """Processes pending recruiters from the database and dispatches emails interactively."""
        if not os.path.exists(RECRUITERS_CSV):
            console.print("[yellow]No recruiters database found. Run Scraper first.[/yellow]")
            return
            
        try:
            df = pd.read_csv(RECRUITERS_CSV)
            
            if 'email_sent_status' not in df.columns:
                df['email_sent_status'] = 'pending'
                df.to_csv(RECRUITERS_CSV, index=False)
                
            pending_mask = df['email_sent_status'] == 'pending'
            pending_records = df[pending_mask]
            
            if pending_records.empty:
                console.print("[yellow]No pending recruiters to email. All contacts have been processed.[/yellow]")
                return
                
            console.print(f"[bold green]Found {len(pending_records)} pending outreach targets.[/bold green]")
            
            customizer = ResumeCustomizer()
            gmail = GmailSender()
            
            session_processed_emails = set()
            
            for index, row in pending_records.iterrows():
                recruiter_email = row['recruiter_email']
                
                if recruiter_email in session_processed_emails or gmail.is_duplicate(recruiter_email):
                    console.print(f"[yellow]Skipping {recruiter_email}: Already contacted previously. (AI Tokens saved)[/yellow]")
                    df.loc[index, 'email_sent_status'] = 'duplicate'
                    df.to_csv(RECRUITERS_CSV, index=False)
                    continue
                    
                session_processed_emails.add(recruiter_email)
                
                job_role = row.get('role', '')
                console.print(f"\nProcessing candidate mapping for {recruiter_email} ({job_role})...")
                
                client_config = None
                for key, c_data in CLIENTS.items():
                    r_key = c_data["target_role_key"]
                    if CANDIDATE_ROLES[r_key]["primary_role"] == job_role:
                        client_config = c_data
                        break
                        
                if not client_config:
                    client_config = list(CLIENTS.values())[0]
                
                try:
                    raw_jd = str(row.get('job_description', ''))
                    
                    # 1. Trigger Gatekeeper AI Analysis
                    analysis = customizer._analyze_resume_and_jd(client_config['resume_template'], raw_jd, job_role)
                    
                    evaluation = analysis.get("evaluation", {})
                    decision = evaluation.get("decision", "REJECT")
                    score = evaluation.get("match_score", 0)
                    
                    if decision == "REJECT" or score < 75:
                        console.print(f"[bold yellow]GATEKEEPER REJECTED: {recruiter_email} | Score: {score}%[/bold yellow]")
                        console.print(f"[dim]Reason: {evaluation.get('reasoning', 'No reason provided')}[/dim]")
                        df.loc[index, 'email_sent_status'] = 'rejected_by_ai'
                        df.to_csv(RECRUITERS_CSV, index=False)
                        continue 
                        
                    console.print(f"[bold green]GATEKEEPER APPROVED: {recruiter_email} | Score: {score}%[/bold green]")
                    
                    # 2. Extract Data
                    hook = customizer.extract_keywords(raw_jd, client_config['resume_template'])
                    actual_role = customizer.extract_job_title(raw_jd, job_role)
                    
                    record_dict = row.to_dict()
                    record_dict['job_description'] = raw_jd 
                    record_dict['role'] = actual_role
                    
                    # 3. Create Custom Document (Exact String Replacements only)
                    attachment_path = customizer.process_and_customize(
                        client_config['resume_template'], 
                        client_config, 
                        raw_jd
                    )
                    
                    # 4. Dispatch Email (Standard Clean Template)
                    success = gmail.send_outreach(
                        recruiter=record_dict, 
                        candidate=client_config, 
                        hook_skills=hook, 
                        attachment_path=attachment_path
                    )
                    
                    if success:
                        df.loc[index, 'email_sent_status'] = 'sent'
                        df.to_csv(RECRUITERS_CSV, index=False)
                        console.print(f"[green]Successfully sent & logged outreach to {recruiter_email}[/green]")
                    else:
                        console.print(f"[red]Failed to send outreach to {recruiter_email}[/red]")
                        
                except Exception as e:
                    console.print(f"[red]Error processing {recruiter_email}: {e}[/red]")
                    
            console.print("\n[bold cyan]Interactive Sending Pipeline Complete.[/bold cyan]")
            
        except Exception as e:
            console.print(f"[bold red]Pipeline error: {e}[/bold red]")

    def _run_batch_mode(self):
        selected_keys = self._select_client_persona()
        console.print(f"[bold green]Initiating Automated Batch Mode for {len(selected_keys)} role(s)...[/bold green]")
        
        for client_key in selected_keys:
            client_data = CLIENTS[client_key]
            sys_logger.info(f"Processing candidate: {client_data['name']} for target: {client_data['target_role_key']}")
            
            role_key = client_data["target_role_key"]
            search_config = CANDIDATE_ROLES[role_key]
            
            console.print(f"\n[bold cyan]--- Scraping Phase: {search_config['primary_role']} ---[/bold cyan]")
            scraper = LinkedInScraper(search_config)
            records = scraper.run_scraper()
            
            for r in records:
                CSVRepository.save_recruiter(r)
                
        console.print(f"\n[bold cyan]--- Sending Phase: Initiating Outbound Emails ---[/bold cyan]")
        self._interactive_send()
            
        console.print("[bold green]Batch Mode Complete.[/bold green]")

    def _run_dice_applier(self):
        console.print("[bold green]Initiating Dice Auto-Applier...[/bold green]")
        selected_keys = self._select_client_persona()
        
        for client_key in selected_keys:
            client_data = CLIENTS[client_key]
            applier = DiceApplier(client_data)
            applier.run()

if __name__ == "__main__":
    app = AutomationOrchestrator()
    try:
        app.run()
    except KeyboardInterrupt:
        console.print("\n[yellow]Program interrupted by user. Exiting safely...[/yellow]")
        sys.exit(0)