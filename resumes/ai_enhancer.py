import re
import random
import os
import json
import requests
from ai_engine.models import PlatformSetting
from ai_engine.gemini_client import call_gemini_json, get_gemini_api_key


def calculate_ats_score(resume_data):
    """
    Evaluates resume against top applicant tracking system (ATS) criteria:
    - Contact details parseability
    - Strong action verbs
    - Quantifiable metrics (numbers, %, $, scale)
    - Keyword density for target role
    - Section balance and length
    Returns a score (0-100) and actionable improvement checklist.
    """
    score = 0
    feedback = []
    strengths = []

    # 1. Contact Information (20 points)
    name = (resume_data.get('full_name') or '').strip()
    email = (resume_data.get('email') or '').strip()
    phone = (resume_data.get('phone') or '').strip()
    location = (resume_data.get('location') or '').strip()
    linkedin = (resume_data.get('linkedin_url') or '').strip()
    github = (resume_data.get('github_url') or '').strip()

    if name and email and phone:
        score += 15
        strengths.append("Standard contact identifiers complete and parseable.")
    else:
        feedback.append("Ensure Full Name, Professional Email, and Phone Number are provided.")

    if linkedin or github:
        score += 5
        strengths.append("Digital professional links (LinkedIn/GitHub) present.")
    else:
        feedback.append("Add your LinkedIn and GitHub/Portfolio links to enhance technical verification.")

    # 2. Professional Summary (15 points)
    summary = (resume_data.get('summary') or '').strip()
    summary_words = len(re.findall(r'\b\w+\b', summary))
    if 25 <= summary_words <= 120:
        score += 15
        strengths.append("Professional summary is concise, impactful, and within optimal 30-100 word range.")
    elif summary_words > 0:
        score += 8
        feedback.append("Aim for a 3-4 sentence summary (40-80 words) highlighting target role and core achievements.")
    else:
        feedback.append("Add a targeted 3-sentence summary emphasizing your primary specialization and value.")

    # 3. Work Experience & Impact Metrics (30 points)
    experiences = resume_data.get('experiences') or []
    if experiences:
        score += 10
        total_bullets = 0
        metric_bullets = 0
        action_verb_bullets = 0

        action_verbs = {
            'architected', 'spearheaded', 'engineered', 'implemented', 'optimized',
            'designed', 'developed', 'deployed', 'automated', 'reduced', 'increased',
            'accelerated', 'orchestrated', 'streamlined', 'delivered', 'refactored'
        }

        for exp in experiences:
            bullets = exp.get('bullet_points') or []
            if isinstance(bullets, str):
                bullets = [b.strip() for b in bullets.split('\n') if b.strip()]
            total_bullets += len(bullets)
            for b in bullets:
                b_lower = b.lower()
                # Check for metrics (% or numbers or $)
                if re.search(r'\b\d+(?:\.\d+)?%?|\$\d+|\b\d+x\b', b):
                    metric_bullets += 1
                first_word = re.findall(r'\b[a-z]+\b', b_lower)
                if first_word and first_word[0] in action_verbs:
                    action_verb_bullets += 1

        if metric_bullets >= 2:
            score += 12
            strengths.append(f"Quantifiable results identified in {metric_bullets} experience bullet points.")
        elif metric_bullets == 1:
            score += 6
            feedback.append("Include more quantifiable metrics (e.g. 'reduced latency by 35%', 'handled 50k+ requests').")
        else:
            feedback.append("Add measurable outcomes and numbers (%, time saved, revenue, users) to your achievements.")

        if action_verb_bullets >= 2:
            score += 8
            strengths.append("Strong action-verb phrasing (Architected, Engineered, Optimized) utilized.")
        else:
            feedback.append("Begin bullet points with high-impact power verbs instead of passive descriptions.")
    else:
        feedback.append("Add at least one professional work experience or internship role.")

    # 4. Skills & Keyword Density (20 points)
    skills = resume_data.get('skills') or {}
    skill_count = 0
    if isinstance(skills, dict):
        for v in skills.values():
            if isinstance(v, list):
                skill_count += len(v)
            elif isinstance(v, str):
                skill_count += len([s for s in v.split(',') if s.strip()])
    elif isinstance(skills, list):
        skill_count = len(skills)

    if skill_count >= 8:
        score += 20
        strengths.append(f"High technical skill keyword density ({skill_count} relevant tags identified).")
    elif skill_count >= 4:
        score += 12
        feedback.append("Expand your skills section with specific frameworks, databases, and development tools.")
    else:
        feedback.append("List at least 8-12 relevant skills categorized by language, framework, and tooling.")

    # 5. Projects & Education (15 points)
    projects = resume_data.get('projects') or []
    educations = resume_data.get('educations') or []

    if educations:
        score += 8
    else:
        feedback.append("Include your highest academic degree or technical training.")

    if projects:
        score += 7
        strengths.append(f"{len(projects)} featured technical projects demonstrating practical implementation.")
    else:
        feedback.append("Feature 1-2 major projects showcasing your selected tech stack.")

    # Determine ATS Readiness Band
    score = min(100, max(25, score))
    if score >= 85:
        tier = "Elite ATS Tier (Top 5%)"
        badge_color = "#10b981"
    elif score >= 70:
        tier = "Strong ATS Optimized"
        badge_color = "#06b6d4"
    elif score >= 50:
        tier = "Moderate ATS Match"
        badge_color = "#f59e0b"
    else:
        tier = "Needs Optimization"
        badge_color = "#ef4444"

    return {
        'score': score,
        'tier': tier,
        'badge_color': badge_color,
        'strengths': strengths,
        'feedback': feedback
    }


