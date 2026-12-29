import streamlit as st, json, textwrap
from pathlib import Path
from matcher.ai import match_cv, extract_text_from_image, generate_cover_letter, generate_cv
from matcher.jobs import search_jobs, upskill_links
import pymupdf as fitz

st.set_page_config(page_title="CV Matcher AI", page_icon="🎯", layout="wide")
st.markdown("""<style>
.stApp{background:linear-gradient(135deg,#0f172a,#1e293b);color:white}
h1,h2,h3,p,li,label{color:white!important}
.stTextArea textarea,.stTextInput input{background:#1e293b;color:white;border:1px solid #334155;border-radius:12px}
.stButton button{background:linear-gradient(90deg,#06b6d4,#8b5cf6);color:white;border:none;border-radius:12px;padding:10px;font-weight:bold;width:100%}
.card{background:#1e293b;border:1px solid #334155;border-radius:16px;padding:20px;margin:10px 0}
.pill-have{background:#064e3b;color:#6ee7b7;padding:6px 12px;border-radius:999px;display:inline-block;margin:4px}
.pill-missing{background:#450a0a;color:#fca5a5;padding:6px 12px;border-radius:999px;display:inline-block;margin:4px}
a{color:#22d3ee!important;text-decoration:none;font-weight:bold}
.score{font-size:72px;font-weight:bold;text-align:center}
</style>""", unsafe_allow_html=True)

def make_pdf(text, title="Cover Letter"):
    doc=fitz.open(); lines=[]
    for para in text.split("\n"): lines+=textwrap.wrap(para,width=95) or [""]
    for start in range(0,len(lines),45):
        page=doc.new_page(width=595,height=842); y=60
        if start==0:
            page.insert_text((50,y),title,fontsize=16,fontname="hebo"); y+=35
        for line in lines[start:start+45]:
            page.insert_text((50,y),line,fontsize=11,fontname="helv"); y+=16
    return doc.tobytes()

def make_styled_cv_pdf(text, style="Professional"):
    themes={"Professional":((15,23,42),(6,182,212)),"Modern Tech":((30,27,75),(139,92,246)),
            "Simple & Clean":((31,41,55),(34,197,94)),"Creative":((76,5,25),(244,63,94))}
    dark,accent=themes.get(style,themes["Professional"])
    dark=tuple(c/255 for c in dark); accent=tuple(c/255 for c in accent)
    lines=[l.rstrip() for l in text.strip().split("\n")]
    name=lines[0] if lines else "Your Name"; subtitle=lines[1] if len(lines)>1 else ""; body=lines[2:]
    doc=fitz.open(); page=doc.new_page(width=595,height=842)
    page.draw_rect(fitz.Rect(0,0,595,110),color=dark,fill=dark)
    page.draw_rect(fitz.Rect(0,110,595,118),color=accent,fill=accent)
    page.insert_text((40,55),name[:40],fontsize=26,fontname="hebo",color=(1,1,1))
    page.insert_text((40,85),subtitle[:90],fontsize=11,fontname="helv",color=(0.85,0.9,1))
    page.draw_rect(fitz.Rect(0,118,8,842),color=accent,fill=accent)
    y=150
    def check(page,y):
        if y>790:
            p=doc.new_page(width=595,height=842)
            p.draw_rect(fitz.Rect(0,0,8,842),color=accent,fill=accent)
            return p,50
        return page,y
    for line in body:
        if not line.strip(): y+=8; continue
        page,y=check(page,y)
        if line.strip().isupper() and len(line.strip())<35:
            y+=10; page.insert_text((40,y),line.strip(),fontsize=13,fontname="hebo",color=dark)
            page.draw_line(fitz.Point(40,y+6),fitz.Point(555,y+6),color=accent,width=1.5); y+=22
        elif line.strip().startswith(("-","•")):
            bullet=line.strip().lstrip("-• ").strip()
            for i,part in enumerate(textwrap.wrap(bullet,width=88)):
                page,y=check(page,y)
                page.insert_text((50,y),("•  " if i==0 else "    ")+part,fontsize=10.5,fontname="helv",color=(0.15,0.15,0.15)); y+=15
        elif "," in line and len(line)<220 and y<340:
            x=40
            for skill in [s.strip() for s in line.split(",") if s.strip()][:14]:
                w=len(skill)*6.2+18
                if x+w>555: x=40; y+=26
                page.draw_rect(fitz.Rect(x,y-13,x+w,y+5),color=accent,fill=(0.93,0.97,1))
                page.insert_text((x+9,y),skill,fontsize=9,fontname="hebo",color=dark); x+=w+8
            y+=28
        else:
            is_title=" - " in line or "(" in line
            for part in textwrap.wrap(line.strip(),width=92):
                page,y=check(page,y)
                page.insert_text((40,y),part,fontsize=11 if is_title else 10.5,
                    fontname="hebo" if is_title else "helv",color=dark if is_title else (0.2,0.2,0.2)); y+=16
    return doc.tobytes()

