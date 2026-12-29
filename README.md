*FULL `README.md` - create file `README.md` next to `app.py`, paste this:*
# 🎯 CV Matcher AI

AI tool for South African job seekers. Upload your CV and a job advert, get a match score, a tailored designed CV, a cover letter PDF, real matching jobs, and free upskill links for skills you're missing.

Built with Streamlit, Groq AI, Adzuna Jobs API, and PyMuPDF.

## Features

- **Upload anything** - CV and job as PDF, TXT, or image screenshot (PNG/JPG/WEBP, AI reads the image)
- **Match score** - honest 0-100% score, skills you have, missing skills, rewritten CV bullets, advice
- **AI CV Generator / Editor** - rewrites your CV tailored to the job in human style, editable, download as designed PDF
    - 4 design themes: Professional, Modern Tech, Simple & Clean, Creative
    - Coloured header, section lines, skill pills
- **Cover Letter Generator** - for the uploaded job AND for each suggested job, download as PDF
- **Real Jobs** - live listings from Adzuna South Africa (company, location, salary when available), Jobicy, Arbeitnow, RemoteOK
    - No paywall job boards (PNet/Careers24/Indeed links are blocked)
    - Ranked by match % against your CV
- **Save Jobs** - bookmark jobs, saved in sidebar, persists after restart in `saved_jobs.json`
- **One-Click Re-Match** - score your CV against any suggested job instantly
- **Upskill** - for each missing skill: free YouTube, Alison, Coursera, Udemy links

## Project Structure

Match My CV/
├── app.py              # Streamlit UI, PDF design, save jobs
├── matcher/
│   ├── ai.py           # Groq AI: matching, image reading, CV + cover letter generation
│   └── jobs.py         # Adzuna + free job APIs, ranking, upskill links
├── .env                # Your API keys (NEVER share or screenshot this)
├── saved_jobs.json     # Created automatically when you save a job
└── README.md

## Setup

### 1. Install packages
```powershell
pip install streamlit groq pymupdf requests
### 2. Get free API keys
- *Groq* (AI): console.groq.com -> API Keys -> Create
- *Adzuna* (SA jobs): developer.adzuna.com -> Sign up -> Create app -> Application ID + Application Key

### 3. Create `.env` file
In the project root, next to `app.py` (NOT inside `matcher/`):
GROQ_API_KEY=gsk_your_key
ADZUNA_APP_ID=your_app_id
ADZUNA_APP_KEY=your_app_key
No quotes, no spaces.

### 4. Run
cd "C:\Users\User\Downloads\Match My CV"
python -m streamlit run app.py
Open the Local URL shown in terminal, usually http://localhost:8501

## How To Use

1. Upload CV (PDF/TXT/image) - text fills the box, check it
2. Upload or paste job advert - screenshot of a job post works
3. Set location, e.g. `Gauteng South Africa`
4. Click *🚀 Match My CV*
5. Read score, have/missing skills, rewritten bullets
6. Click *✉️ Generate Cover Letter* and/or *✨ Generate Tailored CV*, edit text, download PDF
7. Browse real jobs, *🔖 Save*, *🎯 Match Me*, or *✉️ Cover Letter* per job
8. Use *📚 Upskill* links to learn missing skills for free

## Troubleshooting
Problem | Fix
`Add both CV and job first` but uploaded | Restart Streamlit, hard refresh Ctrl+Shift+R. Check green "loaded: X chars"
`WARNING: .env file not found` | `.env` must be next to `app.py`, not in `matcher/`, not named `.env.txt`
`Groq key loaded: False` | Check `.env` spelling, no quotes around key
`Adzuna keys missing` | Add `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` to `.env`
`Adzuna status: 401` | Wrong Adzuna ID/Key
`model_not_found` 404 | Groq retired model. Text model is `openai/gpt-oss-120b` in `matcher/ai.py`
`fitz API is deprecated` warning | Use `import pymupdf as fitz`
Job site asks subscription | Old version. Update `matcher/jobs.py`, paywall sites are blocked
Image upload fails | Vision model may be retired, check terminal `IMAGE OCR ERROR`
`app.py` is 75 lines | Wrong file pasted. Real `app.py` starts `import streamlit as st`, `ai.py` starts `import os, json`
Terminal should show on Match:
Groq key loaded: True
Adzuna status: 200
Adzuna found 15 jobs
## Security

- Never share, screenshot, or commit `.env`
- If keys leak, rotate them immediately in Groq/Adzuna dashboards and update `.env`
- Add `.env` to `.gitignore` before pushing to GitHub:
.env
saved_jobs.json
__pycache__/
## Notes

- AI rewrites use only facts from your CV, it is instructed not to invent jobs, degrees, or skills. Always read and edit generated CV/cover letter before sending.
- Suggested job re-match score is estimated from title + snippet, not the full advert.
- Adzuna free tier: about 1000 calls/month.

## Roadmap

- [ ] Deploy online (Streamlit Cloud)
- [ ] User accounts / login
- [ ] Application tracker (applied, interview, rejected)
- [ ] Email job alerts
- [ ] More CV templates with photo

## License

Personal project, free to use and modify.

Save as `README.md`. Want next step deploy online so other people can use it, or application tracker first?