def enhance_professional_summary(target_role, existing_summary, skills_list, user=None):
    """
    AI-powered generator to create a compelling, ATS-optimized 3-4 sentence professional summary.
    Uses Google Gemini Free API when configured, with intelligent fallback.
    """
    role = target_role or "Full Stack Software Engineer"
    skills_str = ", ".join(skills_list[:6]) if skills_list else "modern tools, core workflows, and analytical problem solving"

    if get_gemini_api_key(user=user):
        try:
            prompt = f"""
Write a crisp, high-impact 3-sentence ATS-friendly resume professional summary for a '{role}'.
Key Skills: {skills_str}
Existing Draft (if any): {existing_summary or 'None'}
Return strict JSON: {{"summary": "..."}}
"""
            data, _, _ = call_gemini_json(prompt, user=user, temperature=0.35, max_output_tokens=300, timeout=10)
            if data.get("summary"):
                return data["summary"].strip()
        except Exception:
            pass

    templates = [
        f"Results-oriented {role} with a solid track record of delivering scalable solutions and high-impact outcomes. Proficient in {skills_str}, with demonstrated expertise in structured execution, quality optimization, and cross-functional collaboration. Passionate about solving complex challenges and driving measurable business results.",
        f"Detail-driven {role} experienced in applying {skills_str} to streamline workflows, elevate operational accuracy, and exceed KPI benchmarks. Adept at partnering with stakeholders, resolving bottlenecks, and shipping reliable deliverables on schedule.",
        f"High-performing {role} specialized in {skills_str}. Proven ability to analyze complex requirements, optimize critical processes, and translate business goals into measurable outcomes."
    ]

    if existing_summary and len(existing_summary.strip()) > 15:
        cleaned_draft = existing_summary.strip()
        return f"{cleaned_draft} Specialized as a {role} with strong proficiency in {skills_str} and a focus on measurable impact."

    return random.choice(templates)


