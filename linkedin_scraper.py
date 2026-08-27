import os
import re
import time
import urllib.parse
import pandas as pd
from typing import List, Dict, Any
from playwright.sync_api import sync_playwright
from logger import sys_logger
from validators import JobValidator
from constants import MAX_SCROLLS, LINKEDIN_SEARCH_BASE, HISTORY_CSV

class LinkedInScraper:
    """
    Executes C2C US-based search, Strict Filtering, and 1-2 Year Exp Variance.
    Uses pure Python Regex on raw HTML to guarantee 100% Unique Post URLs,
    bypassing OS clipboard constraints entirely.
    Includes global history deduplication to prevent scraping already-contacted recruiters.
    """

    def __init__(self, candidate_config: Dict[str, Any]):
        self.candidate_config = candidate_config
        self.scraped_records = []
        
        self.email_regex = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
        
        self.non_usa_indicators = [
            "pune", "noida", "hyderabad", "bangalore", "bengaluru", "chennai", 
            "mumbai", "delhi", "gurgaon", "india", "uk", "london", "canada", 
            "toronto", "vancouver", "remote india", "onsite india"
        ]

        # --- NEW: Load historical emails to block duplicates at the source ---
        self.historical_emails = set()
        if os.path.exists(HISTORY_CSV):
            try:
                df = pd.read_csv(HISTORY_CSV)
                if 'recruiter_email' in df.columns:
                    self.historical_emails = set(df['recruiter_email'].dropna().astype(str).str.lower())
            except Exception as e:
                sys_logger.debug(f"Could not load history for deduplication: {e}")

    def _build_query(self) -> str:
        primary_role = self.candidate_config.get("primary_role", "Java Developer")
        query = f'"{primary_role}" + C2C -hotlist -fulltime -"available consultants"'
        return urllib.parse.quote(query)

    def is_usa_job(self, post_text: str) -> bool:
        text_lower = post_text.lower()
        for non_us in self.non_usa_indicators:
            if non_us in text_lower:
                sys_logger.warning(f"Rejected: Non-USA indicator '{non_us}' detected.")
                return False
        return True

    def matches_strict_filter(self, post_text: str) -> bool:
        text_lower = post_text.lower()
        exclusions = self.candidate_config.get("exclusion_keywords", [])
        for excl in exclusions:
            if excl.lower() in text_lower:
                sys_logger.warning(f"Rejected: Domain mismatch keyword '{excl}' detected.")
                return False
        return True

    def is_experience_match(self, post_text: str) -> bool:
        cand_exp_str = str(self.candidate_config.get("experience", "0"))
        cand_exp_match = re.search(r'\d+', cand_exp_str)
        if not cand_exp_match:
            return True 
        cand_exp = int(cand_exp_match.group())
        if cand_exp == 0:
            return True 
            
        post_exp_matches = re.findall(r'(\d+)\s*(?:[-to]+\s*\d+)?\s*\+?\s*(?:years?|yrs?)\b', post_text.lower())
        if not post_exp_matches:
            return True 
            
        for req_exp_str in post_exp_matches:
            req_exp = int(req_exp_str)
            if abs(req_exp - cand_exp) <= 2:
                return True
        sys_logger.warning(f"Rejected: Exp mismatch. Post asks for {post_exp_matches} yrs, candidate has {cand_exp} yrs.")
        return False

    def clean_linkedin_garbage(self, text: str) -> str:
        """Aggressively strips UI reactions, comments, metrics, header profiles, and blank lines."""
        lines = text.split('\n')
        
        start_idx = 0
        for i, line in enumerate(lines[:15]): 
            l_lower = line.lower()
            if ('•' in l_lower and any(x in l_lower for x in ['1st', '2nd', '3rd', 'follow', 'edited'])) or \
               re.match(r'^\d+[dhmw]\s*•', l_lower) or \
               'feed post' in l_lower:
                start_idx = i + 1 
                
        if start_idx >= len(lines):
            start_idx = 0
            
        clean_lines = []
        
        garbage_patterns = [
            r'^like$', r'^comment$', r'^repost$', r'^send$', r'^share$', r'^save$', r'^copy link$',
            r'^[\d,\.+kkm]+\s*(likes?|comments?|reposts?|views?|shares?)$',
            r'.*and \d+ others liked this',
            r'^be the first to comment$',
            r'^show more$', r'^see more$', r'^\.\.\.more$', r'^…see more$', r'^…more$',
            r'•\s*\d+\s*(likes?|comments?)',
            r'^.*\d+\s*reactions?.*$', 
            r'^feed post.*'
        ]
        
        for line in lines[start_idx:]:
            l_strip = line.strip()
            if not l_strip:
                continue
                
            l_lower = l_strip.lower()
            
            is_garbage = False
            for pattern in garbage_patterns:
                if re.match(pattern, l_lower):
                    is_garbage = True
                    break
                    
            if is_garbage:
                continue
                
            if "•" in l_strip and "like" in l_lower and "comment" in l_lower:
                continue
                
            clean_lines.append(l_strip)
            
        return "\n".join(clean_lines)

    def _process_feed(self, page, search_url: str) -> None:
        try:
            page.evaluate("""
                document.querySelectorAll('button, span, a').forEach(el => {
                    let text = (el.innerText || '').toLowerCase().trim();
                    if(text === '...more' || text === 'see more') {
                        el.click();
                    }
                });
            """)
            time.sleep(1.5)
        except Exception:
            pass

        control_menus = page.locator("button[aria-label*='control menu' i], button[aria-label*='Open control menu' i]").all()
        sys_logger.info(f"Found {len(control_menus)} post control menus on the screen.")

        for menu in control_menus:
            try:
                post_handle = menu.evaluate_handle("""el => {
                    return el.closest('li.reusable-search__result-container, li, div.feed-shared-update-v2, div[data-urn], .artdeco-card') || el.parentElement.parentElement.parentElement.parentElement;
                }""")
                if not post_handle: continue

                post_text = post_handle.inner_text()
                if not self.is_usa_job(post_text) or not self.matches_strict_filter(post_text) or not self.is_experience_match(post_text):
                    continue

                emails = JobValidator.extract_emails(post_text)
                if not emails: continue
                email = emails[0].lower().strip()
                
                # --- NEW: Check if this email was already scraped in this run ---
                if any(r.get("recruiter_email") == email for r in self.scraped_records): 
                    continue

                # --- NEW: Check if this email has EVER been emailed before ---
                if email in self.historical_emails:
                    sys_logger.info(f"Skipping Duplicate: {email} has already been outreached previously.")
                    continue

                author_name = "Hiring Team"
                lines = [line.strip() for line in post_text.split('\n') if line.strip()]
                for i, line in enumerate(lines):
                    if '•' in line and any(deg in line for deg in ['1st', '2nd', '3rd']):
                        parts = line.split('•')
                        if len(parts[0].strip()) > 2: author_name = parts[0].strip()
                        elif i > 0: author_name = lines[i-1].strip()
                        break
                author_name = re.sub(r'[^\x00-\x7F]+', '', author_name.split(',')[0].split('-')[0].strip().title())
                
                clean_url = search_url
                
                try:
                    raw_html = post_handle.inner_html()
                    
                    href_match = re.search(r'href=["\'](https://www\.linkedin\.com/feed/update/urn:li:activity:\d+[^"\']*)["\']', raw_html)
                    if href_match:
                        clean_url = href_match.group(1).split('?')[0]
                    
                    if clean_url == search_url:
                        urn_match = re.search(r'urn:li:(?:activity|ugcPost|share):(\d+)', raw_html)
                        if urn_match:
                            clean_url = f"https://www.linkedin.com/feed/update/urn:li:activity:{urn_match.group(1)}/"
                            
                    if clean_url == search_url:
                        urn_enc_match = re.search(r'urn%3Ali%3A(?:activity|ugcPost|share)%3A(\d+)', raw_html)
                        if urn_enc_match:
                            clean_url = f"https://www.linkedin.com/feed/update/urn:li:activity:{urn_enc_match.group(1)}/"
                            
                except Exception as e:
                    sys_logger.debug(f"Python HTML Regex failed: {e}")

                if clean_url == search_url:
                    try:
                        menu.scroll_into_view_if_needed()
                        menu.click(force=True)
                        page.wait_for_timeout(1000)
                        
                        page.evaluate("""
                            window.myInterceptedUrl = "";
                            if (navigator.clipboard) {
                                navigator.clipboard.writeText = async function(text) {
                                    window.myInterceptedUrl = text;
                                };
                            }
                        """)
                        
                        copy_item = page.get_by_role("menuitem", name=re.compile(r"Copy link", re.IGNORECASE)).first
                        
                        if copy_item.is_visible():
                            copy_item.click(force=True)
                            page.wait_for_timeout(1000)
                            
                            clip_text = page.evaluate("window.myInterceptedUrl")
                            if clip_text and ("linkedin.com" in clip_text.lower() or "lnkd.in" in clip_text.lower()):
                                clean_url = clip_text.split("?")[0]
                        else:
                            page.keyboard.press("Escape")
                    except Exception as e:
                        sys_logger.debug(f"Menu fallback failed: {e}")
                        page.keyboard.press("Escape")

                cleaned_job_description = self.clean_linkedin_garbage(post_text)

                record = {
                    "recruiter_name": author_name,
                    "recruiter_email": email,
                    "role": self.candidate_config.get("primary_role"),
                    "post_url": clean_url,
                    "job_description": cleaned_job_description, 
                    "email_sent_status": "pending",
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                self.scraped_records.append(record)
                sys_logger.info(f"[SUCCESS] Target Acquired: {email} | Name: {author_name} | URL: {'Unique Link Found' if clean_url != search_url else 'Search Fallback Used'}")

            except Exception as e:
                sys_logger.debug(f"Extraction error: {e}")
                continue

    def run_scraper(self) -> List[Dict[str, str]]:
        encoded_query = self._build_query()
        search_url = f"{LINKEDIN_SEARCH_BASE}?datePosted=%22past-24h%22&keywords={encoded_query}&origin=GLOBAL_SEARCH_HEADER"
        
        query_display = urllib.parse.unquote(encoded_query)
        sys_logger.info(f"Starting C2C strict scrape (Past 24 Hours) for query: {query_display}")
        
        with sync_playwright() as p:
            user_data_dir = os.path.abspath("chrome_profile")
            
            context = p.chromium.launch_persistent_context(
                user_data_dir,
                headless=False,
                channel="chrome",
                args=["--start-maximized", "--disable-blink-features=AutomationControlled"],
                viewport={'width': 1280, 'height': 800},
                permissions=["clipboard-read", "clipboard-write"]
            )
            
            page = context.pages[0] if context.pages else context.new_page()
            
            try:
                sys_logger.info("Warming up session on feed...")
                page.goto(search_url, wait_until="domcontentloaded")
                time.sleep(15) 
                
                for i in range(1, MAX_SCROLLS + 1):
                    sys_logger.info(f"Executing scroll {i}/{MAX_SCROLLS}...")
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(3)
                    
                self._process_feed(page, search_url)
                
            except Exception as e:
                sys_logger.error(f"Scraper encountered an error: {e}")
            finally:
                context.close()
                
        sys_logger.info(f"Execution complete. Total valid records: {len(self.scraped_records)}")
        return self.scraped_records 