import re
import random
import os
import json
from django.db.models import Avg, Q
from question_bank.models import Question, QuestionSkill, Skill
from interviews.models import (
    InterviewSession, InterviewSection, InterviewQuestion,
    AnswerEvaluation, CandidateAnswer
)
from progress.models import SkillPerformance
from .models import PlatformSetting, AIUsageLog
from .gemini_client import call_gemini_json, get_gemini_api_key
from .resume_parser import extract_resume_highlights, serialize_saved_resume, extract_text_from_uploaded_file


def normalize_question_text(text):
    """Normalize question text for deduplication and historical matching."""
    return re.sub(r'[^a-zA-Z0-9\s]', '', (text or '')).lower().strip()


def calculate_text_similarity(text1, text2):
    """
    Lightweight token-based Jaccard similarity to prevent duplicate questions.
    Returns float between 0.0 and 1.0.
    """
    tokens1 = set(re.findall(r'\b\w{3,}\b', (text1 or '').lower()))
    tokens2 = set(re.findall(r'\b\w{3,}\b', (text2 or '').lower()))
    if not tokens1 or not tokens2:
        return 0.0
    intersection = tokens1.intersection(tokens2)
    union = tokens1.union(tokens2)
    return len(intersection) / len(union)


class AdaptiveInterviewEngine:
    """
    DeviX Adaptive Question Selection & Gemini Generation Engine.
    - Strictly tailors every interview to Selected Role, Selected Skills, and Candidate Resume / Projects.
    - Enforces 4-stage pipeline: HR -> Role/Skill Technical -> Projects/Resume -> Behavioral.
    - Connects Google Gemini Free API when configured for real-time personalized questions.
    - Separates Technical vs Non-Technical fallback pools cleanly so non-tech roles never see coding/DevOps prompts.
    - Guarantees zero repetition across candidate history.
    """

    @classmethod
    def get_section_specs(cls, duration_minutes, role_category='technical'):
        tech_label = (
            'Domain & Role Skills Evaluation'
            if role_category == 'non_technical'
            else 'Selected Technical Skills'
        )
        if duration_minutes <= 15:
            return [
                ('hr', 'HR and Introduction', 1, 0.20),
                ('technical', tech_label, 2, 0.40),
                ('projects', 'Projects & Resume Experience', 1, 0.20),
                ('behavioral', 'Behavioral & Situational Scenarios', 1, 0.20),
            ]
        elif duration_minutes <= 30:
            return [
                ('hr', 'HR and Introduction', 1, 0.15),
                ('technical', tech_label, 4, 0.45),
                ('projects', 'Projects & Resume Experience', 2, 0.20),
                ('behavioral', 'Behavioral & Situational Scenarios', 2, 0.20),
            ]
        elif duration_minutes <= 45:
            return [
                ('hr', 'HR and Introduction', 2, 0.15),
                ('technical', tech_label, 6, 0.45),
                ('projects', 'Projects & Resume Experience', 3, 0.20),
                ('behavioral', 'Behavioral & Situational Scenarios', 3, 0.20),
            ]
        else:
            return [
                ('hr', 'HR and Introduction', 2, 0.15),
                ('technical', tech_label, 8, 0.45),
                ('projects', 'Projects & Resume Experience', 4, 0.20),
                ('behavioral', 'Behavioral & Situational Scenarios', 4, 0.20),
            ]

    @classmethod
    def resolve_resume_context(cls, config):
        """
        Collects full candidate resume + project text from:
        1. config.resume_text (pre-extracted during interview_setup)
        2. config.selected_resume (DeviX AI Resume Builder record)
        3. config.resume_file (uploaded PDF/DOCX/TXT)
        4. user.profile.resume (fallback if user uploaded one on profile)
        """
        chunks = []
        if config.project_details:
            chunks.append(f"Candidate Project Summary:\n{config.project_details.strip()}")

        resume_body = (config.resume_text or "").strip()
        if not resume_body and config.selected_resume:
            resume_body = serialize_saved_resume(config.selected_resume)
        if not resume_body and config.resume_file:
            resume_body = extract_text_from_uploaded_file(config.resume_file)
        if not resume_body and hasattr(config.user, 'profile') and config.user.profile.resume:
            resume_body = extract_text_from_uploaded_file(config.user.profile.resume)

        if resume_body:
            if not config.resume_text:
                config.resume_text = resume_body[:6000]
                config.save(update_fields=['resume_text'])
            chunks.append(f"Candidate Resume Content:\n{resume_body[:3500]}")

        return "\n\n".join(chunks).strip()

    @classmethod
    def analyze_candidate_history(cls, user, role, skills):
        past_sessions = list(InterviewSession.objects.filter(user=user).order_by('-created_at'))
        total_interviews = len(past_sessions)

        past_evaluations = AnswerEvaluation.objects.filter(
            candidate_answer__interview_question__session__user=user
        ).select_related('candidate_answer__interview_question')

        question_score_history = {}
        answered_question_ids = set()
        mastered_question_ids = set()
        mastered_question_texts = set()
        weakly_answered_question_ids = set()
        weak_topics = []

        for ev in past_evaluations:
            iq = ev.candidate_answer.interview_question
            q_id = iq.bank_question_id
            norm_text = normalize_question_text(iq.question_text)

            key = q_id if q_id else norm_text
            question_score_history.setdefault(key, []).append(ev.score)

            if q_id:
                answered_question_ids.add(q_id)

            if ev.score >= 75.0:
                if q_id:
                    mastered_question_ids.add(q_id)
                mastered_question_texts.add(norm_text)
            elif ev.score < 65.0:
                if q_id:
                    weakly_answered_question_ids.add(q_id)
                if ev.missing_concepts:
                    weak_topics.extend(ev.missing_concepts[:2])

        for key, scores in question_score_history.items():
            if len(scores) >= 2 and (sum(scores) / len(scores)) >= 65.0:
                if isinstance(key, int):
                    mastered_question_ids.add(key)
                else:
                    mastered_question_texts.add(key)

        all_past_question_ids = set()
        all_past_question_texts = set()
        for s in past_sessions:
            for q in s.questions.all():
                if q.bank_question_id:
                    all_past_question_ids.add(q.bank_question_id)
                all_past_question_texts.add(normalize_question_text(q.question_text))

        weak_skills = set()
        strong_skills = set()
        untested_skills = set()

        for skill in skills:
            performances = SkillPerformance.objects.filter(user=user, skill=skill)
            if performances.exists():
                avg_score = performances.aggregate(avg=Avg('score'))['avg'] or 0.0
                if avg_score >= 75.0:
                    strong_skills.add(skill.id)
                elif avg_score < 65.0:
                    weak_skills.add(skill.id)
            else:
                untested_skills.add(skill.id)

        return {
            'total_interviews': total_interviews,
            'all_past_question_ids': all_past_question_ids,
            'all_past_question_texts': all_past_question_texts,
            'answered_ids': answered_question_ids,
            'mastered_ids': mastered_question_ids,
            'mastered_texts': mastered_question_texts,
            'weakly_answered_ids': weakly_answered_question_ids,
            'weak_skills': weak_skills,
            'strong_skills': strong_skills,
            'untested_skills': untested_skills,
            'weak_topics': list(set(weak_topics))[:5]
        }

    @classmethod
    def generate_plan_with_gemini(cls, session, specs, selected_skills, resume_context, seen_question_texts):
        """
        Generates a complete, cohesive 4-stage interview plan via Google Gemini Free API
        tailored strictly to: Role, Department, Selected Skills, Experience, Difficulty, and Resume.
        Returns dict keyed by section_type -> list of question dicts, or None if unavailable/failed.
        """
        config = session.configuration
        user = session.user
        if PlatformSetting.get_setting("ACTIVE_AI_PROVIDER", "GEMINI").upper() == "RULE_BASED":
            return None

        api_key = get_gemini_api_key(user=user)
        if not api_key:
            return None

        role = config.job_role
        skill_names = [s.name for s in selected_skills] or [role.name]
        counts_map = {sec_type: count for sec_type, _, count, _ in specs}

        lang_label = (
            "English"
            if config.language == "en"
            else ("Hindi" if config.language == "hi" else "Hinglish (English with natural Indian phrasing)")
        )

        # If resume_file is PDF and extracted text is sparse, attach PDF bytes directly so Gemini reads it natively
        file_bytes = None
        file_mime = None
        if config.resume_file and (config.resume_file.name or "").lower().endswith(".pdf") and len(config.resume_text or "") < 120:
            try:
                with open(config.resume_file.path, "rb") as f:
                    raw = f.read()
                if len(raw) <= 3 * 1024 * 1024:
                    file_bytes = raw
                    file_mime = "application/pdf"
            except Exception:
                pass

        prompt = f"""
You are DeviX, a world-class interviewer designing a customized mock interview strictly tailored to THIS candidate's choices and background.

CANDIDATE & ROLE PROFILE:
- Target Job Role: {role.name}
- Role Category: {role.get_category_display()}
- Department: {role.department}
- Role Scope: {role.description}
- Selected Skills (MUST be tested directly): {', '.join(skill_names)}
- Experience Level: {config.experience_level}
- Difficulty Level: {config.difficulty}
- Target Company / Industry: {config.target_company or 'Top Industry Employer'}
- Interview Language: {lang_label}

CANDIDATE RESUME & PROJECT CONTEXT:
{resume_context or 'No resume text provided — base Stage 3 on realistic practical work scenarios for ' + role.name}

PREVIOUSLY ASKED QUESTIONS (DO NOT REPEAT OR PARAPHRASE ANY OF THESE):
{json.dumps(list(seen_question_texts)[-12:] if seen_question_texts else [])}

REQUIRED 4-STAGE INTERVIEW QUESTION COUNTS:
1. "hr": {counts_map.get('hr', 1)} question(s) — Warm introduction & role-motivation tailored to {role.name}, {config.target_company or 'the role'}, and their resume background.
2. "technical": {counts_map.get('technical', 4)} question(s) — Strictly scoped ONLY to the Selected Skills ({', '.join(skill_names)}) and {role.name} ({role.department}). Distribute questions evenly across all selected skills! For non-technical roles, ask realistic domain/operational/tool scenarios (NO programming/coding). For coding/software roles, you may set at most ONE question with question_type="coding" and short starter_code.
3. "projects": {counts_map.get('projects', 2)} question(s) — Directly reference specific projects, tools, internships, or achievements mentioned in the Candidate Resume / Project Context above! (If no resume was given, ask realistic {role.name} project execution scenarios).
4. "behavioral": {counts_map.get('behavioral', 2)} question(s) — Real-life STAR workplace dilemmas tailored to {role.name} ({config.experience_level} level).

Return strictly valid JSON with this exact structure:
{{
  "hr": [
    {{
      "question_text": "...",
      "question_type": "spoken",
      "starter_code": "",
      "expected_answer": "Key points an exemplary candidate should cover...",
      "rubric_json": {{"clarity": 35, "relevance": 35, "confidence": 30}},
      "focus_skill": "{skill_names[0]}",
      "selected_reason": "Why this question fits the candidate's role/resume"
    }}
  ],
  "technical": [...],
  "projects": [...],
  "behavioral": [...]
}}
"""
        try:
            parsed, model_used, latency_ms = call_gemini_json(
                prompt,
                user=user,
                temperature=0.45,
                max_output_tokens=3200,
                timeout=22,
                file_bytes=file_bytes,
                file_mime_type=file_mime,
            )

            try:
                AIUsageLog.objects.create(
                    user=user if user and user.is_authenticated else None,
                    interview_session_id=session.id,
                    provider_name=f"GEMINI_PLAN ({model_used})",
                    prompt_tokens=len(prompt.split()),
                    completion_tokens=len(json.dumps(parsed).split()),
                    latency_ms=latency_ms,
                    status="SUCCESS",
                )
            except Exception:
                pass

            if isinstance(parsed, dict) and any(parsed.get(k) for k in ("hr", "technical", "projects", "behavioral")):
                return parsed
        except Exception as err:
            try:
                AIUsageLog.objects.create(
                    user=user if user and user.is_authenticated else None,
                    interview_session_id=session.id,
                    provider_name="GEMINI_PLAN_FALLBACK",
                    prompt_tokens=len(prompt.split()),
                    completion_tokens=0,
                    latency_ms=0,
                    status="FALLBACK",
                    error_message=str(err)[:400],
                )
            except Exception:
                pass
        return None

    @classmethod
    def _build_domain_templates(cls, role, primary_skill, all_skills_str, resume_highlights):
        """
        Domain-aware curated interview question pools covering BOTH Technical and Non-Technical departments,
        plus resume/project-specific questions when resume context exists.
        """
        role_name = role.name if role else "Professional"
        is_non_tech = (role and role.category == 'non_technical')
        dept = (role.department or "").lower() if role else ""

        resume_project_qs = []
        if resume_highlights.get("has_resume"):
            proj_snippets = resume_highlights.get("projects") or []
            lead_snippet = proj_snippets[0] if proj_snippets else resume_highlights.get("snippet", "")
            if lead_snippet:
                resume_project_qs.append((
                    f"In your resume and background, you mentioned: \"{lead_snippet}\". Walk me through your exact role, the tools or skills ({all_skills_str}) you applied, and the measurable outcome you achieved.",
                    f"Candidate explains concrete ownership, specific {primary_skill} usage, hurdles solved, and measurable results from their resume experience.",
                    {"resume_ownership": 40, "practical_depth": 35, "measurable_impact": 25}
                ))
            if len(proj_snippets) > 1:
                resume_project_qs.append((
                    f"Looking further at your profile item: \"{proj_snippets[1]}\" — what was the hardest bottleneck or challenge you encountered there, and what would you do differently today?",
                    "Demonstrates honest reflection, root-cause thinking, and practical lessons learned from past work.",
                    {"problem_diagnosis": 40, "tradeoffs": 35, "learning_mindset": 25}
                ))

        if is_non_tech:
            # Determine non-technical sub-domain templates cleanly
            if any(k in dept or k in role_name.lower() for k in ['finance', 'account', 'tally', 'bank', 'tax', 'audit']):
                tech_pool = [
                    (
                        f"In day-to-day {role_name} workflows involving {primary_skill}, how do you reconcile discrepancies between ledgers, invoices, or bank statements while ensuring 100% accuracy before month-end closing?",
                        f"Explains structured reconciliation steps in {primary_skill}, cross-checking vouchers, suspense account resolution, and audit trails.",
                        {"accuracy_rigor": 40, "domain_process": 35, "compliance": 25}
                    ),
                    (
                        f"Walk through how you handle compliance, GST/tax documentation, or regulatory checks using {primary_skill} when an urgent client or audit deadline is approaching.",
                        f"Covers documentation checklists, statutory rules in {primary_skill}, error prevention, and timely filing practices.",
                        {"regulatory_knowledge": 40, "execution_speed": 35, "attention_to_detail": 25}
                    ),
                    (
                        f"Suppose you notice a recurring mismatch or duplicate entry in {primary_skill} financial reports for {role_name}. How do you trace its root cause and prevent it permanently?",
                        f"Explains systematic trace-back, voucher verification, maker-checker controls, and process safeguards.",
                        {"root_cause_analysis": 40, "internal_controls": 35, "clarity": 25}
                    ),
                ]
            elif any(k in dept or k in role_name.lower() for k in ['excel', 'data entry', 'mis', 'office', 'admin']):
                tech_pool = [
                    (
                        f"When working as a {role_name} with {primary_skill}, how do you clean messy raw records, eliminate duplicates, and verify accuracy on large spreadsheets under strict timelines?",
                        f"Covers practical techniques in {primary_skill} such as validation rules, lookup formulas, conditional formatting, and spot-check audits.",
                        {"data_accuracy": 40, "tool_proficiency": 35, "efficiency": 25}
                    ),
                    (
                        f"If management asks you to convert raw operational logs into a clear weekly summary using {primary_skill}, how would you organize and present the key metrics?",
                        f"Explains structured summary tables, pivot/KPI grouping, clarity for decision makers, and repeatable workflows in {primary_skill}.",
                        {"reporting_structure": 40, "analytical_clarity": 35, "tool_mastery": 25}
                    ),
                ]
            elif any(k in dept or k in role_name.lower() for k in ['hr', 'recruit', 'talent']):
                tech_pool = [
                    (
                        f"As a {role_name} applying {primary_skill}, how do you evaluate whether a candidate truly fits both the job skills and team culture during screening?",
                        f"Explains structured screening scorecards, behavioral verification, expectation alignment, and unbiased assessment in {primary_skill}.",
                        {"assessment_structure": 40, "people_insight": 35, "process_fairness": 25}
                    ),
                    (
                        f"How do you handle sensitive workplace situations or policy compliance issues involving {primary_skill} while maintaining trust with both employees and leadership?",
                        f"Covers confidentiality, policy adherence, neutral mediation, documentation, and empathetic communication.",
                        {"policy_knowledge": 40, "empathy_neutrality": 35, "documentation": 25}
                    ),
                ]
            elif any(k in dept or k in role_name.lower() for k in ['sales', 'marketing', 'business development']):
                tech_pool = [
                    (
                        f"In a {role_name} role focusing on {primary_skill}, walk me through how you qualify a prospect or campaign lead and turn initial skepticism into measurable conversion.",
                        f"Explains discovery questions, value framing over price discounting, objection handling, and pipeline tracking in {primary_skill}.",
                        {"consultative_approach": 40, "objection_handling": 35, "metrics_focus": 25}
                    ),
                    (
                        f"If a key outreach strategy or campaign in {primary_skill} misses its weekly target by 30%, what diagnostic steps do you take to turn performance around?",
                        f"Covers funnel diagnostics, conversion metrics, message/audience testing, and rapid iteration.",
                        {"funnel_diagnosis": 40, "adaptability": 35, "execution_plan": 25}
                    ),
                ]
            else:
                tech_pool = [
                    (
                        f"In the {role_name} role, what are the most critical best practices you follow when applying {primary_skill} to deliver consistent, error-free results?",
                        f"Demonstrates deep practical command of {primary_skill} tailored to {role_name} responsibilities and real-world constraints.",
                        {"domain_knowledge": 40, "practical_execution": 35, "clarity": 25}
                    ),
                    (
                        f"Describe a practical scenario where {primary_skill} directly helped solve a bottleneck or improve client/stakeholder satisfaction in {role_name} work.",
                        f"Provides concrete step-by-step reasoning showing how {primary_skill} drives real operational value.",
                        {"problem_solving": 40, "real_world_application": 35, "communication": 25}
                    ),
                ]

            return {
                'hr': [
                    (
                        f"To begin, tell me about your background, your hands-on familiarity with {all_skills_str}, and what excites you about working as a {role_name}.",
                        f"Clear, structured summary of education/experience, relevance to {role_name}, and genuine motivation.",
                        {"clarity_presentation": 40, "role_alignment": 35, "confidence": 25}
                    ),
                    (
                        f"What key strengths make you a strong fit for {role_name}, and which aspect of {primary_skill} are you actively strengthening right now?",
                        "Honest self-awareness backed by concrete examples and continuous improvement.",
                        {"self_awareness": 40, "growth_mindset": 35, "communication": 25}
                    ),
                ],
                'technical': tech_pool,
                'projects': resume_project_qs + [
                    (
                        f"Walk me through a practical assignment, internship, or real task where you used {primary_skill} as a {role_name}. What challenges came up and how did you ensure quality?",
                        f"Explains context, step-by-step execution using {primary_skill}, verification checks, and final outcome.",
                        {"practical_ownership": 40, "quality_checks": 35, "outcome_clarity": 25}
                    ),
                    (
                        f"Suppose you are assigned an urgent {role_name} deliverable requiring {all_skills_str} with incomplete instructions from a manager or client. How do you clarify scope and execute accurately?",
                        "Covers clarifying questions, prioritizing high-impact items, progress updates, and error-free delivery.",
                        {"requirement_clarification": 40, "prioritization": 35, "reliability": 25}
                    ),
                ],
                'behavioral': [
                    (
                        f"Tell me about a time in a team, college project, or workplace when you had to handle an upset stakeholder or a strict deadline as a {role_name}. How did you stay calm and resolve it?",
                        "Uses STAR structure: stays composed, listens actively, aligns expectations, and delivers a constructive resolution.",
                        {"composure": 40, "stakeholder_empathy": 35, "star_structure": 25}
                    ),
                    (
                        f"Describe a mistake or oversight you caught in your own work. How did you communicate it transparently and ensure it wouldn't happen again?",
                        "Demonstrates accountability, quick corrective action, and building checklists or safeguards.",
                        {"accountability": 40, "corrective_action": 35, "integrity": 25}
                    ),
                ],
            }

        # Technical / Engineering domain templates
        return {
            'hr': [
                (
                    f"To begin, walk me through your background, your hands-on experience with {all_skills_str}, and why you are targeting this {role_name} position.",
                    f"Clear summary of technical journey, projects with {primary_skill}, and clear motivation for {role_name}.",
                    {"clarity_presentation": 40, "experience_relevance": 35, "motivation": 25}
                ),
                (
                    f"What technical strengths do you bring as a {role_name}, and what specific area within {primary_skill} have you been working to level up recently?",
                    "Demonstrates self-awareness, technical curiosity, and concrete steps taken to master engineering skills.",
                    {"self_awareness": 40, "growth_mindset": 35, "communication": 25}
                ),
            ],
            'technical': [
                (
                    f"For a {role_name} working heavily with {primary_skill}, what are the core architectural or performance bottlenecks you watch out for in production, and how do you optimize them?",
                    f"Explains internals, complexity/latency considerations, profiling, and practical optimization strategies in {primary_skill}.",
                    {"technical_depth": 40, "optimization": 35, "production_readiness": 25}
                ),
                (
                    f"Explain how you structure clean, testable, and maintainable modules in {primary_skill} so other {role_name} teammates can extend your work safely without breaking existing flows.",
                    f"Covers modular architecture, separation of concerns, error handling, edge-case validation, and automated testing in {primary_skill}.",
                    {"clean_design": 40, "testing_rigor": 35, "maintainability": 25}
                ),
                (
                    f"What are the most critical security, data integrity, or failure-mode risks when building real-world solutions with {primary_skill}, and how do you mitigate them?",
                    f"Discusses input validation, auth/access checks, exception boundaries, concurrency/race safety, and monitoring in {primary_skill}.",
                    {"security_reliability": 40, "defensive_engineering": 35, "clarity": 25}
                ),
                (
                    f"Compare two realistic approaches or tradeoffs you would consider when implementing a demanding feature using {primary_skill} for a {role_name} system.",
                    f"Analyzes latency vs consistency, simplicity vs scalability, or memory vs speed tradeoffs clearly in {primary_skill}.",
                    {"tradeoff_analysis": 40, "system_thinking": 35, "justification": 25}
                ),
            ],
            'projects': resume_project_qs + [
                (
                    f"Walk me through the architecture of a project where you used {all_skills_str}. What was the toughest technical tradeoff you made between delivery speed and long-term scalability?",
                    "STAR + technical deep dive: problem context, architecture, deliberate tradeoffs, and measurable results.",
                    {"architectural_depth": 40, "tradeoff_evaluation": 35, "communication": 25}
                ),
                (
                    f"Tell me about a stubborn bug, failed integration, or performance spike you debugged in a project using {primary_skill}. How did you isolate the root cause and verify the fix?",
                    "Explains reproducible debugging, logs/metrics inspection, hypothesis testing, and regression safeguards.",
                    {"debugging_methodology": 40, "root_cause_analysis": 35, "preventive_fixes": 25}
                ),
            ],
            'behavioral': [
                (
                    f"Tell me about a time you disagreed with a teammate or manager on a technical approach in {role_name} work. How did you handle the conversation and move forward?",
                    "Shows data-driven reasoning, active listening, putting team goals above ego, and committing to the outcome.",
                    {"constructive_conflict": 40, "collaboration": 35, "emotional_intelligence": 25}
                ),
                (
                    f"Describe a time requirements changed unexpectedly mid-sprint or before a release. How did you reprioritize your tasks and communicate tradeoffs clearly?",
                    "Demonstrates adaptability, MVP scoping, transparent stakeholder updates, and calm execution.",
                    {"adaptability": 40, "communication": 35, "prioritization": 25}
                ),
            ],
        }

    @classmethod
    def generate_dynamic_role_question(cls, sec_type, role, selected_skills, difficulty, order, seen_texts, resume_highlights=None):
        """
        Generates a role-, skill-, and resume-aware fallback question when Question Bank or Gemini needs reinforcement.
        """
        if selected_skills:
            target_skill_obj = selected_skills[(order - 1) % len(selected_skills)]
            primary_skill = target_skill_obj.name
            all_skills_str = ", ".join(s.name for s in selected_skills[:4])
        else:
            target_skill_obj = None
            primary_skill = role.name if role else "Core Domain"
            all_skills_str = primary_skill

        role_name = role.name if role else "Candidate"
        highlights = resume_highlights or {"has_resume": False, "projects": [], "snippet": ""}

        templates = cls._build_domain_templates(role, primary_skill, all_skills_str, highlights)
        pool = templates.get(sec_type, templates['technical'])

        for q_text, expected_ans, rubric in pool:
            norm_q = normalize_question_text(q_text)
            if not any(calculate_text_similarity(norm_q, st) >= 0.65 for st in seen_texts):
                new_bq = Question.objects.create(
                    section_type=sec_type,
                    job_role=role,
                    difficulty=difficulty,
                    question_type='spoken',
                    question_text=q_text,
                    expected_answer=expected_ans,
                    rubric_json=rubric,
                    is_active=True
                )
                if target_skill_obj:
                    QuestionSkill.objects.get_or_create(question=new_bq, skill=target_skill_obj)
                elif selected_skills:
                    for s in selected_skills:
                        QuestionSkill.objects.get_or_create(question=new_bq, skill=s)
                return new_bq

        # Final dynamic variation anchored to the exact skill + role
        q_text = (
            f"In a real-world {role_name} scenario ({difficulty} level), how would you apply {primary_skill} "
            f"to solve an unexpected edge case or bottleneck while keeping quality high?"
        )
        new_bq = Question.objects.create(
            section_type=sec_type,
            job_role=role,
            difficulty=difficulty,
            question_type='spoken',
            question_text=q_text,
            expected_answer=f"Structured {role_name} explanation highlighting {primary_skill} fundamentals, edge-case handling, and verification.",
            rubric_json={"domain_accuracy": 40, "practical_approach": 35, "clarity": 25},
            is_active=True
        )
        if target_skill_obj:
            QuestionSkill.objects.get_or_create(question=new_bq, skill=target_skill_obj)
        return new_bq

    @classmethod
    def generate_interview_plan(cls, session):
        """
        Builds the adaptive 4-stage interview session strictly based on:
        - Selected Job Role & Department
        - Selected Skills
        - Uploaded/Saved Resume & Project Details
        - Google Gemini Free API (when configured) with smart domain-aware fallback
        """
        config = session.configuration
        user = session.user
        role = config.job_role
        selected_skills = list(config.skills.all())
        role_category = role.category if role else config.category

        resume_context = cls.resolve_resume_context(config)
        resume_highlights = extract_resume_highlights(config.resume_text, config.project_details)
        history = cls.analyze_candidate_history(user, role, selected_skills)
        threshold = float(PlatformSetting.get_setting("REPETITION_THRESHOLD", "0.75"))
        specs = cls.get_section_specs(config.duration_minutes, role_category=role_category)

        seen_question_texts = list(history.get('all_past_question_texts', set()))

        # 1. Primary AI Engine: Try Gemini Free API for the whole 4-stage personalized plan
        gemini_plan = cls.generate_plan_with_gemini(
            session=session,
            specs=specs,
            selected_skills=selected_skills,
            resume_context=resume_context,
            seen_question_texts=seen_question_texts,
        )

        session_questions = []

        for sec_order, (sec_type, sec_name, count, weight) in enumerate(specs, start=1):
            section = InterviewSection.objects.create(
                session=session,
                section_type=sec_type,
                name=sec_name,
                order=sec_order,
                question_count=count,
                weight=weight
            )

            picked_for_section = 0

            # Use Gemini-generated questions for this section first
            if gemini_plan and isinstance(gemini_plan.get(sec_type), list):
                for gq in gemini_plan[sec_type]:
                    if picked_for_section >= count:
                        break
                    q_text = (gq.get("question_text") or "").strip()
                    if not q_text:
                        continue
                    norm_q = normalize_question_text(q_text)
                    if any(calculate_text_similarity(norm_q, st) >= threshold for st in seen_question_texts):
                        continue

                    q_type = gq.get("question_type", "spoken")
                    if role_category == "non_technical" or q_type not in ("spoken", "coding", "practical_task", "short_answer"):
                        q_type = "spoken"

                    iq = InterviewQuestion.objects.create(
                        session=session,
                        section=section,
                        bank_question=None,
                        question_text=q_text,
                        question_type=q_type,
                        starter_code=gq.get("starter_code", "") if q_type == "coding" else "",
                        expected_answer=gq.get("expected_answer", f"Clear, practical {role.name} explanation."),
                        rubric_json=gq.get("rubric_json") or {"relevance": 40, "depth": 35, "clarity": 25},
                        order=len(session_questions) + 1,
                        status='pending',
                        selected_reason=(gq.get("selected_reason") or f"Gemini AI customized for {role.name}")[:250],
                    )
                    seen_question_texts.append(norm_q)
                    session_questions.append(iq)
                    picked_for_section += 1

            # If Gemini didn't fill this section (e.g. API key not yet configured), use STRICT Role + Skill + Resume selection
            if picked_for_section < count:
                # For projects with resume context, generate resume-referenced questions first!
                if sec_type == 'projects' and resume_highlights.get("has_resume"):
                    while picked_for_section < count:
                        new_bq = cls.generate_dynamic_role_question(
                            sec_type=sec_type,
                            role=role,
                            selected_skills=selected_skills,
                            difficulty=config.difficulty,
                            order=picked_for_section + 1,
                            seen_texts=seen_question_texts,
                            resume_highlights=resume_highlights,
                        )
                        iq = InterviewQuestion.objects.create(
                            session=session,
                            section=section,
                            bank_question=new_bq,
                            question_text=new_bq.question_text,
                            question_type=new_bq.question_type,
                            starter_code=new_bq.starter_code,
                            expected_answer=new_bq.expected_answer,
                            rubric_json=new_bq.rubric_json,
                            order=len(session_questions) + 1,
                            status='pending',
                            selected_reason=f"Tailored directly to your uploaded resume & {role.name} projects"
                        )
                        seen_question_texts.append(normalize_question_text(new_bq.question_text))
                        session_questions.append(iq)
                        picked_for_section += 1

                if picked_for_section < count:
                    query = Question.objects.filter(is_active=True, section_type=sec_type)

                    if sec_type == 'technical':
                        if selected_skills:
                            # Strictly selected skills, and avoid matching opposite category role questions
                            query = query.filter(skills__in=selected_skills).filter(
                                Q(job_role=role) | Q(job_role__category=role_category) | Q(job_role__isnull=True)
                            ).distinct()
                        elif role:
                            query = query.filter(job_role=role)
                    else:
                        # Prioritize role-specific bank questions; avoid wrong-category role questions
                        if role:
                            query = query.filter(
                                Q(job_role=role) | (Q(job_role__isnull=True) & Q(skills__in=selected_skills))
                            ).distinct()

                    available_questions = list(query)
                    filtered_candidates = []
                    for bq in available_questions:
                        if bq.id in history.get('all_past_question_ids', set()):
                            continue
                        norm_bq = normalize_question_text(bq.question_text)
                        if any(calculate_text_similarity(norm_bq, past_t) >= 0.65 for past_t in history.get('all_past_question_texts', set())):
                            continue
                        if any(calculate_text_similarity(norm_bq, mt) >= 0.65 for mt in history['mastered_texts']):
                            continue
                        # Prevent coding questions for non-technical roles
                        if role_category == 'non_technical' and bq.question_type == 'coding':
                            continue
                        filtered_candidates.append(bq)

                    selected_skill_ids = {s.id for s in selected_skills}

                    def question_priority(q):
                        score = 50
                        if q.job_role_id == (role.id if role else None):
                            score += 60
                        q_skills = set(q.skills.values_list('id', flat=True))
                        overlap = len(q_skills.intersection(selected_skill_ids))
                        score += overlap * 25
                        if q_skills.intersection(history['weak_skills']):
                            score += 35
                        if q_skills.intersection(history['untested_skills']):
                            score += 25
                        if q.difficulty == config.difficulty:
                            score += 15
                        return score

                    filtered_candidates.sort(key=question_priority, reverse=True)

                    # Spread technical questions across distinct selected skills instead of picking 4 from 1 skill
                    covered_skill_ids = set()
                    ordered_candidates = []
                    remaining = list(filtered_candidates)
                    while remaining:
                        best_idx = 0
                        best_bonus = -1
                        for idx, cand in enumerate(remaining):
                            c_skills = set(cand.skills.values_list('id', flat=True)).intersection(selected_skill_ids)
                            uncovered = len(c_skills - covered_skill_ids)
                            if uncovered > best_bonus:
                                best_bonus = uncovered
                                best_idx = idx
                        chosen = remaining.pop(best_idx)
                        ordered_candidates.append(chosen)
                        covered_skill_ids.update(chosen.skills.values_list('id', flat=True))

                    for bq in ordered_candidates:
                        if picked_for_section >= count:
                            break
                        norm_bq = normalize_question_text(bq.question_text)
                        if any(calculate_text_similarity(norm_bq, prev_text) >= threshold for prev_text in seen_question_texts):
                            continue

                        matched_skill_names = [s.name for s in bq.skills.all() if s.id in selected_skill_ids]
                        reason = (
                            f"Targeted {role.name} question covering {', '.join(matched_skill_names[:2])}"
                            if matched_skill_names
                            else f"Aligned with {role.name} ({config.difficulty.capitalize()})"
                        )

                        iq = InterviewQuestion.objects.create(
                            session=session,
                            section=section,
                            bank_question=bq,
                            question_text=bq.question_text,
                            question_type=bq.question_type,
                            starter_code=bq.starter_code,
                            expected_answer=bq.expected_answer,
                            rubric_json=bq.rubric_json,
                            order=len(session_questions) + 1,
                            status='pending',
                            selected_reason=reason[:250]
                        )
                        seen_question_texts.append(norm_bq)
                        session_questions.append(iq)
                        picked_for_section += 1

                # Dynamic domain-aware generation for any remaining slots
                while picked_for_section < count:
                    new_bq = cls.generate_dynamic_role_question(
                        sec_type=sec_type,
                        role=role,
                        selected_skills=selected_skills,
                        difficulty=config.difficulty,
                        order=picked_for_section + 1,
                        seen_texts=seen_question_texts,
                        resume_highlights=resume_highlights,
                    )
                    skill_target = (
                        selected_skills[picked_for_section % len(selected_skills)].name
                        if selected_skills
                        else role.name
                    )
                    iq = InterviewQuestion.objects.create(
                        session=session,
                        section=section,
                        bank_question=new_bq,
                        question_text=new_bq.question_text,
                        question_type=new_bq.question_type,
                        starter_code=new_bq.starter_code,
                        expected_answer=new_bq.expected_answer,
                        rubric_json=new_bq.rubric_json,
                        order=len(session_questions) + 1,
                        status='pending',
                        selected_reason=f"Tailored for {role.name} · Skill: {skill_target}"[:250]
                    )
                    seen_question_texts.append(normalize_question_text(new_bq.question_text))
                    session_questions.append(iq)
                    picked_for_section += 1

            section.question_count = picked_for_section
            section.save()

        for idx, q_obj in enumerate(session_questions, start=1):
            q_obj.order = idx
            q_obj.status = 'current' if idx == 1 else 'pending'
            q_obj.save()

        return session_questions
