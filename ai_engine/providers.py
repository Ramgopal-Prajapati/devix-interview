import json
import time
import re
import ast
import os
import requests
from .models import PlatformSetting, AIUsageLog
from .gemini_client import (
    call_gemini_json,
    get_gemini_api_key,
    get_active_gemini_model,
)


class BaseLLMProvider:
    """Abstract base class for all DeviX LLM and NLP evaluation providers."""

    def evaluate_answer(
        self,
        question_text,
        candidate_answer,
        expected_answer,
        rubric_json=None,
        question_type="spoken",
        interview_context=None,
    ):
        raise NotImplementedError

    def generate_report_summary(self, session, evaluations, strongest_skills, weakest_skills):
        raise NotImplementedError


class GeminiProvider(BaseLLMProvider):
    """Google Gemini Free API Provider with structured evaluation & conversational acknowledgments."""

    def __init__(self, user=None):
        self.user = user
        self.api_key = get_gemini_api_key(user=user)
        self.model = get_active_gemini_model()

    def is_configured(self):
        return bool(self.api_key)

    def evaluate_answer(
        self,
        question_text,
        candidate_answer,
        expected_answer,
        rubric_json=None,
        question_type="spoken",
        interview_context=None,
    ):
        if not self.is_configured():
            raise ValueError("Gemini API key is not configured.")

        ctx = interview_context or {}
        role_name = ctx.get("role_name", "Candidate")
        role_category = ctx.get("role_category", "technical")
        skills_str = ", ".join(ctx.get("selected_skills") or []) or "Core role competencies"
        resume_excerpt = (ctx.get("resume_text") or "")[:900]
        language = ctx.get("language", "en")

        lang_instruction = (
            "Respond strictly in clear, professional English."
            if language == "en"
            else (
                "Respond in natural Hindi."
                if language == "hi"
                else "Respond in natural Hinglish (conversational English mixed with approachable Indian phrasing)."
            )
        )

        prompt = f"""
You are DeviX, an expert, empathetic AI interviewer conducting a live {role_category} interview for the role: {role_name}.
Selected Skills Focus: {skills_str}
Candidate Resume / Background Context (excerpt):
{resume_excerpt or 'Not provided'}

Question Asked: {question_text}
Question Type: {question_type}
Expected / Reference Concept: {expected_answer}
Grading Rubric: {json.dumps(rubric_json or {})}

Candidate's Actual Answer:
\"\"\"{candidate_answer}\"\"\"

EVALUATION & CONVERSATIONAL GUIDELINES:
1. {lang_instruction}
2. Evaluate strictly against the target role ({role_name}), selected skills ({skills_str}), and question requirements.
3. If the candidate indicates they don't know, have no idea, or want to skip:
   - Set "score": 15.0, "technical_score": 10.0, "communication_score": 55.0, "problem_solving_score": 10.0, "is_dont_know": true.
   - Set "conversational_ack" to an encouraging 1-2 sentence response acknowledging their honesty and smoothly moving forward.
   - Provide a thorough, educational "model_answer" so they learn.
4. Otherwise, evaluate fairly (0-100) and generate a natural, human-sounding "conversational_ack" (1-2 short spoken sentences) that specifically reacts to what the candidate said—never generic "thank you", sound like a real attentive interviewer!

Return strictly valid JSON matching this schema:
{{
  "score": <float 0-100>,
  "technical_score": <float 0-100>,
  "communication_score": <float 0-100>,
  "problem_solving_score": <float 0-100>,
  "correct_points": ["specific strength 1", "specific strength 2"],
  "missing_concepts": ["missing concept 1", "missing concept 2"],
  "incorrect_statements": [],
  "improvement_suggestions": ["actionable tip 1", "actionable tip 2"],
  "feedback": "Concise, constructive rubric feedback directly addressing the candidate's answer.",
  "model_answer": "An exemplary, concise gold-standard answer tailored to {role_name}.",
  "follow_up_suggestion": "A thoughtful follow-up question DeviX could ask based on this answer.",
  "conversational_ack": "1-2 short spoken sentences reacting specifically to what the candidate just answered before moving on.",
  "is_dont_know": false
}}
"""
        result, model_used, latency_ms = call_gemini_json(
            prompt,
            user=self.user,
            temperature=0.25,
            max_output_tokens=1100,
            timeout=15,
        )
        result["provider_used"] = f"GEMINI ({model_used})"
        result["latency_ms"] = latency_ms
        return result