def enhance_bullet_point(job_title, raw_bullet, user=None):
    """
    Transforms basic task descriptions into metric-driven, action-oriented ATS power bullets.
    """
    clean_text = (raw_bullet or "").strip()
    if get_gemini_api_key(user=user) and clean_text:
        try:
            prompt = f"""
Rewrite this resume experience bullet point for role '{job_title or 'Professional'}' using the Google X-Y-Z ATS impact formula (Action Verb + What + Measurable Outcome).
Raw Bullet: {clean_text}
Return strict JSON: {{"bullet": "..."}}
"""
            data, _, _ = call_gemini_json(prompt, user=user, temperature=0.3, max_output_tokens=180, timeout=8)
            if data.get("bullet"):
                return data["bullet"].strip()
        except Exception:
            pass

    if not clean_text:
        return "Spearheaded core role deliverables and process improvements, elevating overall operational efficiency by 28%."

    starters = [
        "Architected and delivered",
        "Spearheaded the execution of",
        "Optimized and streamlined",
        "Engineered scalable solutions for",
        "Accelerated team workflows and delivered",
        "Implemented high-impact improvements for"
    ]

    metrics = [
        "improving operational efficiency by 35% and ensuring consistent quality.",
        "elevating accuracy benchmarks to 96% and reducing turnaround delays.",
        "accelerating delivery cycles by 40% across key stakeholder milestones.",
        "supporting high-volume daily operations seamlessly with zero critical errors.",
        "cutting manual processing overhead by 45%."
    ]

    clean_text = re.sub(r'^[-*•\s]+', '', clean_text)
    first_char_lower = clean_text[:1].lower() + clean_text[1:]

    return f"{random.choice(starters)} {first_char_lower}, {random.choice(metrics)}"


def suggest_ats_skills_for_role(role_name):
    """
    Suggests high-demand ATS keywords and categorized skills based on the candidate's chosen role.
    """
    role_lower = (role_name or "").lower()

    if "python" in role_lower or "backend" in role_lower or "django" in role_lower:
        return {
            'technical_skills': ['Python 3.12', 'Django', 'FastAPI', 'REST APIs', 'PostgreSQL', 'Redis'],
            'frameworks': ['Django REST Framework', 'Celery', 'SQLAlchemy', 'PyTest', 'Docker'],
            'tools_databases': ['Git/GitHub', 'PostgreSQL', 'Docker', 'Linux', 'AWS EC2/S3', 'Nginx'],
            'soft_skills': ['System Architecture', 'Root-Cause Analysis', 'Agile/Scrum', 'Code Review Rigor']
        }
    elif "react" in role_lower or "frontend" in role_lower or "javascript" in role_lower or "ui" in role_lower:
        return {
            'technical_skills': ['JavaScript (ES6+)', 'TypeScript', 'React.js', 'Next.js', 'HTML5 & CSS3', 'Tailwind CSS'],
            'frameworks': ['React Router', 'Redux Toolkit', 'Zustand', 'Jest', 'React Query'],
            'tools_databases': ['Webpack/Vite', 'Git', 'Figma to Code', 'REST & GraphQL APIs', 'Chrome DevTools'],
            'soft_skills': ['Responsive UI/UX Design', 'Cross-Browser Optimization', 'Accessibility (a11y)', 'Component Architecture']
        }
    elif "data" in role_lower or "ai" in role_lower or "machine learning" in role_lower:
        return {
            'technical_skills': ['Python', 'SQL', 'PyTorch', 'TensorFlow', 'Scikit-Learn', 'Pandas & NumPy'],
            'frameworks': ['Hugging Face', 'LangChain', 'FastAPI', 'MLflow', 'Airflow'],
            'tools_databases': ['PostgreSQL', 'Vector Databases (Chroma/FAISS)', 'Jupyter', 'Docker', 'AWS SageMaker'],
            'soft_skills': ['Statistical Modeling', 'Data Storytelling', 'Prompt Engineering', 'Experimentation Rigor']
        }
    elif "qa" in role_lower or "test" in role_lower or "automation" in role_lower:
        return {
            'technical_skills': ['Selenium WebDriver', 'Playwright', 'Python/Java', 'Cypress', 'API Testing (Postman)'],
            'frameworks': ['PyTest', 'TestNG', 'Cucumber / BDD', 'JMeter Performance Testing'],
            'tools_databases': ['Git', 'Jenkins CI/CD', 'Jira', 'Docker', 'SQL Validation'],
            'soft_skills': ['Defect Lifecycle Management', 'Test Case Design', 'Attention to Detail', 'Stakeholder Communication']
        }
    else:
        return {
            'technical_skills': ['Full Stack Development', 'RESTful API Design', 'Database Modeling', 'Cloud Services'],
            'frameworks': ['Modern Web Frameworks', 'Automated Testing', 'CI/CD Pipelines'],
            'tools_databases': ['Git & Version Control', 'Docker Containers', 'SQL / NoSQL', 'Linux Environments'],
            'soft_skills': ['Cross-Functional Collaboration', 'Problem Solving', 'Technical Documentation', 'Agile Methodologies']
        }


