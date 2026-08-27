import re

# File Paths
SESSION_FILE = "session.json"
RECRUITERS_CSV = "recruiters.csv"
HISTORY_CSV = "email_sent_history.csv"
DICE_HISTORY_CSV = "dice_application_history.csv"
SCRATCH_DIR = "scratch"
LOGS_DIR = "logs"
CLIENTS_DIR = "clients"
REPORTS_DIR = "reports"
ANALYTICS_DIR = "analytics"

# LinkedIn Configuration
LINKEDIN_SEARCH_BASE = "https://www.linkedin.com/search/results/content/"
LINKEDIN_GEO_URN = "103644278"  # United States
MAX_SCROLLS = 6  # Enforced scroll limit

# Networking & SMTP Configuration
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT_STARTTLS = 587  #
SMTP_PORT_SSL = 465       #
IMAP_HOST = "imap.gmail.com"
IMAP_PORT_SSL = 993       #

EMAIL_SEND_DELAY = 3.0  # Seconds to sleep between dispatches to avoid throttling
FOLLOW_UP_HOURS = 24    # Follow up once when no reply is recorded after 24 hours

# Regex Extraction Patterns
# Strict regex to extract emails cleanly from whitespace-separated text nodes
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9.%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

# Filtering Strict Arrays
NON_USA_INDICATORS = [
    "pune", "noida", "hyderabad", "bangalore", "bengaluru", "chennai", 
    "mumbai", "delhi", "gurgaon", "india", "uk", "london", "canada", "toronto", 
    "vancouver", "remote india", "onsite india"
]  #

USA_INDICATORS = [
    "usa", "united states", "remote us", "remote usa", "tx", "ca", "ny", 
    "fl", "wa", "dallas", "austin", "chicago", "new york", "california", "texas","remote"
]

BENCH_EXCLUSIONS = [
    "on my bench", "candidate available", "marketing my consultant", 
    "our bench", "looking for c2c requirements", "bench resources"
]  #

# Tech Keywords Hook Matching Array
JD_KEYWORDS = [
    "Java", "Python", "React", "Angular", "Vue", "Node.js", "Spring Boot", 
    "Microservices", "AWS", "Azure", "GCP", "Kubernetes", "Docker", "SQL", 
    "PostgreSQL", "MongoDB", "NoSQL", "CI/CD", "Jenkins", "Terraform", 
    "Kafka", "RabbitMQ", "Redis", "Elasticsearch", "GraphQL", "REST API",
    "Snowflake", "Databricks", "Spark", "Hadoop", "Scala", "C++", "C#",
    ".NET", "TypeScript", "JavaScript", "Golang", "Rust", "Swift", "Kotlin"
]
