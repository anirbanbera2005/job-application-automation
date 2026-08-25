class EmailTemplates:
    """
    Manages structured email templates for first-person direct candidate outreach.
    Format is based precisely on standard C2C Submission Details.
    """

    OUTREACH_SUBJECT = "Submission : {role} - open for relocation - {candidate_name}"
    
    OUTREACH_HTML = """
    <html>
    <body style="font-family: Arial, Helvetica, sans-serif; line-height: 1.5; color: #222222; font-size: 13px;">
        <p>Dear {recruiter_name},</p>
        
        <p>I came across your posting for a <strong>{role}</strong> position and am writing to express my strong interest. The technical environment aligns perfectly with my background, and I would welcome the opportunity to be considered.</p>
        
        <p>Please find my submission details below for your review:</p>
        
        <p>--- SUBMISSION DETAILS ---<br>
        &bull; Candidate Name: {candidate_name}<br>
        &bull; Applied Role: {role}<br>
        &bull; Total Experience: {experience}<br>
        &bull; Phone / Contact: {phone}<br>
        &bull; Email Address: <a href="mailto:{email}" style="color: #1155cc; text-decoration: underline;">{email}</a><br>
        &bull; Current Location: {location}<br>
        &bull; Relocation: {relocation}<br>
        &bull; Work Authorization: {work_auth}<br>
        &bull; Availability: {availability}<br>
        &bull; Rate / Compensation: Negotiable<br>
        &bull; LinkedIn Profile: <a href="https://{linkedin}" style="color: #1155cc; text-decoration: underline;">https://{linkedin}</a></p>
        
        <p>I have attached my highly tailored resume for your review. Are you available for a brief call sometime this week to discuss this requirement? Thank you for your time and consideration; I look forward to hearing from you.</p>
        
        <p>Best regards,<br>
        {candidate_name}<br>
        Phone: {phone} | Email: <a href="mailto:{email}" style="color: #1155cc; text-decoration: underline;">{email}</a><br>
        LinkedIn: <a href="https://{linkedin}" style="color: #1155cc; text-decoration: underline;">https://{linkedin}</a></p>
        
        <p style="color: #888888;">-------------------------</p>
        
        <div style="font-size: 11px; color: #555555; line-height: 1.4;">
            <p style="margin-bottom: 4px;">Referenced Job Description / Snippet:<br>
            {job_description}</p>
            
            <p>Role Reference:<br>
            - LinkedIn Post URL: <a href="{post_url}" style="color: #1155cc; text-decoration: underline;">{post_url}</a></p>
        </div>
    </body>
    </html>
    """

    OUTREACH_PLAIN = """
Dear {recruiter_name},

I came across your posting for a {role} position and am writing to express my strong interest. The technical environment aligns perfectly with my background, and I would welcome the opportunity to be considered.

Please find my submission details below for your review:

--- SUBMISSION DETAILS ---
• Candidate Name: {candidate_name}
• Applied Role: {role}
• Total Experience: {experience}
• Phone / Contact: {phone}
• Email Address: {email}
• Current Location: {location}
• Relocation: {relocation}
• Work Authorization: {work_auth}
• Availability: {availability}
• Rate / Compensation: Negotiable
• LinkedIn Profile: https://{linkedin}

I have attached my highly tailored resume for your review. Are you available for a brief call sometime this week to discuss this requirement? Thank you for your time and consideration; I look forward to hearing from you.

Best regards,
{candidate_name}
Phone: {phone} | Email: {email}
LinkedIn: https://{linkedin}

-------------------------

Referenced Job Description / Snippet:
{job_description}

Role Reference:
- LinkedIn Post URL: {post_url}
"""

    FOLLOWUP_HTML = """
    <html>
    <body style="font-family: Arial, Helvetica, sans-serif; line-height: 1.5; color: #222222; font-size: 13px;">
        <p>Dear {recruiter_name},</p>
        
        <p>I am following up on my previous submission regarding the <strong>{role}</strong> position. {ai_value_prop}</p>
        
        <p>I've re-attached my updated resume for your convenience. Please let me know if this requirement is still active and if you have 5 minutes this week for a brief introductory discussion.</p>
        
        <p>Best regards,<br>
        {candidate_name}<br>
        Phone: {phone} | Email: <a href="mailto:{email}" style="color: #1155cc; text-decoration: underline;">{email}</a></p>
    </body>
    </html>
    """

    FOLLOWUP_PLAIN = """
Dear {recruiter_name},

I am following up on my previous submission regarding the {role} position. {ai_value_prop}

I've re-attached my updated resume for your convenience. Please let me know if this requirement is still active and if you have 5 minutes this week for a brief introductory discussion.

Best regards,

{candidate_name}
Phone: {phone} | Email: {email}
"""