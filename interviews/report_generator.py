import io
from django.utils import timezone
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from .models import InterviewReport, InterviewSection, AnswerEvaluation
from progress.models import SkillPerformance
from courses.models import Course


def compile_interview_report(session):
    """
    Compiles final score, section scores, readiness outcome, strongest/weakest skills,
    and recommended next steps for a completed session.
    """
    session.end_time = timezone.now()
    session.status = 'completed'

    # Retrieve all evaluations
    evaluations = AnswerEvaluation.objects.filter(
        candidate_answer__interview_question__session=session
    ).select_related('candidate_answer__interview_question__section')

    total_attempted = evaluations.count()
    skipped_count = session.questions.filter(status='skipped').count()

    total_weight = 0.0
    weighted_score = 0.0
    tech_scores = []
    comm_scores = []
    prob_scores = []

    # Calculate section-level scores
    sections = session.sections.all()
    for sec in sections:
        sec_evals = [e for e in evaluations if e.candidate_answer.interview_question.section_id == sec.id]
        if sec_evals:
            sec_avg = sum(e.score for e in sec_evals) / len(sec_evals)
            sec.score = round(sec_avg, 1)
            sec.save()
            weighted_score += sec.score * sec.weight
            total_weight += sec.weight

    final_score = round(weighted_score / total_weight, 1) if total_weight > 0 else 0.0
    session.total_score = final_score

    # Collect criterion scores
    for e in evaluations:
        tech_scores.append(e.technical_score)
        comm_scores.append(e.communication_score)
        prob_scores.append(e.problem_solving_score)

    avg_tech = round(sum(tech_scores) / len(tech_scores), 1) if tech_scores else 0.0
    avg_comm = round(sum(comm_scores) / len(comm_scores), 1) if comm_scores else 0.0
    avg_prob = round(sum(prob_scores) / len(prob_scores), 1) if prob_scores else 0.0

    # Strict 85%+ Accuracy Benchmark for Selection:
    # Candidate must achieve >= 85.0% to be marked "Selected".
    # Otherwise, status is marked "Rejected" with "Keep Practicing".
    if final_score >= 85.0:
        band = "Selected (85%+ Benchmark Met)"
        outcome = "Selected"
        next_level = "Advanced Role Placement & Production Scenarios"
    else:
        band = "Rejected (Below 85% Benchmark)"
        outcome = "Rejected"
        next_level = "Foundational Revision & Skill Retake Practice"

    session.overall_band = band
    session.simulated_outcome = outcome
    session.save()

    # Determine strong and weak skills from this session
    skills = session.configuration.skills.all()
    strongest_skills = []
    weakest_skills = []

    for sk in skills:
        # Update or record SkillPerformance
        sp, _ = SkillPerformance.objects.get_or_create(
            user=session.user,
            skill=sk,
            interview_session=session,
            defaults={'score': final_score}
        )
        sp.score = final_score
        sp.save()

        if final_score >= 70:
            strongest_skills.append(sk.name)
        else:
            weakest_skills.append(sk.name)

    # Curate recommended courses
    rec_courses = list(Course.objects.filter(is_published=True)[:2].values('title', 'slug', 'difficulty', 'is_free'))

    duration_sec = 0
    if session.start_time and session.end_time:
        duration_sec = int((session.end_time - session.start_time).total_seconds())

    report, _ = InterviewReport.objects.update_or_create(
        session=session,
        defaults={
            'overall_score': final_score,
            'performance_band': band,
            'readiness_outcome': outcome,
            'technical_accuracy': avg_tech,
            'communication_structure': avg_comm,
            'problem_solving': avg_prob,
            'questions_attempted': total_attempted,
            'questions_skipped': skipped_count,
            'duration_seconds': duration_sec,
            'strongest_skills': strongest_skills or ["General Communication"],
            'weakest_skills': weakest_skills or ["Edge Case Optimization"],
            'recommended_revision': [
                f"Review advanced architectural patterns in {session.configuration.job_role.name}.",
                "Practice structuring spoken answers using concrete metrics and project results.",
                "Reinforce core debugging steps for production incidents."
            ],
            'recommended_courses': rec_courses,
            'next_interview_level': next_level,
            'ai_summary': f"Candidate demonstrated {band.lower()} overall proficiency with strong performance in core areas ({', '.join(strongest_skills[:2]) or 'fundamental concepts'}). Continue focused practice on {', '.join(weakest_skills[:2]) or 'system optimization'}."
        }
    )
    return report


