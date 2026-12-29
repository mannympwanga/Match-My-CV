import os, requests, re
from pathlib import Path
from urllib.parse import quote_plus

# Load .env manually, no extra package needed
env_file = Path(__file__).resolve().parent.parent / ".env"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

HEADERS = {"User-Agent": "Mozilla/5.0"}

def clean(text):
    return re.sub(r"<.*?>", "", text or "").strip()

def search_jobs(keywords, location="South Africa", cv_text=""):
    jobs = []
    query = " ".join(keywords[:3])
    jobs += adzuna_jobs(query, location)
    jobs += jobicy_jobs(keywords)
    jobs += arbeitnow_jobs(query)
    jobs += remoteok_jobs(keywords)
    jobs = dedupe(jobs)
    jobs = rank_jobs(jobs, keywords, cv_text)
    return jobs[:12]

def adzuna_jobs(query, location):
    app_id, app_key = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        print("Adzuna keys missing - check .env file next to app.py")
        return []
    where = location.replace("South Africa", "").strip()
    try:
        r = requests.get("https://api.adzuna.com/v1/api/jobs/za/search/1",
            params={"app_id": app_id, "app_key": app_key, "what": query, "where": where,
                    "results_per_page": 15, "content-type": "application/json", "sort_by": "relevance"},
            headers=HEADERS, timeout=10)
        print("Adzuna status:", r.status_code)
        out = []
        for j in r.json().get("results", []):
            salary = f"R{int(j['salary_min']):,}-R{int(j.get('salary_max', j['salary_min'])):,}" if j.get("salary_min") else ""
            out.append({"title": clean(j.get("title","")), "company": j.get("company",{}).get("display_name",""),
                "location": j.get("location",{}).get("display_name", location), "url": j.get("redirect_url",""),
                "snippet": clean(j.get("description",""))[:220],
                "source": "Adzuna SA" + (f" • {salary}" if salary else ""), "tags": []})
        print(f"Adzuna found {len(out)} jobs")
        return out
    except Exception as e:
        print("Adzuna failed:", e); return []

def jobicy_jobs(keywords):
    # Free remote jobs API, no subscription to view/apply
    try:
        r = requests.get("https://jobicy.com/api/v2/remote-jobs", params={"count": 30, "tag": keywords[0] if keywords else ""}, headers=HEADERS, timeout=10)
        return [{"title": j.get("jobTitle",""), "company": j.get("companyName",""), "location": j.get("jobGeo","Remote"),
                 "url": j.get("url",""), "snippet": clean(j.get("jobExcerpt",""))[:220], "source": "Jobicy", "tags": j.get("jobIndustry",[])}
                for j in r.json().get("jobs", [])[:8]]
    except Exception as e:
        print("Jobicy failed:", e); return []

def arbeitnow_jobs(query):
    try:
        r = requests.get("https://www.arbeitnow.com/api/job-board-api", params={"search": query}, headers=HEADERS, timeout=10)
        return [{"title": j.get("title",""), "company": j.get("company_name",""), "location": j.get("location","Remote"),
                 "url": j.get("url",""), "snippet": clean(j.get("description",""))[:220], "source": "Arbeitnow", "tags": j.get("tags",[])}
                for j in r.json().get("data", [])[:8]]
    except Exception as e:
        print("Arbeitnow failed:", e); return []

def remoteok_jobs(keywords):
    try:
        r = requests.get("https://remoteok.com/api", headers=HEADERS, timeout=10)
        out, kw = [], [k.lower() for k in keywords]
        for j in r.json()[1:60]:
            text = (j.get("position","") + " " + " ".join(j.get("tags",[]))).lower()
            if any(k in text for k in kw):
                out.append({"title": j.get("position",""), "company": j.get("company",""), "location": j.get("location","Remote"),
                            "url": j.get("url",""), "snippet": clean(j.get("description",""))[:220], "source": "RemoteOK", "tags": j.get("tags",[])})
        return out[:6]
    except Exception as e:
        print("RemoteOK failed:", e); return []

def dedupe(jobs):
    seen, out = set(), []
    for j in jobs:
        # Block paywall sites forever
        if any(x in j["url"] for x in ["pnet.co.za", "careers24.com", "indeed.com", "linkedin.com"]):
            continue
        key = j["url"].split("?")[0].lower()
        if key and key not in seen and j["title"]:
            seen.add(key); out.append(j)
    return out

def rank_jobs(jobs, keywords, cv_text):
    cv_low = cv_text.lower()
    for j in jobs:
        text = f'{j["title"]} {j["snippet"]} {" ".join(j.get("tags",[]))}'.lower()
        hits = sum(1 for k in keywords if k.lower() in text)
        cv_hits = sum(1 for w in re.findall(r"[a-z]{4,}", text) if w in cv_low)
        bonus = 15 if "Adzuna" in j["source"] else 0
        j["match"] = min(98, 40 + hits*20 + min(cv_hits,18) + bonus)
    return sorted(jobs, key=lambda x: x["match"], reverse=True)

def upskill_links(missing_skills):
    return [{"skill": s, "youtube": f"https://www.youtube.com/results?search_query={quote_plus(s)}+tutorial+for+beginners",
             "coursera": f"https://www.coursera.org/search?query={quote_plus(s)}",
             "udemy": f"https://www.udemy.com/courses/search/?q={quote_plus(s)}",
             "alison": f"https://alison.com/courses?query={quote_plus(s)}",
             "google": f"https://www.google.com/search?q=free+{quote_plus(s)}+course+South+Africa"} for s in missing_skills[:6]]