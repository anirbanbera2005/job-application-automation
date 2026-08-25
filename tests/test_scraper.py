import pytest
from unittest.mock import patch, MagicMock
from linkedin_scraper import LinkedInScraper

@pytest.fixture
def candidate_config():
    return {
        "primary_role": "Java Developer",
        "search_roles": ["Java Developer"],
        "exclusion_keywords": ["bench"]
    }

@patch('linkedin_scraper.os.path.exists')
@patch('linkedin_scraper.sync_playwright')
def test_scraper_run_no_session(mock_playwright, mock_exists, candidate_config):
    # Simulate missing session.json
    mock_exists.return_value = False
    scraper = LinkedInScraper(candidate_config)
    results = scraper.run_scraper()
    assert results == []

@patch('linkedin_scraper.os.path.exists')
@patch('linkedin_scraper.sync_playwright')
def test_scraper_build_query(mock_playwright, mock_exists, candidate_config):
    scraper = LinkedInScraper(candidate_config)
    query = scraper._build_query()
    assert "Java%20Developer" in query
    assert "C2C" in query

@patch('linkedin_scraper.JobValidator.extract_emails')
@patch('linkedin_scraper.JobValidator.validate_post')
def test_process_feed_logic(mock_validate, mock_extract, candidate_config):
    scraper = LinkedInScraper(candidate_config)
    mock_extract.return_value = ["test@recruiter.com"]
    mock_validate.return_value = True
    
    # Mocking Playwright Page objects
    mock_page = MagicMock()
    mock_card = MagicMock()
    mock_card.inner_text.return_value = "Hiring a Java Developer in USA. Email me at test@recruiter.com"
    
    # Simulate locating cards
    mock_page.locator().all.return_value = [mock_card]
    
    # Mock clipboard extraction to return a fake URL
    with patch.object(scraper, '_extract_url_via_clipboard', return_value="https://linkedin.com/in/test"):
        scraper._process_feed(mock_page)
        
    assert len(scraper.scraped_records) == 1
    assert scraper.scraped_records[0]["recruiter_email"] == "test@recruiter.com"
    assert scraper.scraped_records[0]["role"] == "Java Developer"