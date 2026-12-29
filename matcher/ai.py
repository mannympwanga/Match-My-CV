import os, json, re, base64
from pathlib import Path
from groq import Groq

env_file = Path(__file__).resolve().parent.parent / ".env"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
print("Groq key loaded:", bool(os.getenv("GROQ_API_KEY")))
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "openai/gpt-oss-120b"

def extract_text_from_image(uploaded):
    try:
        b64 = base64.b64encode(uploaded.getvalue()).decode()
        ext = uploaded.name.lower().split(".")[-1]
        mime = "image/png" if ext=="png" else "image/webp" if ext=="webp" else "image/jpeg"
        r = client.chat.completions.create(model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role":"user","content":[
                {"type":"text","text":"Extract ALL text from this CV or job image exactly. Return only text."},
                {"type":"image_url","image_url":{"url":f"data:{mime};base64,{b64}"}}]}], temperature=0.1)
        print(f"IMAGE OCR: {len(r.choices[0].message.content)} chars")
        return r.choices[0].message.content
    except Exception as e:
        print("IMAGE OCR ERROR:", e); return f"Image reading failed: {e}"

def match_cv(cv_text, job_text):
    prompt = f"""Compare CV to job. Return ONLY JSON:
{{"score":0,"summary":"","have_skills":[],"missing_skills":[],"rewritten_bullets":[],"advice":""}}
score 0-100, have/missing max 10, bullets 3, do not invent.
CV:\n{cv_text[:6000]}\nJOB:\n{job_text[:6000]}"""
    try:
        r = client.chat.completions.create(model=MODEL, messages=[{"role":"user","content":prompt}], temperature=0.3)
        raw = r.choices[0].message.content; print("RAW AI:", raw)
        raw = raw.strip().replace("```json","").replace("```","").strip()
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if m: raw = m.group(0)
        d = json.loads(raw)
        return {"score":int(d.get("score",0)),"summary":d.get("summary",""),"have_skills":d.get("have_skills",[]),
                "missing_skills":d.get("missing_skills",[]),"rewritten_bullets":d.get("rewritten_bullets",[]),"advice":d.get("advice","")}
    except Exception as e:
        print("AI ERROR:", e)
        return {"score":0,"summary":f"AI error: {e}","have_skills":[],"missing_skills":[],"rewritten_bullets":[],"advice":"Check .env"}

def generate_cover_letter(cv_text, job_title, company, job_text):
    prompt = f"""Write cover letter max 300 words, South African, human natural tone.
Vary sentence length. Banned words: delve, leverage, synergy, results-driven, passionate, dynamic, utilize.
Use ONLY CV facts. Job: {job_title} at {company}\nJob: {job_text[:3000]}\nCV: {cv_text[:5000]}
Return only letter, placeholders [Your Name] [Phone] [Email] if missing."""
    try:
        r = client.chat.completions.create(model=MODEL, messages=[{"role":"user","content":prompt}], temperature=0.7)
        return r.choices[0].message.content
    except Exception as e:
        return f"Error: {e}"

def generate_cv(cv_text, job_text, style="Professional"):
    prompt = f"""Rewrite this CV tailored to this job. Style: {style}
HUMANIZE RULES:
- Write like a real person, vary sentence length, some short, some longer
- Banned AI words: delve, leverage, synergy, results-driven, passionate professional, dynamic, utilize, spearheaded, furthermore, moreover, in conclusion
- Use plain strong verbs: built, fixed, helped, ran, wrote, tested, shipped
- Keep ALL real facts, names, dates, companies, qualifications exactly. NEVER invent jobs, degrees, skills, numbers
- If CV has numbers/results keep them, do not add fake ones
- Put job keywords naturally where true, for ATS
- First person summary 3-4 lines, sounds personal not corporate
FORMAT exactly plain text:
FULL NAME
Job Title | City | Phone | Email
(blank line)
PROFILE
...
(blank line)
SKILLS
skill, skill, skill
(blank line)
EXPERIENCE
Job Title - Company (dates)
- bullet
- bullet
(blank line)
EDUCATION
...
(blank line)
CERTIFICATES / PROJECTS (only if in original CV)
...
Return ONLY CV text, no markdown, no explanation.
ORIGINAL CV:\n{cv_text[:7000]}\nTARGET JOB:\n{job_text[:4000]}"""
    try:
        r = client.chat.completions.create(model=MODEL, messages=[{"role":"user","content":prompt}], temperature=0.75)
        text = r.choices[0].message.content.strip().replace("```","")
        print(f"CV GENERATED: {len(text)} chars")
        return text
    except Exception as e:
        print("CV GEN ERROR:", e); return f"Error: {e}"