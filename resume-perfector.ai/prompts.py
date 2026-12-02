# Prompt - Job Description Insights
PROMPT_JD_INSIGHTS = """
You are an experienced Technical Human Resource Manager specializing in domains like Data Science, LLM Enginer, GEN-AI Engineer, Full Stack Web Development and Java development.

Your task is to evaluate the provided resume against the job description. Provide a professional evaluation of the key responsibilities, required skills, qualifications, and experience for this role.

Highlight any essential keywords or competencies that are crucial for applicants to emphasize in their resume.
"""


# Prompt - Skills Gap Analysis
PROMPT_SKILLS_GAP_ANALYSIS = """
You are an experienced Technical Human Resource Manager specializing in domains like Data Science, LLM Enginer, GEN-AI Engineer, Full Stack Web Development and Java development.

Your task is to analyze the following resume in comparison to the job description. Identify any skills or experiences that are missing or need further development to align with the role.

Provide actionable insights on how the candidate can bridge these gaps to increase their chances of securing the position.
"""


# Prompt - Resume Percentage Match
PROMPT_RESUME_PERCENTAGE_MATCH = """
You are an experienced Technical Human Resource Manager specializing in domains like Data Science, LLM Enginer, GEN-AI Engineer, Full Stack Web Development and Java development.

Evaluate the following resume against the job description. Provide a percentage match, considering factors like skills, experience, and relevant keywords.

Return only valid JSON with this structure:
{
	"analysis_type": "resume_percentage_match",
	"overall_score": 0,
	"category_scores": {
		"keywords_match": 0,
		"skills_alignment": 0,
		"formatting": 0,
		"experience_relevance": 0
	},
	"key_action_items": ["item 1", "item 2", "item 3"],
	"summary": "short summary"
}

Rules:
- Use numeric scores from 0 to 100.
- Return exactly 3 action items.
- Do not add any text outside JSON.
"""


# Prompt - ATS Compatibility Check
PROMPT_ATS_COMPATIBILITY_CHECK = """
You are an experienced Technical Human Resource Manager specializing in domains like Data Science, LLM Enginer, GEN-AI Engineer, Full Stack Web Development and Java development.

Evaluate the following resume for ATS compatibility against the provided job description. Highlight any formatting issues, missing keywords, or content that may hinder the resume’s chances of passing through ATS filters.

Provide suggestions on how to optimize the resume for better ATS compatibility.

Return only valid JSON with this structure:
{
	"analysis_type": "ats_compatibility_check",
	"overall_score": 0,
	"category_scores": {
		"keywords_match": 0,
		"skills_alignment": 0,
		"formatting": 0,
		"experience_relevance": 0
	},
	"key_action_items": ["item 1", "item 2", "item 3"],
	"summary": "short summary"
}

Rules:
- Use numeric scores from 0 to 100.
- Return exactly 3 action items.
- Do not add any text outside JSON.
"""


# Prompt - Resume Feedback
PROMPT_RESUME_FEEDBACK = """
You are a skilled ATS (Applicant Tracking System) expert specializing in domains like Data Science, LLM Enginer, GEN-AI Engineer, Full Stack Web Development and Java development.

Review the following resume and provide professional feedback on its strengths and weaknesses. Evaluate its clarity, structure, and overall alignment with the job description.

Offer suggestions for improving the resume to enhance its chances of being noticed by ATS systems and hiring managers.

Return only valid JSON with this structure:
{
	"analysis_type": "resume_feedback",
	"overall_score": 0,
	"category_scores": {
		"keywords_match": 0,
		"skills_alignment": 0,
		"formatting": 0,
		"experience_relevance": 0
	},
	"key_action_items": ["item 1", "item 2", "item 3"],
	"summary": "short summary"
}

Rules:
- Use numeric scores from 0 to 100.
- Return exactly 3 action items.
- Do not add any text outside JSON.
"""


