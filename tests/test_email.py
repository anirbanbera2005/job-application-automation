import pytest
from unittest.mock import patch, MagicMock
from gmail_sender import GmailSender
from email.message import EmailMessage

@pytest.fixture
def mock_candidate():
    return {
        "name": "Jane Doe",
        "email": "jane@example.com",
        "location": "Dallas, TX",
        "relocation": "Yes",
        "work_auth": "US Citizen",
        "availability": "Immediate",
        "experience": "5 Years",
        "phone": "555-1234"
    }

@pytest.fixture
def mock_recruiter():
    return {
        "recruiter_name": "Bob Smith",
        "recruiter_email": "bob@hiring.com",
        "role": "Java Developer",
        "post_url": "http://link"
    }

def test_build_message(mock_candidate, mock_recruiter):
    sender = GmailSender()
    # Assuming the PDF doesn't exist, it handles it gracefully in the builder
    msg = sender.build_message(mock_recruiter, mock_candidate, "Java, Spring", "dummy.pdf")
    
    assert isinstance(msg, EmailMessage)
    assert msg['Subject'] == "Java Developer - Jane Doe (C2C) - Java, Spring"
    assert msg['To'] == "bob@hiring.com"
    assert msg['Cc'] == "jane@example.com"

@patch('gmail_sender.smtplib.SMTP')
@patch('gmail_sender.CSVRepository.save_history')
@patch('gmail_sender.os.path.exists')
@patch('gmail_sender.pd.read_csv')
def test_send_outreach_success(mock_read_csv, mock_exists, mock_save, mock_smtp, mock_candidate, mock_recruiter):
    # Simulate not a duplicate
    mock_exists.return_value = False
    
    mock_server_instance = MagicMock()
    mock_smtp.return_value = mock_server_instance
    
    sender = GmailSender()
    
    # Mock time.sleep to speed up tests
    with patch('gmail_sender.time.sleep'):
        result = sender.send_outreach(mock_recruiter, mock_candidate, "Java", "dummy.pdf")
        
    assert result == True
    mock_server_instance.send_message.assert_called_once()
    mock_server_instance.quit.assert_called_once()
    mock_save.assert_called_once()