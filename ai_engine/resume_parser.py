import io
import os
import re
import zipfile
import xml.etree.ElementTree as ET


def extract_text_from_uploaded_file(file_field):
    """
    Extracts plain text from an uploaded resume file (.txt, .md, .docx, .pdf).
    Uses Python stdlib for TXT/DOCX and falls back gracefully for PDF streams.
    """
    if not file_field:
        return ""

    filename = (getattr(file_field, 'name', '') or '').lower()
    try:
        file_field.seek(0)
        raw_bytes = file_field.read()
        file_field.seek(0)
    except Exception:
        try:
            with open(file_field.path, 'rb') as f:
                raw_bytes = f.read()
        except Exception:
            return ""

    if not raw_bytes:
        return ""

    # 1. Plain text / Markdown
    if filename.endswith(('.txt', '.md', '.rtf')):
        text = raw_bytes.decode('utf-8', errors='ignore')
        return clean_extracted_text(text)

    # 2. DOCX (OOXML zip archive)
    if filename.endswith('.docx'):
        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                if 'word/document.xml' in zf.namelist():
                    xml_content = zf.read('word/document.xml')
                    root = ET.fromstring(xml_content)
                    paragraphs = []
                    for elem in root.iter():
                        if elem.tag.endswith('}p'):
                            texts = [t.text for t in elem.iter() if t.tag.endswith('}t') and t.text]
                            if texts:
                                paragraphs.append(''.join(texts))
                    return clean_extracted_text('\n'.join(paragraphs))
        except Exception:
            pass

    # 3. PDF extraction (pypdf if available, otherwise zlib stream parser)
    if filename.endswith('.pdf'):
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(raw_bytes))
            pages = [p.extract_text() or '' for p in reader.pages]
            extracted = clean_extracted_text('\n'.join(pages))
            if len(extracted) > 40:
                return extracted
        except Exception:
            pass

        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(raw_bytes))
            pages = [p.extract_text() or '' for p in reader.pages]
            extracted = clean_extracted_text('\n'.join(pages))
            if len(extracted) > 40:
                return extracted
        except Exception:
            pass

        # Pure-Python PDF text stream extractor fallback
        extracted = extract_pdf_text_pure_python(raw_bytes)
        if extracted:
            return extracted

    # Generic fallback for unknown text-like uploads
    decoded = re.findall(r'[A-Za-z0-9@.,:/+\-#%&()\s]{4,}', raw_bytes.decode('latin-1', errors='ignore'))
    return clean_extracted_text(' '.join(decoded[:200]))


def extract_pdf_text_pure_python(raw_bytes):
    """Lightweight pure-Python PDF text extractor using zlib decompression."""
    import zlib
    chunks = []
    # Find compressed streams
    for match in re.finditer(rb'stream\r?\n(.*?)\r?\nendstream', raw_bytes, re.DOTALL):
        stream_data = match.group(1)
        decompressed = None
        for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
            try:
                decompressed = zlib.decompress(stream_data)
                break
            except Exception:
                continue
        target = decompressed if decompressed else stream_data
        try:
            text_src = target.decode('latin-1', errors='ignore')
        except Exception:
            continue

        # Extract strings inside parentheses in BT...ET text blocks
        for tj in re.findall(r'\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*(?:Tj|\'|\")', text_src):
            cleaned = tj.replace(r'\(', '(').replace(r'\)', ')').replace(r'\\', '\\')
            chunks.append(cleaned)
        for tj_arr in re.findall(r'\[(.*?)\]\s*TJ', text_src, re.DOTALL):
            parts = re.findall(r'\(([^()\\]*(?:\\.[^()\\]*)*)\)', tj_arr)
            if parts:
                chunks.append(''.join(parts))

    return clean_extracted_text(' '.join(chunks))


def clean_extracted_text(text):
    if not text:
        return ""
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()[:6000]


def serialize_saved_resume(resume_obj):
    """Converts a resumes.models.Resume object into concise structured text for interview personalization."""
    if not resume_obj:
        return ""

    parts = []
    if resume_obj.full_name:
        parts.append(f"Candidate Name: {resume_obj.full_name}")
    if resume_obj.target_role or resume_obj.job_title:
        parts.append(f"Target Role: {resume_obj.target_role or resume_obj.job_title}")
    if resume_obj.summary:
        parts.append(f"Summary: {resume_obj.summary}")

    skills = resume_obj.skills or {}
    if isinstance(skills, dict):
        skill_items = []
        for cat, vals in skills.items():
            if isinstance(vals, list) and vals:
                skill_items.append(f"{cat}: {', '.join(str(v) for v in vals)}")
            elif isinstance(vals, str) and vals.strip():
                skill_items.append(f"{cat}: {vals.strip()}")
        if skill_items:
            parts.append("Skills: " + " | ".join(skill_items))
    elif isinstance(skills, list) and skills:
        parts.append("Skills: " + ", ".join(str(s) for s in skills))

    experiences = resume_obj.experiences or []
    if experiences:
        exp_lines = []
        for exp in experiences[:4]:
            pos = exp.get('position', '')
            comp = exp.get('company', '')
            bullets = exp.get('bullet_points', [])
            if isinstance(bullets, list):
                b_str = "; ".join(str(b) for b in bullets[:3])
            else:
                b_str = str(bullets)
            exp_lines.append(f"- {pos} at {comp}: {b_str}")
        parts.append("Experience:\n" + "\n".join(exp_lines))

    projects = resume_obj.projects or []
    if projects:
        proj_lines = []
        for p in projects[:4]:
            name = p.get('name', 'Project')
            stack = p.get('tech_stack', '')
            desc = p.get('description', '')
            proj_lines.append(f"- {name} ({stack}): {desc}")
        parts.append("Projects:\n" + "\n".join(proj_lines))

    educations = resume_obj.educations or []
    if educations:
        edu_lines = [f"- {e.get('degree', '')} from {e.get('institution', '')}" for e in educations[:2]]
        parts.append("Education:\n" + "\n".join(edu_lines))

    return clean_extracted_text("\n\n".join(parts))


def extract_resume_highlights(resume_text, project_details=""):
    """
    Extracts concrete project names, technologies, and experience snippets from resume_text + project_details
    for deterministic fallback question generation when Gemini API is unavailable.
    """
    combined = f"{project_details or ''}\n{resume_text or ''}".strip()
    if not combined:
        return {"has_resume": False, "projects": [], "snippet": "", "keywords": []}

    lines = [ln.strip(" -•*\t") for ln in combined.splitlines() if len(ln.strip()) > 12]
    # Look for project-like lines
    project_mentions = []
    for ln in lines:
        low = ln.lower()
        if any(k in low for k in ['project', 'built', 'developed', 'architected', 'implemented', 'designed', 'system', 'app', 'platform', 'dashboard', 'campaign', 'audit', 'ledger']):
            project_mentions.append(ln[:140])
        if len(project_mentions) >= 3:
            break

    snippet = lines[0][:140] if lines else combined[:140]
    return {
        "has_resume": True,
        "projects": project_mentions,
        "snippet": snippet,
    }