SAVED_FILE=Path(__file__).parent/"saved_jobs.json"
def load_saved():
    try: return json.loads(SAVED_FILE.read_text())
    except: return []
def save_saved(jobs): SAVED_FILE.write_text(json.dumps(jobs,indent=2))
if "saved_jobs" not in st.session_state: st.session_state.saved_jobs=load_saved()
with st.sidebar:
    st.header(f"🔖 Saved Jobs ({len(st.session_state.saved_jobs)})")
    if not st.session_state.saved_jobs: st.write("No saved jobs yet.")
    for i,job in enumerate(st.session_state.saved_jobs):
        st.markdown(f"**[{job['title']}]({job['url']})**\n\n{job.get('company','')} 📍 {job.get('location','')} • {job.get('match',0)}%")
        if st.button("🗑️ Remove",key=f"remove_{i}"):
            st.session_state.saved_jobs.pop(i); save_saved(st.session_state.saved_jobs); st.rerun()
        st.divider()
    if st.session_state.saved_jobs and st.button("Clear All Saved"):
        st.session_state.saved_jobs=[]; save_saved([]); st.rerun()

IMAGE_TYPES=["png","jpg","jpeg","webp"]; ALL_TYPES=["pdf","txt"]+IMAGE_TYPES
def read_upload(uploaded):
    ext=uploaded.name.lower().split(".")[-1]
    if ext in IMAGE_TYPES:
        with st.spinner("📸 Reading image..."): return extract_text_from_image(uploaded)
    if ext=="pdf":
        doc=fitz.open(stream=uploaded.getvalue(),filetype="pdf")
        return "\n".join([p.get_text() for p in doc])
    return uploaded.getvalue().decode("utf-8",errors="ignore")
for k,v in [("cv_text",""),("job_text",""),("last_cv_file",None),("last_job_file",None)]:
    if k not in st.session_state: st.session_state[k]=v

st.title("🎯 CV Matcher AI")
st.write("Upload CV + job PDF/TXT/IMAGE. Score, designed CV, cover letter PDF, real SA jobs, upskill.")
col1,col2=st.columns(2)
with col1:
    st.subheader("📄 Your CV")
    cv_upload=st.file_uploader("Upload CV (PDF/TXT/Image)",type=ALL_TYPES,key="cv_upload")
    if cv_upload and cv_upload.name!=st.session_state.last_cv_file:
        st.session_state.cv_text=read_upload(cv_upload); st.session_state.last_cv_file=cv_upload.name
        st.session_state.pop("uploaded_cover",None); st.session_state.pop("generated_cv",None)
    if cv_upload and cv_upload.name.lower().split(".")[-1] in IMAGE_TYPES: st.image(cv_upload,use_container_width=True)
    if st.session_state.cv_text: st.success(f"CV loaded: {len(st.session_state.cv_text)} chars")
    st.text_area("CV text",height=300,key="cv_text")
