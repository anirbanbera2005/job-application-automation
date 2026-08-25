"""
Client configuration registry mapping candidate profiles to outreach rules.
"""

# Define target roles and exclusions for mapping
GLOBAL_EXCLUSIONS = [
    "clearance", "secret", "citizens only", "w2 only", "no c2c", "no corp to corp", 
    "no h1b", "no h1-b", "usc/gc only", "green card only", "us citizen only", 
    "no third party", "no agencies", "looking for a new role", "looking for a job", 
    "actively looking", "hire me", "my resume", "available for new opportunities",
    "open to work"
]

CANDIDATE_ROLES = {
    # Ganesh's Roles
    "java_backend": {"primary_role": "Java Developer", "search_roles": ["Java", "Backend", "Spring Boot", "Microservices"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "java_fullstack": {"primary_role": "Java Full Stack Developer", "search_roles": ["Java", "React", "Node.js", "AWS", "Full Stack"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "senior_software_engineer": {"primary_role": "Senior Software Engineer", "search_roles": ["Senior Java", "AWS", "Kafka", "Distributed Systems"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "senior_backend_engineer": {"primary_role": "Senior Backend Engineer", "search_roles": ["Senior Backend", "Java", "Microservices", "API"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "senior_fullstack_engineer": {"primary_role": "Senior Full Stack Engineer", "search_roles": ["Senior Full Stack", "Java", "React", "AWS"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "staff_software_engineer": {"primary_role": "Staff/Senior Software Engineer - Microservices Platform", "search_roles": ["Staff Engineer", "Microservices", "Java", "Platform"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "microservices_developer": {"primary_role": "Microservices Developer", "search_roles": ["Microservices", "Java", "Backend", "API"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "spring_boot_developer": {"primary_role": "Spring Boot Developer", "search_roles": ["Spring Boot", "Java", "Microservices", "Backend"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    
    # Abzal's Roles
    "business_analyst": {"primary_role": "Business Analyst", "search_roles": ["Business Analyst", "BA"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "data_analyst": {"primary_role": "Data Analyst", "search_roles": ["Data Analyst", "DA"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "business_systems_analyst": {"primary_role": "Business Systems Analyst", "search_roles": ["Business Systems Analyst", "BSA"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "bi_analyst": {"primary_role": "BI Analyst", "search_roles": ["BI Analyst", "Business Intelligence"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "business_intelligence_analyst": {"primary_role": "Business Intelligence Analyst", "search_roles": ["Business Intelligence Analyst"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "reporting_analyst": {"primary_role": "Reporting Analyst", "search_roles": ["Reporting Analyst"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "it_business_analyst": {"primary_role": "IT Business Analyst", "search_roles": ["IT Business Analyst", "IT BA"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "technical_business_analyst": {"primary_role": "Technical Business Analyst", "search_roles": ["Technical Business Analyst"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "systems_analyst": {"primary_role": "Systems Analyst", "search_roles": ["Systems Analyst"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "senior_data_analyst": {"primary_role": "Senior Data Analyst", "search_roles": ["Senior Data Analyst", "Sr Data Analyst"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "senior_business_analyst": {"primary_role": "Senior Business Analyst", "search_roles": ["Senior Business Analyst", "Sr BA"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "salesforce_business_analyst": {"primary_role": "Salesforce Business Analyst", "search_roles": ["Salesforce Business Analyst", "Salesforce BA"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "servicenow_business_analyst": {"primary_role": "ServiceNow Business Analyst", "search_roles": ["ServiceNow Business Analyst", "ServiceNow BA"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "erp_business_analyst": {"primary_role": "ERP Business Analyst", "search_roles": ["ERP Business Analyst", "ERP BA"], "exclusion_keywords": GLOBAL_EXCLUSIONS},
    "risk_analyst": {"primary_role": "Risk Analyst", "search_roles": ["Risk Analyst"], "exclusion_keywords": GLOBAL_EXCLUSIONS}
}

# Define specific candidate identities and file references
CLIENTS = {
    # GANESH PICHIKA
    "ganesh_java_backend": {
        "name": "Ganesh Pichika", "email": "ganeshp.ksgr@gmail.com", "phone": "405-476-8475",
        "linkedin": "www.linkedin.com/in/ganeshpichika", "location": "Dallas, TX", "relocation": "Yes",
        "work_auth": "H-1B (I-140 Approved)", "availability": "Immediate", "experience": "10 Years",
        "target_role_key": "java_backend", "resume_template": "clients/Ganesh_Pichika_Resume.docx"
    },
    "ganesh_java_fullstack": {
        "name": "Ganesh Pichika", "email": "ganeshp.ksgr@gmail.com", "phone": "405-476-8475",
        "linkedin": "www.linkedin.com/in/ganeshpichika", "location": "Dallas, TX", "relocation": "Yes",
        "work_auth": "H-1B (I-140 Approved)", "availability": "Immediate", "experience": "10 Years",
        "target_role_key": "java_fullstack", "resume_template": "clients/Ganesh_Pichika_Resume.docx"
    },
    "ganesh_senior_engineer": {
        "name": "Ganesh Pichika", "email": "ganeshp.ksgr@gmail.com", "phone": "405-476-8475",
        "linkedin": "www.linkedin.com/in/ganeshpichika", "location": "Dallas, TX", "relocation": "Yes",
        "work_auth": "H-1B (I-140 Approved)", "availability": "Immediate", "experience": "10 Years",
        "target_role_key": "senior_software_engineer", "resume_template": "clients/Ganesh_Pichika_Resume.docx"
    },
    "ganesh_senior_backend": {
        "name": "Ganesh Pichika", "email": "ganeshp.ksgr@gmail.com", "phone": "405-476-8475",
        "linkedin": "www.linkedin.com/in/ganeshpichika", "location": "Dallas, TX", "relocation": "Yes",
        "work_auth": "H-1B (I-140 Approved)", "availability": "Immediate", "experience": "10 Years",
        "target_role_key": "senior_backend_engineer", "resume_template": "clients/Ganesh_Pichika_Resume.docx"
    },
    "ganesh_senior_fullstack": {
        "name": "Ganesh Pichika", "email": "ganeshp.ksgr@gmail.com", "phone": "405-476-8475",
        "linkedin": "www.linkedin.com/in/ganeshpichika", "location": "Dallas, TX", "relocation": "Yes",
        "work_auth": "H-1B (I-140 Approved)", "availability": "Immediate", "experience": "10 Years",
        "target_role_key": "senior_fullstack_engineer", "resume_template": "clients/Ganesh_Pichika_Resume.docx"
    },
    "ganesh_staff_engineer": {
        "name": "Ganesh Pichika", "email": "ganeshp.ksgr@gmail.com", "phone": "405-476-8475",
        "linkedin": "www.linkedin.com/in/ganeshpichika", "location": "Dallas, TX", "relocation": "Yes",
        "work_auth": "H-1B (I-140 Approved)", "availability": "Immediate", "experience": "10 Years",
        "target_role_key": "staff_software_engineer", "resume_template": "clients/Ganesh_Pichika_Resume.docx"
    },
    "ganesh_microservices": {
        "name": "Ganesh Pichika", "email": "ganeshp.ksgr@gmail.com", "phone": "405-476-8475",
        "linkedin": "www.linkedin.com/in/ganeshpichika", "location": "Dallas, TX", "relocation": "Yes",
        "work_auth": "H-1B (I-140 Approved)", "availability": "Immediate", "experience": "10 Years",
        "target_role_key": "microservices_developer", "resume_template": "clients/Ganesh_Pichika_Resume.docx"
    },
    "ganesh_spring_boot": {
        "name": "Ganesh Pichika", "email": "ganeshp.ksgr@gmail.com", "phone": "405-476-8475",
        "linkedin": "www.linkedin.com/in/ganeshpichika", "location": "Dallas, TX", "relocation": "Yes",
        "work_auth": "H-1B (I-140 Approved)", "availability": "Immediate", "experience": "10 Years",
        "target_role_key": "spring_boot_developer", "resume_template": "clients/Ganesh_Pichika_Resume.docx"
    },
    
    # ABZAL RAHIMA KOWSAR MOHAMMAD
    "abzal_business_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "business_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_data_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "data_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_business_systems_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "business_systems_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_bi_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "bi_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_business_intelligence_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "business_intelligence_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_reporting_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "reporting_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_it_business_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "it_business_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_technical_business_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "technical_business_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_systems_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "systems_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_senior_data_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "senior_data_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_senior_business_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "senior_business_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_salesforce_business_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "salesforce_business_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_servicenow_business_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "servicenow_business_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_erp_business_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "erp_business_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    },
    "abzal_risk_analyst": {
        "name": "Abzal Rahima Kowsar Mohammad", "email": "abzal.mod@gmail.com", "phone": "5515800701",
        "linkedin": "www.linkedin.com/in/abzal-m-15609a332", "location": "111 Mulberry Street, Newark, 07102", "relocation": "Yes",
        "work_auth": "STEM OPT valid till 02/14/2027", "availability": "Immediately", "experience": "4 Years",
        "target_role_key": "risk_analyst", "resume_template": "clients/Abzal_Mohammad_Resume.docx"
    }
}