def generate_pdf_report_bytes(session):
    """
    Generates a high-quality PDF report using ReportLab.
    """
    report = getattr(session, 'report', None)
    if not report:
        report = compile_interview_report(session)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        textColor=colors.HexColor('#1e1b4b'),
        spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#6b7280'),
        spaceAfter=15
    )
    heading2_style = ParagraphStyle(
        'Heading2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        textColor=colors.HexColor('#4338ca'),
        spaceBefore=12,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#1f2937')
    )

    story = []

    # Header
    story.append(Paragraph("DeviX Interview Performance Report", title_style))
    story.append(Paragraph(f"Candidate: <b>{session.user.full_name}</b> ({session.user.email}) &nbsp;|&nbsp; Role: <b>{session.configuration.job_role.name}</b> &nbsp;|&nbsp; Date: {session.created_at.strftime('%B %d, %Y')}", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#7c3aed'), spaceAfter=15))

    # Executive Summary Table
    summary_data = [
        ["Overall Practice Score", f"{report.overall_score:.1f} / 100", "Performance Band", report.performance_band],
        ["Readiness Outcome", report.readiness_outcome, "Questions Attempted", f"{report.questions_attempted} (Skipped: {report.questions_skipped})"],
        ["Technical Accuracy", f"{report.technical_accuracy:.1f}%", "Communication", f"{report.communication_structure:.1f}%"],
        ["Problem Solving", f"{report.problem_solving:.1f}%", "Interview Duration", session.duration_display],
    ]
    summary_table = Table(summary_data, colWidths=[130, 130, 130, 150])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#111827')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 15))

    # AI Summary
    story.append(Paragraph("AI Evaluation Summary & Practice Recommendation", heading2_style))
    story.append(Paragraph(report.ai_summary or "Solid performance across primary technical rounds.", body_style))
    story.append(Spacer(1, 10))

    # Disclaimer Note
    disclaimer = "<font color='#6b7280'><b>Note:</b> DeviX simulated outcomes are educational benchmarks to assist your practice routine. They do not constitute an employer's official hiring decision.</font>"
    story.append(Paragraph(disclaimer, body_style))
    story.append(Spacer(1, 15))

    # Section-wise breakdown
    story.append(Paragraph("Section-by-Section Score Breakdown", heading2_style))
    section_rows = [["Section Name", "Type", "Questions", "Score"]]
    for sec in session.sections.all():
        section_rows.append([
            sec.name,
            sec.get_section_type_display(),
            str(sec.question_count),
            f"{sec.score:.1f}%"
        ])
    sec_table = Table(section_rows, colWidths=[180, 180, 80, 100])
    sec_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
    ]))
    story.append(sec_table)
    story.append(Spacer(1, 15))

    # Detailed Question Transcript
    story.append(Paragraph("Question & Answer Transcripts", heading2_style))
    evaluations = AnswerEvaluation.objects.filter(
        candidate_answer__interview_question__session=session
    ).select_related('candidate_answer__interview_question')

    for idx, ev in enumerate(evaluations, start=1):
        iq = ev.candidate_answer.interview_question
        q_header = f"<b>Q{idx}: {iq.question_text}</b> (Score: {ev.score:.1f}/100)"
        story.append(Paragraph(q_header, body_style))
        story.append(Spacer(1, 2))
        cand_ans = f"<i>Your Answer:</i> {ev.candidate_answer.answer_text}"
        story.append(Paragraph(cand_ans, body_style))
        story.append(Spacer(1, 2))
        feedback = f"<i>Feedback:</i> {ev.feedback}"
        story.append(Paragraph(feedback, body_style))
        story.append(Spacer(1, 8))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
