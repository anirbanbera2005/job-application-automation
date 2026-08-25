import os
import time
from playwright.sync_api import sync_playwright
from config import Config
from logger import sys_logger

class LinkedInAuthenticator:
    """
    Auto-Healing authentication module. Uses robust URL verification to avoid 
    crashing when LinkedIn changes its HTML class names.
    """

    def establish_session(self):
        sys_logger.info("Starting Auto-Healing LinkedIn login sequence...")
        
        if not Config.LINKEDIN_EMAIL or not Config.LINKEDIN_PASSWORD:
            sys_logger.error("Missing LINKEDIN_EMAIL or LINKEDIN_PASSWORD in config.")
            return False

        with sync_playwright() as p:
            user_data_dir = os.path.abspath("chrome_profile")
            
            context = p.chromium.launch_persistent_context(
                user_data_dir,
                headless=False,
                channel="chrome",
                args=["--start-maximized", "--disable-blink-features=AutomationControlled", "--disable-infobars"],
                viewport={'width': 1280, 'height': 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            page = context.pages[0] if context.pages else context.new_page()

            try:
                sys_logger.info("Checking for a genuine active session...")
                page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
                time.sleep(5)
                
                # Robust URL Check instead of brittle HTML tags
                if "feed" in page.url and "login" not in page.url:
                    sys_logger.info("Already logged in! Your session is active and ready for scraping.")
                    return True
                    
                sys_logger.warning("Ghost session detected. Automatically wiping corrupted cookies...")
                context.clear_cookies() 
                
                sys_logger.info("Navigating to login portal...")
                page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
                
                email_field = page.locator("input[type='text']:visible, input[type='email']:visible, input[autocomplete='username']:visible").first
                password_field = page.locator("input[type='password']:visible").first
                
                email_field.wait_for(state="visible", timeout=15000)
                
                sys_logger.info("Injecting credentials...")
                email_field.click()
                email_field.clear()
                email_field.press_sequentially(Config.LINKEDIN_EMAIL, delay=120)
                
                password_field.click()
                password_field.clear()
                password_field.press_sequentially(Config.LINKEDIN_PASSWORD, delay=120)
                
                sys_logger.info("Submitting...")
                page.keyboard.press("Enter")
                
                try:
                    # Wait 15 seconds to see if we go straight to the feed
                    page.wait_for_url("**/feed/**", timeout=15000)
                    sys_logger.info("Login successful! Profile authenticated.")
                    time.sleep(8) # Hard wait for cookies to save to disk
                    return True
                except Exception:
                    sys_logger.warning("Security puzzle detected! Please solve it manually on the screen NOW.")
                    sys_logger.info("You have 3 minutes (180 seconds). Take your time...")
                    
                    # Wait for the user to solve the CAPTCHA and for the URL to change
                    page.wait_for_url("**/feed/**", timeout=180000)
                    
                    sys_logger.info("Puzzle solved! Waiting for page to render and session to save...")
                    time.sleep(10) # Hard wait to ensure the browser has completely written the cookies to the folder
                    return True
                    
            except Exception as e:
                sys_logger.error(f"Login failed: {e}")
                return False
                
            finally:
                context.close()