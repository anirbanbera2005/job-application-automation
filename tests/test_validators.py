import pytest
from validators import JobValidator

def test_extract_emails():
    text = "Contact me at recruiter@agency.com and hr@company.net for details."
    emails = JobValidator.extract_emails(text)
    assert len(emails) == 2
    assert "recruiter@agency.com" in emails

def test_is_usa_job_rejection():
    text = "We are hiring a developer in Pune, India for a remote role."
    assert JobValidator.is_usa_job(text) == False

def test_is_usa_job_acceptance():
    text = "Looking for a React developer in Dallas, TX."
    assert JobValidator.is_usa_job(text) == True

def test_is_bench_spam():
    text = "I am marketing my consultant. On my bench, 10 years experience."
    assert JobValidator.is_bench_spam(text) == True