class OllamaProvider(BaseLLMProvider):
    """Local Ollama open-weight model integration."""

    def __init__(self):
        self.base_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.model = os.getenv('OLLAMA_MODEL', 'llama3:8b')

    def is_configured(self):
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=2)
            return r.status_code == 200
        except Exception:
            return False

    def evaluate_answer(
        self,
        question_text,
        candidate_answer,
        expected_answer,
        rubric_json=None,
        question_type="spoken",
        interview_context=None,
    ):
        ctx = interview_context or {}
        prompt = f"""
Evaluate this interview answer for {ctx.get('role_name', 'Candidate')} (Skills: {', '.join(ctx.get('selected_skills') or [])}) as JSON only.
Question: {question_text}
Expected Answer: {expected_answer}
Candidate Answer: {candidate_answer}
Schema:
{{
  "score": <0-100>,
  "technical_score": <0-100>,
  "communication_score": <0-100>,
  "problem_solving_score": <0-100>,
  "correct_points": ["..."],
  "missing_concepts": ["..."],
  "incorrect_statements": [],
  "improvement_suggestions": ["..."],
  "feedback": "...",
  "model_answer": "...",
  "follow_up_suggestion": "...",
  "conversational_ack": "Short 1-sentence reaction to the candidate answer."
}}
"""
        start_time = time.time()
        r = requests.post(f"{self.base_url}/api/generate", json={
            "model": self.model,
            "prompt": prompt,
            "format": "json",
            "stream": False
        }, timeout=15)

        latency_ms = int((time.time() - start_time) * 1000)
        if r.status_code != 200:
            raise RuntimeError(f"Ollama returned {r.status_code}")

        res = r.json()
        parsed = json.loads(res.get('response', '{}'))
        parsed['provider_used'] = 'OLLAMA'
        parsed['latency_ms'] = latency_ms
        return parsed