with col2:
    st.subheader("💼 Job Description")
    job_upload=st.file_uploader("Upload Job (PDF/TXT/Image)",type=ALL_TYPES,key="job_upload")
    if job_upload and job_upload.name!=st.session_state.last_job_file:
        st.session_state.job_text=read_upload(job_upload); st.session_state.last_job_file=job_upload.name
        st.session_state.pop("uploaded_cover",None); st.session_state.pop("generated_cv",None)
    if job_upload and job_upload.name.lower().split(".")[-1] in IMAGE_TYPES: st.image(job_upload,use_container_width=True)
    if st.session_state.job_text: st.success(f"Job loaded: {len(st.session_state.job_text)} chars")
    st.text_area("Job text",height=300,key="job_text")
    location=st.text_input("Job search location",value="Gauteng South Africa")

if st.button("🚀 Match My CV"):
    cv_text,job_text=st.session_state.cv_text.strip(),st.session_state.job_text.strip()
    if not cv_text or not job_text: st.warning(f"Add both first - CV: {len(cv_text)}, Job: {len(job_text)}")
    else:
        with st.spinner("AI matching + searching real jobs..."):
            result=match_cv(cv_text,job_text); st.session_state.result=result
            keywords=result.get("have_skills",[])[:3] or ["general worker"]
            st.session_state.jobs=search_jobs(keywords,location,cv_text)
            st.session_state.tips=upskill_links(result.get("missing_skills",[]))