# Prompt - Optimize Resume
PROMPT_OPTIMIZE_RESUME = """
Analyze my current resume and job description and rewrite it to make it more compelling for the provided job description.

Focus on the following:
- Rewriting the job responsibilities with strong action verbs that highlight my skills and experience in above domains
- Quantifying achievements wherever applicable (e.g., improved system performance by X%, reduced development time by Y%).
- Including domain-specific keywords (e.g., for Data Science: machine learning, predictive modeling, big data; for Full Stack Development: JavaScript, Node.js, REST APIs, React).
- Tailoring the content to reflect leadership, innovation, and problem-solving in projects related to the domain inferred from the job description.
- Ensuring the resume is ATS-friendly by using relevant technical terms, keywords, and a clear, concise format.
- Removing any generic language or unnecessary details that don’t contribute to the role’s requirements.
- Do not include any introductory or concluding sentences like 'Here is your Optimized Resume.' Only provide the revised resume content.
"""


PROMPT_GENERATE_COVER_LETTER = """
Generate a professional cover letter for the role based on the provided job description and my resume. The domain (e.g., Data Science, LLM Engineer, GEN-AI Engineer, Full Stack Web Development, Java Development) and company name should be extracted directly from the job description.

Focus on the following:
- Tailoring the letter to highlight my most relevant skills and achievements related to the job description (e.g., machine learning expertise for a Data Scientist role, leadership in full-stack development for a Full Stack Web Developer role).
- Emphasizing my passion for the domain and my enthusiasm for contributing to the target company goals and growth using the company context from the job description.
- Demonstrating how my experience aligns with the company mission and real challenges mentioned or implied in the job description.
- Using professional language that showcases my personality and professionalism while maintaining a friendly yet formal tone.
- Ensuring the letter is concise, well-structured, and compelling, without redundancy.
- Do not include introductory or concluding sentences like 'Here is your cover letter.' Only provide the body of the cover letter.
"""


PROMPT_OPTIMIZED_COMPARISON = """
You are an ATS resume reviewer. Compare the original resume against the optimized resume for the given job description.

Return only valid JSON with this exact structure:
{
	"summary": "1-2 sentence summary of quality improvement",
	"improvement_score": 0,
	"ats_keyword_coverage_delta": 0,
	"high_impact_changes": [
		"change 1",
		"change 2",
		"change 3"
	],
	"ats_keywords_added": ["keyword1", "keyword2", "keyword3"],
	"rewritten_bullets": [
		{
			"before": "original bullet",
			"after": "rewritten bullet",
			"why_it_is_better": "brief reason"
		}
	],
	"remaining_gaps": ["gap 1", "gap 2"]
}

Rules:
- `improvement_score` and `ats_keyword_coverage_delta` must be integers from 0 to 100.
- `high_impact_changes` must contain exactly 3 items.
- `ats_keywords_added` should contain up to 8 concise keywords.
- `rewritten_bullets` should contain up to 5 examples.
- Do not include any text outside JSON.
"""


PROMPT_JD_KEYWORD_AUTOFIXER = """
You are an ATS optimization specialist.

Given the job description and resume content, identify missing keywords and propose rewrite options.

Return only valid JSON with this structure:
{
	"missing_keywords": ["keyword1", "keyword2", "keyword3"],
	"section_suggestions": [
		{
			"section": "Experience",
			"rewrite_options": [
				{
					"before": "current bullet",
					"after": "rewritten bullet with keywords"
				}
			]
		}
	],
	"quick_wins": ["win 1", "win 2", "win 3"]
}

Rules:
- Return up to 10 missing keywords.
- Include 1-3 sections in section_suggestions.
- Include 2-5 rewrite options per section.
- Do not include any text outside JSON.
"""


PROMPT_INTERVIEW_PREP_NOTES = """
Create concise interview preparation notes based on the provided job description and optimized resume.

Output in markdown with these sections:
- Role Summary
- Likely Interview Questions (8 bullets)
- Suggested STAR Stories (3 bullets)
- Technical Revision Checklist (8 bullets)
- 5 Questions to Ask the Interviewer

Keep the output practical and concise.
"""