class RuleBasedFallbackProvider(BaseLLMProvider):
    """
    Deterministic rule-driven evaluation and NLP scoring engine.
    Works 100% offline without external API limits or internet connection.
    """

    def evaluate_answer(
        self,
        question_text,
        candidate_answer,
        expected_answer,
        rubric_json=None,
        question_type="spoken",
        interview_context=None,
    ):
        start_time = time.time()
        ans_clean = (candidate_answer or "").strip()
        ans_lower = ans_clean.lower()
        words = re.findall(r'\b\w+\b', ans_lower)
        word_count = len(words)

        if rubric_json and rubric_json.get('is_casual'):
            return {
                "score": 90.0,
                "technical_score": 90.0,
                "communication_score": 92.0,
                "problem_solving_score": 88.0,
                "correct_points": ["Honest, natural communication", "Rapport building and positive attitude"],
                "missing_concepts": [],
                "incorrect_statements": [],
                "improvement_suggestions": ["Keep up the candid, relaxed conversational tone!"],
                "feedback": "Loved the candid answer! Interviewers appreciate candidates who communicate naturally and confidently.",
                "model_answer": "A candid, honest response showing personality and grounded workplace attitude.",
                "follow_up_suggestion": "Great answer! Let's transition smoothly into our next question.",
                "conversational_ack": "That is a great perspective. Let's move forward to our next question.",
                "provider_used": "RULE_BASED",
                "latency_ms": 1
            }

        DONT_KNOW_PATTERNS = [
            r"\bi\s*(?:have\s*)?(?:no|zero)\s*idea(?:\s+about\s+this)?\b",
            r"\b(?:have\s+)?no\s*idea(?:\s+about\s+this)?\b",
            r"\bi\s*(?:don'?t|do\s*not)\s*know(?:\s+about\s+this)?\b",
            r"\bsorry\s*(?:i\s*)?(?:don'?t|do\s*not)\s*know(?:\s+about\s+this)?\b",
            r"\bsorry\s*(?:i\s*)?have\s*no\s*idea(?:\s+about\s+this)?\b",
            r"\bcan\s+you\s+(?:please\s+)?repeat\s*(?:the\s+)?question\b",
            r"\bplease\s+repeat\s*(?:the\s+)?question\b",
            r"\bnot\s*(?:really\s*|quite\s*)?sure\b",
            r"\bnot\s*(?:too\s*)?familiar\b",
            r"\bskip\s*(?:this|question)?\b",
            r"\bcan(?:'t|\s*not)\s*answer\b",
            r"\bno\s*clue\b",
            r"\bcan(?:'t|\s*not)\s*recall\b",
            r"\bnot\s*aware\b",
            r"\bpass\s*(?:on\s*)?(?:this|question)?\b",
        ]
        is_dont_know = any(re.search(pat, ans_lower) for pat in DONT_KNOW_PATTERNS)
        if is_dont_know and word_count <= 25:
            return {
                "score": 15.0,
                "technical_score": 10.0,
                "communication_score": 50.0,
                "problem_solving_score": 10.0,
                "correct_points": ["Honest self-assessment and direct professional communication"],
                "missing_concepts": ["Did not attempt conceptual explanation (Candidate indicated they do not know)"],
                "incorrect_statements": [],
                "improvement_suggestions": [
                    "Study the model answer below to build conceptual confidence on this topic.",
                    "DeviX has recorded this concept into your practice queue so you can master it in subsequent interviews."
                ],
                "feedback": "Not an issue at all! It is completely fine not to know everything in an interview. Being transparent is much better than guessing. Review the model answer below to master this topic.",
                "model_answer": expected_answer,
                "follow_up_suggestion": "Review this core principle in your notes and practice explaining it concisely.",
                "conversational_ack": "Not an issue at all! Honesty is always appreciated in interviews. Let's continue with the next question.",
                "provider_used": "RULE_BASED",
                "is_dont_know": True,
                "latency_ms": 1
            }

        if word_count < 3:
            return {
                "score": 10.0,
                "technical_score": 10.0,
                "communication_score": 10.0,
                "problem_solving_score": 10.0,
                "correct_points": [],
                "missing_concepts": ["Did not attempt answer or response too brief"],
                "incorrect_statements": [],
                "improvement_suggestions": ["Please elaborate with concrete definitions and practical examples."],
                "feedback": "Your response was too brief to assess. Try to explain the concepts thoroughly.",
                "model_answer": expected_answer,
                "follow_up_suggestion": "Could you provide a detailed explanation of this topic?",
                "conversational_ack": "Your answer was a bit brief, so let's move on to the next question.",
                "provider_used": "RULE_BASED",
                "is_dont_know": False,
                "latency_ms": 1
            }

        exp_words = set(re.findall(r'\b[a-z]{4,}\b', (expected_answer or "").lower()))
        stopwords = {
            'this', 'that', 'with', 'from', 'have', 'more', 'they', 'when', 'which',
            'what', 'will', 'there', 'their', 'about', 'would', 'could', 'should',
            'using', 'where', 'these', 'those', 'such', 'into', 'than', 'them'
        }
        key_concepts = [w for w in exp_words if w not in stopwords]

        matched_concepts = []
        missing_concepts = []
        for kw in key_concepts:
            if kw in ans_lower:
                matched_concepts.append(kw.capitalize())
            else:
                missing_concepts.append(kw.capitalize())

        total_keys = len(key_concepts) or 1
        coverage = min(1.0, len(matched_concepts) / total_keys)

        if word_count >= 50:
            length_score = 1.0
        elif word_count >= 20:
            length_score = 0.75
        else:
            length_score = 0.45

        code_bonus = 0.0
        if question_type == 'coding':
            try:
                ast.parse(ans_clean)
                code_bonus = 15.0
                matched_concepts.append("Valid Python AST Syntax")
            except SyntaxError:
                missing_concepts.append("Valid executable syntax (SyntaxError encountered)")

        tech_score = round(min(100.0, (coverage * 70.0) + (length_score * 30.0) + code_bonus), 1)
        comm_score = round(min(100.0, (length_score * 50.0) + (min(1.0, word_count / 40.0) * 50.0)), 1)
        prob_score = round(min(100.0, (coverage * 60.0) + (40.0 if word_count >= 30 else 20.0)), 1)

        overall_score = round((tech_score * 0.5) + (comm_score * 0.25) + (prob_score * 0.25), 1)
        overall_score = max(20.0, min(95.0, overall_score))

        feedback_parts = []
        if overall_score >= 80:
            feedback_parts.append("Excellent explanation with strong domain terminology and sound reasoning.")
        elif overall_score >= 60:
            feedback_parts.append("Good foundational understanding demonstrated, though certain key nuances were omitted.")
        else:
            feedback_parts.append("Basic attempt made, but critical core principles and practical depth were missing.")

        latency_ms = int((time.time() - start_time) * 1000)

        return {
            "score": overall_score,
            "technical_score": tech_score,
            "communication_score": comm_score,
            "problem_solving_score": prob_score,
            "correct_points": matched_concepts[:5] or ["Clear verbal articulation"],
            "missing_concepts": missing_concepts[:4] or ["Broader practical context"],
            "incorrect_statements": [],
            "improvement_suggestions": [
                f"Incorporate specific domain terms like {', '.join(missing_concepts[:2]) or 'edge cases'} in your explanation.",
                "Structure spoken answers using the STAR (Situation-Task-Action-Result) or Definition-Example framework."
            ],
            "feedback": " ".join(feedback_parts),
            "model_answer": expected_answer,
            "follow_up_suggestion": "How would you apply this in a real-world scenario with strict accuracy and tight deadlines?",
            "conversational_ack": None,
            "provider_used": "RULE_BASED",
            "latency_ms": latency_ms
        }


