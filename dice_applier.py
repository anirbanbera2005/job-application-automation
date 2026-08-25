import os
import re
import time
import urllib.parse
from playwright.sync_api import sync_playwright
from config import Config
from logger import sys_logger
from client_config import CANDIDATE_ROLES

class DiceApplier:
    """
    Automates job applications directly on Dice.com using Playwright.
    Enforces Strict Search, Exclusion Keywords, Experience Upper-Limits, 
    and Location (Dallas, TX, USA). Handles the modern Dice Application Wizard,
    H1 Visa selection, and two-step mid-application Re-Authentication prompts.
    """

    def __init__(self, candidate_config):
        self.candidate = candidate_config
        self.email = Config.DICE_EMAIL
        self.password = Config.DICE_PASSWORD

    def _resolve_role(self) -> str:
        """Resolves the primary role title from candidate config or role registry."""
        role = self.candidate.get("primary_role")
        if not role:
            role_key = self.candidate.get("target_role_key")
            if role_key and role_key in CANDIDATE_ROLES:
                role = CANDIDATE_ROLES[role_key].get("primary_role")
        return role or "Java Developer"

    def is_experience_match(self, job_text: str) -> bool:
        """
        Validates that the job's requested experience is below the candidate's 
        total experience + a 4-year upper limit buffer.
        """
        cand_exp_str = str(self.candidate.get("experience", "0"))
        cand_exp_match = re.search(r'\d+', cand_exp_str)
        if not cand_exp_match:
            return True 
            
        cand_exp = int(cand_exp_match.group())
        if cand_exp == 0:
            return True 
            
        max_allowed_exp = cand_exp + 4
            
        post_exp_matches = re.findall(
            r'(?:requires?|minimum|at least)?\s*(\d+)\s*(?:[-to]+\s*\d+)?\s*\+?\s*(?:years?|yrs?)\b', 
            job_text.lower()
        )
        if not post_exp_matches:
            return True 
            
        for req_exp_str in post_exp_matches:
            req_exp = int(req_exp_str)
            if req_exp <= max_allowed_exp:
                return True
                
        sys_logger.warning(f"Rejected: Exp mismatch. Post asks for {post_exp_matches} yrs, limit is {max_allowed_exp}.")
        return False

    def _extract_job_urls(self, page) -> list:
        """Extracts unique job links using multi-selector fallbacks for modern Dice markup."""
        selectors = [
            "a[data-cy='card-title-link']",
            "a.card-title-link",
            "a[id^='job-title-']",
            "a[href*='/job-detail/']",
            "a[href*='/jobs/detail/']",
            "dhi-search-card a.title-link",
            "[data-testid='job-title-link']"
        ]
        
        found_urls = []
        for selector in selectors:
            try:
                elements = page.locator(selector).all()
                for el in elements:
                    href = el.get_attribute("href")
                    if href:
                        clean_url = href.split("?")[0]
                        full_url = "https://www.dice.com" + clean_url if clean_url.startswith("/") else clean_url
                        if full_url not in found_urls and ("job-detail" in full_url or "jobs/detail" in full_url):
                            found_urls.append(full_url)
            except Exception:
                continue

        return found_urls

    def _poll_js_click(self, page, timeout=10) -> bool:
        """Aggressively pierces Dice's custom Shadow DOMs to find Easy Apply."""
        script = """
        () => {
            let dhiBtn = document.querySelector('dhi-s-apply-button');
            if (dhiBtn && dhiBtn.shadowRoot) {
                let btn = dhiBtn.shadowRoot.querySelector('button');
                if (btn) { btn.click(); return true; }
            }
            function findAndClick(root) {
                let nodes = Array.from(root.querySelectorAll('*'));
                for (let node of nodes) {
                    if (node.shadowRoot) {
                        if (findAndClick(node.shadowRoot)) return true;
                    }
                    let text = (node.textContent || "").trim();
                    if (/(Apply Now|Easy Apply|Apply with Dice)/i.test(text) && text.length < 25) {
                        let tag = node.tagName.toUpperCase();
                        if (tag.includes('BUTTON') || tag === 'A' || tag.includes('DHI')) {
                            let style = window.getComputedStyle(node);
                            if (style.display !== 'none' && style.visibility !== 'hidden') {
                                node.click();
                                return true;
                            }
                        }
                    }
                }
                return false;
            }
            return findAndClick(document);
        }
        """
        start = time.time()
        while time.time() - start < timeout:
            try:
                if page.evaluate(script):
                    return True
            except Exception:
                pass
            time.sleep(1)
        return False

    def run(self):
        if not self.email or not self.password:
            sys_logger.error("DICE_EMAIL or DICE_PASSWORD not found in config. Please add them to your .env file.")
            return

        role = self._resolve_role()
        query = f"{role} C2C"
        encoded_query = urllib.parse.quote(query)
        encoded_location = urllib.parse.quote("Dallas, TX, USA")
        
        resume_path = os.path.abspath(self.candidate.get("resume_template", ""))
        sys_logger.info(f"Starting Dice Auto-Applier for '{query}' in Dallas, TX, USA...")

        with sync_playwright() as p:
            user_data_dir = os.path.abspath("chrome_profile_dice")
            context = p.chromium.launch_persistent_context(
                user_data_dir,
                headless=False,
                channel="chrome",
                args=["--start-maximized", "--disable-blink-features=AutomationControlled"],
                viewport={'width': 1280, 'height': 800}
            )
            
            page = context.pages[0] if context.pages else context.new_page()

            try:
                # 1. Login sequence
                page.goto("https://www.dice.com/dashboard/login", wait_until="domcontentloaded")
                time.sleep(3)
                
                email_input = page.locator("input[name='email'], input[type='email']").first
                if email_input.is_visible():
                    sys_logger.info("Executing Dice login sequence...")
                    email_input.fill(self.email)
                    page.keyboard.press("Enter")
                    time.sleep(3)
                    
                    pwd_input = page.locator("input[name='password'], input[type='password']").first
                    if pwd_input.is_visible():
                        pwd_input.fill(self.password)
                        page.keyboard.press("Enter")
                        try:
                            page.wait_for_url("**/dashboard**", timeout=15000)
                            sys_logger.info("Dice login successful!")
                        except Exception:
                            sys_logger.info("Login submitted; proceeding to search...")
                else:
                    sys_logger.info("Active Dice session detected.")

                # 2. Location-Restricted Easy-Apply Search URL (Dallas, TX, USA)
                search_url = f"https://www.dice.com/jobs?q={encoded_query}&location={encoded_location}&radius=30&radiusUnit=mi&page=1&pageSize=20&filters.isEasyApply=true"
                page.goto(search_url, wait_until="domcontentloaded")
                time.sleep(6)

                job_urls = self._extract_job_urls(page)
                sys_logger.info(f"Found {len(job_urls)} 'Easy Apply' jobs for {role} in Dallas, TX, USA.")

                applied_count = 0
                for i, job_url in enumerate(job_urls[:15]):
                    new_page = None
                    try:
                        sys_logger.info(f"Opening Job {i+1}/{min(15, len(job_urls))} in a new tab: {job_url}")
                        new_page = context.new_page()
                        new_page.goto(job_url, wait_until="domcontentloaded")
                        
                        # 3. Validate Exclusions and Experience limits
                        new_page.locator("body").wait_for(state="visible", timeout=10000)
                        job_text = new_page.locator("body").inner_text()
                        
                        exclusions = self.candidate.get("exclusion_keywords", [])
                        if any(excl.lower() in job_text.lower() for excl in exclusions):
                            sys_logger.warning("Rejected: Exclusion keyword detected in job description.")
                            new_page.close()
                            continue

                        if not self.is_experience_match(job_text):
                            new_page.close()
                            continue
                        
                        # 4. Target Easy Apply button
                        apply_clicked = False
                        
                        try:
                            btn = new_page.get_by_role("button", name=re.compile(r"Easy Apply|Apply Now|Apply with Dice", re.IGNORECASE)).first
                            if btn.is_visible(timeout=3000):
                                btn.click(force=True)
                                apply_clicked = True
                        except Exception:
                            pass
                            
                        if not apply_clicked:
                            apply_clicked = self._poll_js_click(new_page, timeout=5)

                        if apply_clicked:
                            # --- TWO-STEP RE-AUTHENTICATION INTERCEPTOR ---
                            time.sleep(4) 
                            
                            # Step 1: Check for Email Input
                            try:
                                modal_email = new_page.locator("input[type='email'], input[name='email']").first
                                if modal_email.is_visible(timeout=2000):
                                    sys_logger.info("Dice re-auth: Email prompt detected. Injecting...")
                                    modal_email.fill(self.email)
                                    time.sleep(0.5)
                                    new_page.keyboard.press("Enter")
                                    time.sleep(2) # Wait for transition to password screen
                            except Exception:
                                pass 
                            
                            # Step 2: Check for Password Input (can appear alone if email is remembered)
                            try:
                                modal_pass = new_page.locator("input[type='password'], input[name='password']").first
                                if modal_pass.is_visible(timeout=3000):
                                    sys_logger.info("Dice re-auth: Password prompt detected. Injecting...")
                                    modal_pass.fill(self.password)
                                    time.sleep(0.5)
                                    
                                    sign_in_btn = new_page.locator("button:has-text('Sign In'), button:has-text('Sign in')").first
                                    if sign_in_btn.is_visible():
                                        sign_in_btn.click(force=True)
                                    else:
                                        new_page.keyboard.press("Enter")
                                        
                                    sys_logger.info("Re-authentication submitted.")
                                    time.sleep(3) # Wait for login to process
                            except Exception:
                                pass 
                            # ----------------------------------------------
                            
                            sys_logger.info("Waiting for Application Wizard to load...")
                            wizard_loaded = False
                            try:
                                new_page.locator("button:has-text('Next'), button:has-text('Submit')").first.wait_for(state="visible", timeout=15000)
                                wizard_loaded = True
                            except Exception:
                                sys_logger.warning("Wizard failed to load within 15 seconds. Might be a third-party application. Skipping.")
                                
                            if wizard_loaded:
                                # 5. Application Wizard Multi-Step Loop
                                for step in range(8):
                                    time.sleep(2)
                                    
                                    # A. Check for Submit (Final Step)
                                    submit_btn = new_page.locator("button:has-text('Submit')").first
                                    if submit_btn.is_visible():
                                        submit_btn.click(force=True)
                                        sys_logger.info(f"[SUCCESS] Application successfully submitted for job {i+1}!")
                                        applied_count += 1
                                        time.sleep(4)
                                        break
                                        
                                    # B. Handle Resume Upload Step
                                    if new_page.locator("xpath=//*[contains(text(), 'Upload your resume') or contains(text(), 'Resume & Cover Letter')]").count() > 0:
                                        try:
                                            file_input = new_page.locator("input[type='file']").first
                                            file_input.wait_for(state="attached", timeout=3000)
                                            if os.path.exists(resume_path):
                                                sys_logger.info(f"Uploading fixed PDF resume: {os.path.basename(resume_path)}")
                                                file_input.set_input_files(resume_path)
                                                time.sleep(2)
                                        except Exception as e:
                                            sys_logger.debug(f"Resume upload skipped or failed: {e}")

                                    # C. Handle Additional Information (Work Auth & City)
                                    if new_page.locator("xpath=//label[contains(., 'Work Authorization') or contains(., 'city of residence')]").count() > 0:
                                        sys_logger.info("Filling Questionnaire (H1 Visa / Location)...")
                                        
                                        # 1. Select "Have H1 Visa"
                                        try:
                                            auth_lbl = new_page.locator("xpath=//label[contains(., 'Work Authorization')]")
                                            if auth_lbl.count() > 0:
                                                auth_dropdown = new_page.locator("xpath=(//label[contains(., 'Work Authorization')]/following::button | //label[contains(., 'Work Authorization')]/following::input)[1]")
                                                if auth_dropdown.is_visible():
                                                    auth_dropdown.click(force=True)
                                                    time.sleep(1)
                                                    new_page.locator("xpath=//*[contains(text(), 'Have H1 Visa')]").last.click(force=True)
                                                    time.sleep(1)
                                        except Exception as e:
                                            sys_logger.debug(f"Work auth dropdown issue: {e}")
                                            
                                        # 2. Type "Dallas, TX, USA"
                                        try:
                                            city_lbl = new_page.locator("xpath=//label[contains(., 'city of residence')]")
                                            if city_lbl.count() > 0:
                                                city_input = new_page.locator("xpath=(//label[contains(., 'city of residence')]/following::input)[1]")
                                                if city_input.is_visible():
                                                    city_input.fill("Dallas, TX, USA")
                                                    time.sleep(2) 
                                                    city_input.press("ArrowDown")
                                                    time.sleep(0.5)
                                                    city_input.press("Enter")
                                        except Exception as e:
                                            sys_logger.debug(f"City input issue: {e}")

                                    # D. Proceed to Next
                                    next_btn = new_page.locator("button:has-text('Next')").first
                                    if next_btn.is_visible():
                                        next_btn.click(force=True)
                                        continue
                                    
                                    # Break loop if stuck or finished
                                    if not submit_btn.is_visible():
                                        sys_logger.warning("No Next or Submit button found on this step. Aborting wizard.")
                                        break
                                        
                        else:
                            sys_logger.info("Job already applied to or requires third-party apply. Skipping.")
                            
                    except Exception as e:
                        sys_logger.error(f"Failed to process job {i+1}: {e}")
                    finally:
                        if new_page and not new_page.is_closed():
                            new_page.close()

                sys_logger.info(f"Finished applying for {role}. Total submitted: {applied_count}")
                
            except Exception as e:
                sys_logger.error(f"Dice Automation encountered a fatal error: {e}")
            finally:
                context.close()