class AIPrompts:
    """
    Manages strict prompts for AI API generation, enforcing JSON outputs and formatting rules.
    """
    
    SYSTEM_INSTRUCTION = """
    You are an expert technical recruiter and resume evaluator. Your task is to evaluate a candidate's fit for a job and subtly tailor their presentation.
    You MUST output valid, parseable JSON only. Do not include markdown blocks like ```json or ```.
    """

    RESUME_TAILOR_PROMPT = """
    CRITICAL RULE: DO NOT FABRICATE SKILLS. The Candidate's Original Resume is the SOURCE OF TRUTH.
    You must NEVER assume the candidate possesses a skill simply because it appears in the JD.

    Original Resume Text (Source of Truth):
    {resume_text}
    
    Job Description (JD):
    {job_description}
    
    Instructions:
    1. Evaluate the candidate's exact technical match to the JD. Assign a 'match_score' from 0 to 100.
    2. If the score is 75 or higher, set 'decision' to "APPROVE". Otherwise, set it to "REJECT".
    3. Provide a brief 1-sentence 'reasoning' for your decision.
    4. Write a 'tailored_summary' (1 to 2 sentences max) highlighting ONLY their genuinely matching skills. It must be professional and direct.
    5. Extract a comma-separated string of 'optimized_skills_string' representing the top 3-5 technical skills they possess that match the JD.
    6. Every skill in 'optimized_skills_string' must appear in BOTH the Original Resume Text and the Job Description. Use the original wording and do not add synonyms or inferred skills.
    
    Return EXACTLY this JSON structure (no markdown, no backticks, just raw JSON):
    {{
      "evaluation": {{
        "match_score": 85,
        "decision": "APPROVE",
        "reasoning": "Strong overlap in backend Java development and cloud infrastructure."
      }},
      "customized_resume": {{
        "tailored_summary": "Results-driven professional with extensive experience building scalable solutions tailored to...",
        "optimized_skills_string": "Java, Spring Boot, AWS, Microservices"
      }}
    }}
    """
    
    VALUE_PROP_PROMPT = """
    Job Description:
    {job_description}
    
    Candidate Skills:
    {skills}
    
    Write a single, highly concise, 1-to-2 sentence value proposition directly linking the candidate's core skills to the job description requirements for a follow-up email.
    Do not use introductory phrases. Output just the sentence.
    """

    UNIVERSAL_JD_PROMPT = """
You are an expert AI Job Description Extraction Engine. Your task is to extract 100% of the important recruitment-related information from a job posting while removing all unnecessary content.

Output Format Requirements:
Return the extracted details in a clean, vertical format exactly like the following (omit sections that have no data):

JOB SUMMARY
Job Title: 
Company: 
Location: 
Work Mode: 
Employment Type: 
Experience: 
Recruiter Name: 
Recruiter Email: 
Job Link: 

REQUIRED SKILLS
- [Skill 1]
- [Skill 2]

Raw Job Description:
{job_description}
"""