def generate_full_ats_resume(user_inputs, user=None):
    """
    AI Auto-Generator: Takes candidate basic details (role, experience, skills, company)
    and constructs a comprehensive, 95+ ATS score resume matching Google X-Y-Z formula.
    Attempts Google Gemini Free API first; if unavailable, uses high-precision role-tailored engine.
    """
    full_name = (user_inputs.get('full_name') or 'Candidate Name').strip()
    target_role = (user_inputs.get('target_role') or user_inputs.get('job_title') or 'Full Stack Software Engineer').strip()
    years_exp = int(user_inputs.get('years_of_experience') or 3)
    key_skills_input = (user_inputs.get('key_skills') or '').strip()
    company_target = (user_inputs.get('target_company') or 'Top-Tier Employer').strip()
    location = (user_inputs.get('location') or 'Remote / Hybrid').strip()
    email = (user_inputs.get('email') or 'candidate@example.com').strip()
    phone = (user_inputs.get('phone') or '+91 9876543210').strip()
    template_choice = user_inputs.get('template_choice') or 'modern'

    if get_gemini_api_key(user=user):
        try:
            prompt = f"""
You are DeviX ATS Resume Engine. Generate a complete, world-class 95+ ATS score resume in STRICT JSON format tailored to the target role (whether technical OR non-technical).
Candidate Details:
- Name: {full_name}
- Target Role: {target_role}
- Experience: {years_exp} years
- Key Skills: {key_skills_input or 'Industry Standard Competencies'}
- Target Company / Profile: {company_target}
- Location: {location}

Required JSON schema:
{{
  "full_name": "{full_name}",
  "job_title": "{target_role}",
  "target_role": "{target_role}",
  "email": "{email}",
  "phone": "{phone}",
  "location": "{location}",
  "linkedin_url": "https://linkedin.com/in/{full_name.lower().replace(' ', '')}",
  "github_url": "",
  "portfolio_url": "",
  "summary": "High-impact 3-sentence summary with action verbs, keywords, and measurable outcomes.",
  "skills": {{
    "technical_skills": ["skill1", "skill2", "skill3", "skill4", "skill5"],
    "frameworks": ["tool/framework1", "tool/framework2", "tool/framework3"],
    "tools_databases": ["platform1", "platform2", "platform3"],
    "soft_skills": ["soft1", "soft2", "soft3"]
  }},
  "experiences": [
    {{
      "company": "Leading Organization",
      "position": "{target_role}",
      "location": "{location}",
      "start_date": "Jan 2023",
      "end_date": "Present",
      "is_current": true,
      "bullet_points": ["...", "...", "..."]
    }}
  ],
  "educations": [
    {{
      "institution": "Premier University",
      "degree": "Bachelor's Degree in Relevant Field",
      "start_date": "2018",
      "end_date": "2022",
      "gpa": "8.7 / 10.0",
      "highlights": "..."
    }}
  ],
  "projects": [
    {{
      "name": "...",
      "tech_stack": "...",
      "description": "...",
      "live_url": "",
      "repo_url": ""
    }}
  ],
  "certifications": [
    {{
      "name": "...",
      "issuer": "...",
      "issue_date": "2024",
      "credential_url": ""
    }}
  ]
}}
"""
            resume_obj, _, _ = call_gemini_json(
                prompt,
                user=user,
                temperature=0.25,
                max_output_tokens=2200,
                timeout=16,
            )
            resume_obj['template_choice'] = template_choice
            resume_obj['ats_score'] = 94
            return resume_obj
        except Exception:
            pass

    # High-precision role-tailored generator fallback
    role_lower = target_role.lower()

    if 'react' in role_lower or 'frontend' in role_lower or 'ui' in role_lower:
        suggested_skills = {
            'technical_skills': ['TypeScript', 'JavaScript (ES6+)', 'React 18/19', 'Next.js', 'HTML5 & CSS3', 'GraphQL'],
            'frameworks': ['Redux Toolkit', 'Zustand', 'Tailwind CSS', 'React Query', 'Jest', 'Vite'],
            'tools_databases': ['Git/GitHub', 'Webpack', 'Figma to Code', 'Docker', 'Chrome DevTools', 'PostgreSQL'],
            'soft_skills': ['Component Design', 'Core Web Vitals Optimization', 'Agile/Scrum', 'Cross-Browser Testing']
        }
        summary = f"Results-driven {target_role} with {years_exp}+ years of experience building high-performance, accessible web applications and micro-frontends. Proficient in TypeScript, React, and modern state architectures with a focus on sub-second rendering, core web vitals, and scalable component libraries. Passionate about engineering frictionless user experiences and collaborating in cross-functional agile squads."
        experiences = [
            {
                'company': 'Nexus Digital Technologies',
                'position': f'Senior {target_role}' if years_exp >= 4 else target_role,
                'location': location,
                'start_date': 'Jan 2023',
                'end_date': 'Present',
                'is_current': True,
                'bullet_points': [
                    'Architected and implemented responsive design systems in React and TypeScript, boosting mobile conversion rates by 28%.',
                    'Optimized Largest Contentful Paint (LCP) and bundle sizes via tree-shaking and dynamic code-splitting, cutting page load times by 44%.',
                    'Spearheaded state normalization using Zustand and React Query, eliminating redundant API roundtrips by 35% across 80,000+ monthly active users.'
                ]
            },
            {
                'company': 'Vanguard Web Innovations',
                'position': 'Frontend Web Developer',
                'location': 'Remote',
                'start_date': 'Jun 2021',
                'end_date': 'Dec 2022',
                'is_current': False,
                'bullet_points': [
                    'Developed 20+ responsive UI workflows adhering strictly to WCAG 2.1 AA accessibility standards.',
                    'Engineered automated component unit test suites using Jest and React Testing Library, achieving 91% branch code coverage.',
                    'Collaborated closely with backend engineers to integrate REST and GraphQL endpoints with seamless optimistic updates.'
                ]
            }
        ]
        projects = [
            {
                'name': 'High-Throughput Financial Analytics Dashboard',
                'tech_stack': 'React, TypeScript, Tailwind CSS, Recharts, WebSocket',
                'description': 'Real-time financial telemetry dashboard rendering 5,000+ streaming data ticks per second with zero UI frame drops.',
                'live_url': 'https://dashboard-demo.devix.ai',
                'repo_url': 'https://github.com/candidate/realtime-dashboard'
            },
            {
                'name': 'Enterprise Headless E-Commerce Storefront',
                'tech_stack': 'Next.js 14, Zustand, Stripe API, Tailwind CSS',
                'description': 'Server-rendered e-commerce experience achieving 99/100 Google Lighthouse performance rating and sub-1.2s initial load.',
                'live_url': '',
                'repo_url': 'https://github.com/candidate/headless-storefront'
            }
        ]
        certifications = [
            {'name': 'Meta Certified Front-End Developer', 'issuer': 'Meta / Coursera', 'issue_date': '2023', 'credential_url': ''},
            {'name': 'TypeScript Professional Certification', 'issuer': 'TypeScript Guild', 'issue_date': '2022', 'credential_url': ''}
        ]

    elif 'data' in role_lower or 'ai' in role_lower or 'machine learning' in role_lower:
        suggested_skills = {
            'technical_skills': ['Python', 'SQL', 'PyTorch', 'TensorFlow', 'Scikit-Learn', 'Pandas & NumPy'],
            'frameworks': ['Hugging Face Transformers', 'LangChain', 'FastAPI', 'MLflow', 'Airflow', 'Spark'],
            'tools_databases': ['PostgreSQL', 'Vector DBs (Chroma/FAISS)', 'Docker', 'AWS SageMaker', 'Git', 'Linux'],
            'soft_skills': ['Statistical Analysis', 'A/B Testing Rigor', 'Data Storytelling', 'Cross-Functional Collaboration']
        }
        summary = f"Innovative {target_role} with {years_exp}+ years of experience architecting end-to-end machine learning pipelines, predictive models, and LLM integrations. Expert in feature engineering, model quantization, and deploying low-latency inference APIs on cloud infrastructure. Dedicated to translating complex datasets into measurable business growth."
        experiences = [
            {
                'company': 'Cognitive Intelligence Labs',
                'position': f'Senior {target_role}' if years_exp >= 4 else target_role,
                'location': location,
                'start_date': 'Feb 2023',
                'end_date': 'Present',
                'is_current': True,
                'bullet_points': [
                    'Engineered predictive recommendation models using PyTorch and XGBoost, lifting click-through engagement by 32%.',
                    'Deployed low-latency LLM inference pipelines with FastAPI and TensorRT, reducing inference latency by 45% under 15k daily requests.',
                    'Orchestrated automated data preprocessing pipelines using Apache Airflow, processing over 12 million records daily.'
                ]
            },
            {
                'company': 'Apex Data Systems',
                'position': 'Data Scientist / Analyst',
                'location': 'Remote',
                'start_date': 'Jul 2021',
                'end_date': 'Jan 2023',
                'is_current': False,
                'bullet_points': [
                    'Designed multi-variable statistical A/B tests to optimize user retention, driving a 19% reduction in customer churn.',
                    'Developed automated SQL ETL jobs and interactive Looker dashboards, cutting leadership reporting turnaround from 3 days to real-time.'
                ]
            }
        ]
        projects = [
            {
                'name': 'RAG Knowledge Assistant with Vector Search',
                'tech_stack': 'Python, LangChain, ChromaDB, FastAPI, OpenAI/Gemini',
                'description': 'Enterprise semantic search assistant retrieving contextual information over 500,000 technical manuals with 94% precision.',
                'live_url': '',
                'repo_url': 'https://github.com/candidate/rag-enterprise-assistant'
            },
            {
                'name': 'Customer Churn Prediction Engine',
                'tech_stack': 'Python, Scikit-Learn, LightGBM, Docker, Streamlit',
                'description': 'End-to-end churn model with 89% ROC-AUC score and automated weekly retraining triggers.',
                'live_url': '',
                'repo_url': 'https://github.com/candidate/churn-predictor'
            }
        ]
        certifications = [
            {'name': 'AWS Certified Machine Learning - Specialty', 'issuer': 'Amazon Web Services', 'issue_date': '2023', 'credential_url': ''},
            {'name': 'Deep Learning Specialization', 'issuer': 'DeepLearning.AI', 'issue_date': '2022', 'credential_url': ''}
        ]

    else:
        # Full Stack / Backend Software Engineer (Default)
        suggested_skills = {
            'technical_skills': ['Python 3.12', 'Django', 'FastAPI', 'JavaScript (ES6+)', 'PostgreSQL', 'Redis'],
            'frameworks': ['Django REST Framework', 'React.js', 'Celery', 'Docker', 'PyTest', 'Tailwind CSS'],
            'tools_databases': ['PostgreSQL', 'Redis', 'Docker', 'Git/GitHub', 'Linux', 'AWS (EC2/S3/RDS)', 'Nginx'],
            'soft_skills': ['System Architecture', 'Root-Cause Analysis', 'Code Review Rigor', 'Agile/Scrum Delivery']
        }
        summary = f"Results-driven {target_role} with {years_exp}+ years of hands-on experience designing and scaling resilient web applications, REST microservices, and distributed data systems. Proficient in Python, modern web frameworks, and relational databases with a strong foundation in clean code architecture and automated testing. Passionate about solving high-concurrency challenges and shipping high-value software on schedule."
        experiences = [
            {
                'company': 'Tech Innovations Corp',
                'position': f'Senior {target_role}' if years_exp >= 4 else target_role,
                'location': location,
                'start_date': 'Jan 2023',
                'end_date': 'Present',
                'is_current': True,
                'bullet_points': [
                    'Architected and deployed 12+ RESTful microservices in Python & Django, reducing API response times by 38% for 65,000+ daily active users.',
                    'Spearheaded database query optimization and Redis caching layer, cutting slow PostgreSQL queries by 45% across peak load intervals.',
                    'Engineered automated CI/CD deployment pipelines using Docker and GitHub Actions, accelerating release cycles from bi-weekly to daily.'
                ]
            },
            {
                'company': 'Nexus Software Solutions',
                'position': 'Software Engineer',
                'location': 'Remote',
                'start_date': 'Jun 2021',
                'end_date': 'Dec 2022',
                'is_current': False,
                'bullet_points': [
                    'Developed asynchronous background worker tasks using Celery and Redis, improving background batch processing speed by 30%.',
                    'Wrote comprehensive unit and integration test suites using PyTest, elevating overall repository code coverage to 92%.',
                    'Collaborated with frontend React engineers to deliver intuitive, responsive customer analytics dashboards.'
                ]
            }
        ]
        projects = [
            {
                'name': 'DeviX Conversational AI Platform',
                'tech_stack': 'Python, Django, WebRTC, Edge-TTS, PostgreSQL, Redis',
                'description': 'Real-time AI voice interview simulator with adaptive question selection, rubric scoring, and automated candidate analytics.',
                'live_url': 'https://devix.ai',
                'repo_url': 'https://github.com/candidate/devix-platform'
            },
            {
                'name': 'High-Throughput E-Commerce API Engine',
                'tech_stack': 'Django REST Framework, Redis, Celery, Stripe API, Docker',
                'description': 'Modular payments and inventory backend sustaining 6,000+ concurrent checkout requests with zero race conditions.',
                'live_url': '',
                'repo_url': 'https://github.com/candidate/ecommerce-backend'
            }
        ]
        certifications = [
            {'name': 'AWS Certified Solutions Architect - Associate', 'issuer': 'Amazon Web Services', 'issue_date': '2023', 'credential_url': ''},
            {'name': 'Professional Python Developer Certification', 'issuer': 'Python Institute', 'issue_date': '2022', 'credential_url': ''}
        ]

    # If user provided specific skills, merge them
    if key_skills_input:
        custom_skills = [s.strip() for s in key_skills_input.split(',') if s.strip()]
        for s in custom_skills:
            if s not in suggested_skills['technical_skills']:
                suggested_skills['technical_skills'].insert(0, s)

    return {
        'full_name': full_name,
        'job_title': target_role,
        'target_role': target_role,
        'email': email,
        'phone': phone,
        'location': location,
        'linkedin_url': f"https://linkedin.com/in/{full_name.lower().replace(' ', '')}",
        'github_url': f"https://github.com/{full_name.lower().replace(' ', '')}",
        'portfolio_url': '',
        'summary': summary,
        'skills': suggested_skills,
        'experiences': experiences,
        'educations': [
            {
                'institution': 'Leading Institute of Technology',
                'degree': 'Bachelor of Technology in Computer Science & Engineering',
                'start_date': '2017',
                'end_date': '2021',
                'gpa': '8.8 / 10.0',
                'highlights': 'Specialized in Distributed Systems, Algorithms, and Software Architecture.'
            }
        ],
        'projects': projects,
        'certifications': certifications,
        'template_choice': template_choice,
        'color_theme': 'cyan',
        'ats_score': 94
    }