if "result" in st.session_state:
    r=st.session_state.result; score=r["score"]
    color="#22c55e" if score>=70 else "#eab308" if score>=40 else "#ef4444"
    st.markdown(f'<div class="card"><div class="score" style="color:{color}">{score}%</div><p style="text-align:center">{r["summary"]}</p><p style="text-align:center">💡 {r["advice"]}</p></div>',unsafe_allow_html=True)
    c1,c2=st.columns(2)
    with c1:
        st.subheader("✅ Skills You Have")
        st.markdown("".join([f'<span class="pill-have">{s}</span>' for s in r["have_skills"]]),unsafe_allow_html=True)
    with c2:
        st.subheader("❌ Missing Skills")
        st.markdown("".join([f'<span class="pill-missing">{s}</span>' for s in r["missing_skills"]]),unsafe_allow_html=True)
    st.subheader("✍️ Rewritten Bullets")
    for b in r["rewritten_bullets"]: st.markdown(f'<div class="card">• {b}</div>',unsafe_allow_html=True)

    st.subheader("✉️ Cover Letter For Uploaded Job")
    if st.button("✉️ Generate Cover Letter For This Job",key="cover_uploaded"):
        with st.spinner("Writing cover letter..."):
            st.session_state.uploaded_cover=generate_cover_letter(st.session_state.cv_text,"the advertised position","your company",st.session_state.job_text)
        st.rerun()
    if st.session_state.get("uploaded_cover"):
        st.text_area("✉️ Cover Letter - Uploaded Job",value=st.session_state.uploaded_cover,height=400,key="uploaded_cover_text")
        st.download_button("⬇️ Download Cover Letter PDF",data=make_pdf(st.session_state.uploaded_cover),
            file_name="cover_letter_uploaded_job.pdf",mime="application/pdf",key="dl_uploaded_cover")

    st.subheader("📝 AI CV Generator / Editor")
    cv_style=st.selectbox("🎨 CV Design Theme",["Professional","Modern Tech","Simple & Clean","Creative"],key="cv_style")
    if st.button("✨ Generate Tailored CV For This Job",key="gen_cv"):
        with st.spinner("Rewriting + designing your CV..."):
            st.session_state.generated_cv=generate_cv(st.session_state.cv_text,st.session_state.job_text,cv_style)
        st.rerun()
    if st.session_state.get("generated_cv"):
        edited_cv=st.text_area("✏️ Edit CV text (design updates on download)",value=st.session_state.generated_cv,height=500,key="edited_cv")
        pl=edited_cv.strip().split("\n")
        st.markdown(f'<div style="background:#0f172a;border-top:6px solid #06b6d4;border-radius:12px;padding:24px"><h2 style="color:white;margin:0">{pl[0] if pl else ""}</h2><p style="color:#93c5fd">{pl[1] if len(pl)>1 else ""}</p></div>',unsafe_allow_html=True)
        st.download_button("⬇️ Download Designed CV PDF",data=make_styled_cv_pdf(edited_cv,cv_style),
            file_name="my_tailored_cv.pdf",mime="application/pdf",key="dl_cv_pdf")
        st.download_button("⬇️ Download CV TXT",data=edited_cv,file_name="my_tailored_cv.txt",key="dl_cv_txt")

    st.subheader("🔍 Real Jobs That Match Your CV")
    saved_urls=[j["url"] for j in st.session_state.saved_jobs]
    for i,job in enumerate(st.session_state.get("jobs",[])):
        st.markdown(f'<div class="card"><a href="{job["url"]}" target="_blank">{job["title"]}</a><span style="float:right;color:#22c55e;font-weight:bold">{job.get("match",0)}% match</span><br><b>{job.get("company","")}</b> 📍 {job.get("location","")} • {job.get("source","")}<p>{job.get("snippet","")}...</p></div>',unsafe_allow_html=True)
        b1,b2,b3=st.columns(3)
        with b1:
            if job["url"] in saved_urls: st.button("✅ Saved",key=f"saved_{i}",disabled=True)
            elif st.button("🔖 Save Job",key=f"save_{i}"):
                st.session_state.saved_jobs.append(job); save_saved(st.session_state.saved_jobs); st.rerun()
        with b2:
            if st.button("🎯 Match Me",key=f"rematch_{i}"):
                with st.spinner("Matching..."):
                    st.session_state.rematch_job=job
                    st.session_state.rematch_result=match_cv(st.session_state.cv_text,f"{job['title']}\n{job.get('company','')}\n{job.get('snippet','')}")
                st.rerun()
        with b3:
            if st.button("✉️ Cover Letter",key=f"cover_{i}"):
                with st.spinner("Writing..."):
                    st.session_state.cover_job=job
                    st.session_state.cover_text=generate_cover_letter(st.session_state.cv_text,job["title"],job.get("company",""),job.get("snippet",""))
                st.rerun()
        if st.session_state.get("rematch_job",{}).get("url")==job["url"]:
            rr=st.session_state.rematch_result
            st.markdown(f'<div class="card"><b>🎯 Score: {rr["score"]}%</b><p>{rr["summary"]}</p><p>❌ Missing: {", ".join(rr["missing_skills"])}</p></div>',unsafe_allow_html=True)
        if st.session_state.get("cover_job",{}).get("url")==job["url"]:
            st.text_area("✉️ Cover Letter",value=st.session_state.cover_text,height=350,key=f"cover_text_{i}")
            st.download_button("⬇️ Download Cover Letter PDF",data=make_pdf(st.session_state.cover_text),
                file_name="cover_letter.pdf",mime="application/pdf",key=f"dl_{i}")

    st.subheader("📚 Upskill")
    for tip in st.session_state.get("tips",[]):
        st.markdown(f'<div class="card"><b>Learn: {tip["skill"]}</b><br>▶️ <a href="{tip["youtube"]}" target="_blank">YouTube</a> | 🎓 <a href="{tip["alison"]}" target="_blank">Alison</a> | 📖 <a href="{tip["coursera"]}" target="_blank">Coursera</a> | 💻 <a href="{tip["udemy"]}" target="_blank">Udemy</a></div>',unsafe_allow_html=True)