class AIProviderFactory:
    """Factory and dispatcher with graceful automatic fallback."""

    @classmethod
    def get_evaluator(cls, user=None):
        active = PlatformSetting.get_setting('ACTIVE_AI_PROVIDER', 'GEMINI').upper()

        # Check Gemini first if selected OR if user supplied a personal Gemini API key
        gemini = GeminiProvider(user=user)
        if active == 'GEMINI' and gemini.is_configured():
            return gemini

        if active == 'OLLAMA':
            ollama = OllamaProvider()
            if ollama.is_configured():
                return ollama

        # Even if platform setting defaulted elsewhere, if Gemini key exists, prefer it unless RULE_BASED explicitly forced
        if active != 'RULE_BASED' and gemini.is_configured():
            return gemini

        return RuleBasedFallbackProvider()

    @classmethod
    def evaluate(
        cls,
        user,
        session_id,
        question_text,
        candidate_answer,
        expected_answer,
        rubric_json=None,
        question_type="spoken",
        interview_context=None,
    ):
        evaluator = cls.get_evaluator(user=user)
        status = 'SUCCESS'
        error_msg = ''
        result = None

        try:
            result = evaluator.evaluate_answer(
                question_text,
                candidate_answer,
                expected_answer,
                rubric_json,
                question_type,
                interview_context=interview_context,
            )
        except Exception as e:
            fallback = RuleBasedFallbackProvider()
            result = fallback.evaluate_answer(
                question_text,
                candidate_answer,
                expected_answer,
                rubric_json,
                question_type,
                interview_context=interview_context,
            )
            result['provider_used'] = 'RULE_BASED_FALLBACK'
            status = 'FALLBACK'
            error_msg = str(e)

        try:
            AIUsageLog.objects.create(
                user=user if (user and user.is_authenticated) else None,
                interview_session_id=session_id,
                provider_name=result.get('provider_used', 'UNKNOWN'),
                prompt_tokens=len(question_text.split()) + len(candidate_answer.split()),
                completion_tokens=len(result.get('feedback', '').split()),
                latency_ms=result.get('latency_ms', 0),
                status=status,
                error_message=error_msg
            )
        except Exception:
            pass

        return result
