import pytest
import pandas as pd
from datetime import datetime
from unittest.mock import patch, MagicMock
from imap_reply_detector import IMAPReplyDetector

@patch('imap_reply_detector.imaplib.IMAP4_SSL')
@patch('imap_reply_detector.CSVRepository.update_history_status')
@patch('imap_reply_detector.os.path.exists')
@patch('imap_reply_detector.pd.read_csv')
def test_check_replies_detects_match(mock_read_csv, mock_exists, mock_update, mock_imap):
    # Setup Fake DB
    mock_exists.return_value = True
    fake_db = pd.DataFrame([
        {"recruiter_email": "recruiter@hiring.com", "replied": 0, "message_id": "123", "timestamp": "2026-01-01 10:00:00"}
    ])
    mock_read_csv.return_value = fake_db
    
    # Setup Fake IMAP Server
    mock_mail = MagicMock()
    mock_imap.return_value = mock_mail
    mock_mail.search.return_value = ("OK", [b'1'])
    
    # Fake email header response
    fake_header = b"From: Bob <recruiter@hiring.com>\r\nIn-Reply-To: <123>\r\n\r\n"
    mock_mail.fetch.return_value = ("OK", [(b'1 (BODY[HEADER.FIELDS (FROM IN-REPLY-TO)])', fake_header)])
    
    detector = IMAPReplyDetector()
    detector.check_replies()
    
    # Assert DB was updated because email matched
    mock_update.assert_called_once_with(
        email="recruiter@hiring.com",
        message_id="123",
        updates={"replied": 1}
    )


@patch('imap_reply_detector.imaplib.IMAP4_SSL')
@patch('imap_reply_detector.IMAPReplyDetector._load_and_heal_db')
def test_get_since_date_uses_oldest_unreplied(mock_load, mock_imap):
    mock_load.return_value = pd.DataFrame([
        {"recruiter_email": "recruiter@hiring.com", "replied": 0, "message_id": "123", "timestamp": "2026-06-15 08:00:00"},
        {"recruiter_email": "recruiter@hiring.com", "replied": 0, "message_id": "456", "timestamp": "2026-06-10 12:00:00"},
        {"recruiter_email": "other@hiring.com", "replied": 1, "message_id": "789", "timestamp": "2026-06-01 09:00:00"}
    ])

    detector = IMAPReplyDetector()
    since_date = detector._get_since_date()

    assert since_date == "09-Jun-2026"


@patch('imap_reply_detector.imaplib.IMAP4_SSL')
@patch('imap_reply_detector.IMAPReplyDetector._load_and_heal_db')
@patch('imap_reply_detector.datetime')
def test_get_since_date_defaults_to_30_days(mock_datetime, mock_load, mock_imap):
    mock_load.return_value = pd.DataFrame(columns=IMAPReplyDetector()._load_and_heal_db().columns)
    mock_datetime.now.return_value = datetime(2026, 6, 30)
    mock_datetime.timedelta = __import__('datetime').timedelta

    detector = IMAPReplyDetector()
    since_date = detector._get_since_date()

    assert since_date == "31-May-2026"


@patch('imap_reply_detector.imaplib.IMAP4_SSL')
@patch('imap_reply_detector.IMAPReplyDetector._get_since_date', return_value="12-Jun-2026")
@patch('imap_reply_detector.os.path.exists')
@patch('imap_reply_detector.pd.read_csv')
def test_check_replies_uses_since_search_query(mock_read_csv, mock_exists, mock_since, mock_imap):
    mock_exists.return_value = True
    fake_db = pd.DataFrame([
        {"recruiter_email": "recruiter@hiring.com", "replied": 0, "message_id": "123", "timestamp": "2026-01-01 10:00:00"}
    ])
    mock_read_csv.return_value = fake_db

    mock_mail = MagicMock()
    mock_imap.return_value = mock_mail
    mock_mail.search.return_value = ("OK", [b'1'])
    mock_mail.fetch.return_value = ("OK", [(b'1 (BODY[HEADER.FIELDS (FROM IN-REPLY-TO)])', b"From: Bob <recruiter@hiring.com>\r\nIn-Reply-To: <123>\r\n\r\n")])

    detector = IMAPReplyDetector()
    detector.check_replies()

    mock_mail.search.assert_called_once_with(None, '(SINCE "12-Jun-2026")')


@patch('imap_reply_detector.imaplib.IMAP4_SSL')
@patch('imap_reply_detector.CSVRepository.update_history_status')
@patch('imap_reply_detector.os.path.exists')
@patch('imap_reply_detector.pd.read_csv')
def test_check_replies_matches_in_reply_to(mock_read_csv, mock_exists, mock_update, mock_imap):
    mock_exists.return_value = True
    fake_db = pd.DataFrame([
        {"recruiter_email": "recruiter@hiring.com", "replied": 0, "message_id": "<abc123>", "timestamp": "2026-01-01 10:00:00"}
    ])
    mock_read_csv.return_value = fake_db

    mock_mail = MagicMock()
    mock_imap.return_value = mock_mail
    mock_mail.search.return_value = ("OK", [b'1'])

    fake_header = b"From: Bob <recruiter@hiring.com>\r\nIn-Reply-To: <abc123>\r\n\r\n"
    mock_mail.fetch.return_value = ("OK", [(b'1 (BODY[HEADER.FIELDS (FROM IN-REPLY-TO)])', fake_header)])

    detector = IMAPReplyDetector()
    detector.check_replies()

    mock_update.assert_called_once_with(
        email="recruiter@hiring.com",
        message_id="<abc123>",
        updates={"replied": 1}
    )