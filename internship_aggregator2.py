import streamlit as st
import requests
from bs4 import BeautifulSoup
import praw
from datetime import datetime, timedelta, date
import time
import re
from urllib.parse import quote
import json
import hashlib

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="InternHunt",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────────
# STYLES
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');

* { box-sizing: border-box; }

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.main-header {
    font-family: 'Space Mono', monospace;
    font-size: 2.4rem;
    font-weight: 700;
    color: #0f0f0f;
    letter-spacing: -2px;
    border-bottom: 3px solid #00e5a0;
    padding-bottom: 0.4rem;
    margin-bottom: 0.5rem;
    display: inline-block;
}

.sub-header {
    font-size: 0.95rem;
    color: #888;
    margin-bottom: 2rem;
    letter-spacing: 0.5px;
}

.section-label {
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: #999;
    margin-bottom: 0.8rem;
    margin-top: 1.5rem;
}

/* ── CARD ── */
.icard {
    background: #fff;
    border: 1px solid #e8e8e8;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 0.8rem;
    position: relative;
    transition: box-shadow 0.15s ease, transform 0.15s ease;
}
.icard:hover {
    box-shadow: 0 6px 24px rgba(0,0,0,0.08);
    transform: translateY(-1px);
}
.icard.expired {
    opacity: 0.45;
    border-left: 3px solid #ff4444;
}
.icard.fresh {
    border-left: 3px solid #00e5a0;
}
.icard.recent {
    border-left: 3px solid #f5c518;
}
.icard.old {
    border-left: 3px solid #ccc;
}

.card-title {
    font-size: 1.05rem;
    font-weight: 600;
    color: #111;
    margin-bottom: 0.2rem;
    line-height: 1.3;
}
.card-company {
    font-size: 0.88rem;
    color: #555;
    font-weight: 500;
    margin-bottom: 0.5rem;
}
.card-meta {
    font-size: 0.8rem;
    color: #888;
    display: flex;
    flex-wrap: wrap;
    gap: 0.8rem;
    align-items: center;
}
.card-meta span {
    display: flex;
    align-items: center;
    gap: 0.25rem;
}

/* ── BADGES ── */
.badge {
    display: inline-block;
    padding: 0.18rem 0.6rem;
    border-radius: 20px;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}
.badge-platform-linkedin   { background: #0077b5; color: #fff; }
.badge-platform-internshala { background: #006FA8; color: #fff; }
.badge-platform-reddit     { background: #ff4500; color: #fff; }
.badge-platform-unstop     { background: #7b2ff7; color: #fff; }
.badge-platform-wellfound  { background: #1a1a1a; color: #fff; }

.badge-fresh  { background: #d4faea; color: #00874f; }
.badge-recent { background: #fff8d4; color: #9a7800; }
.badge-old    { background: #f0f0f0; color: #777; }
.badge-expired { background: #ffe0e0; color: #cc0000; }

.badge-deadline { background: #fff0e0; color: #c25a00; }

/* ── QUEUE INDICATOR ── */
.queued-banner {
    font-size: 0.72rem;
    font-weight: 700;
    color: #00874f;
    background: #d4faea;
    border-radius: 6px;
    padding: 0.15rem 0.5rem;
    display: inline-block;
    margin-left: 0.5rem;
}

/* ── STAT BOX ── */
.stat-box {
    background: #0f0f0f;
    color: #fff;
    border-radius: 10px;
    padding: 1rem;
    text-align: center;
}
.stat-num {
    font-family: 'Space Mono', monospace;
    font-size: 1.8rem;
    font-weight: 700;
    color: #00e5a0;
}
.stat-lbl {
    font-size: 0.75rem;
    color: #aaa;
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-top: 0.2rem;
}

/* ── AGENT QUEUE PANEL ── */
.queue-panel {
    background: #0f0f0f;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    color: #fff;
    margin-bottom: 1rem;
}
.queue-panel h4 {
    font-family: 'Space Mono', monospace;
    color: #00e5a0;
    margin: 0 0 0.8rem 0;
    font-size: 0.9rem;
}

/* ── DOMAIN PILL ── */
.domain-pill {
    display: inline-block;
    padding: 0.3rem 0.9rem;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 600;
    cursor: pointer;
    margin-right: 0.4rem;
    margin-bottom: 0.4rem;
    border: 1.5px solid #ddd;
    background: #fff;
    color: #444;
    transition: all 0.15s;
}
.domain-pill:hover {
    border-color: #00e5a0;
    color: #00874f;
}

.info-box {
    background: #f7f9fc;
    border: 1px solid #e0e8f0;
    border-radius: 8px;
    padding: 1rem 1.2rem;
    font-size: 0.85rem;
    color: #555;
    margin: 0.8rem 0;
}
.warn-box {
    background: #fffbf0;
    border: 1px solid #f5d76e;
    border-radius: 8px;
    padding: 0.8rem 1.2rem;
    font-size: 0.82rem;
    color: #7a5c00;
    margin: 0.6rem 0;
}
.err-box {
    background: #fff5f5;
    border: 1px solid #fcc;
    border-radius: 8px;
    padding: 0.8rem 1.2rem;
    font-size: 0.82rem;
    color: #990000;
    margin: 0.6rem 0;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────
for key, default in {
    'agent_queue': [],          # list of listing dicts queued for auto-apply
    'agent_queue_ids': set(),   # set of IDs for quick lookup
    'search_history': [],
    'last_search': '',
    'last_results': {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ─────────────────────────────────────────────
# DATE / FRESHNESS UTILITIES
# ─────────────────────────────────────────────
FRESHNESS_DAYS = {
    'fresh': 7,
    'recent': 14,
}

def listing_id(title, company, platform):
    """Stable unique ID for dedup / agent queue."""
    raw = f"{platform}::{company}::{title}".lower().strip()
    return hashlib.md5(raw.encode()).hexdigest()[:12]

def parse_relative_date(text: str) -> datetime | None:
    """Parse 'X days ago', 'X hours ago', 'today', 'yesterday' → datetime."""
    if not text:
        return None
    text = text.lower().strip()
    now = datetime.now()
    try:
        if 'just now' in text or 'today' in text or 'hours ago' in text or 'hour ago' in text:
            m = re.search(r'(\d+)\s*hour', text)
            return now - timedelta(hours=int(m.group(1))) if m else now
        if 'yesterday' in text:
            return now - timedelta(days=1)
        m = re.search(r'(\d+)\s*day', text)
        if m:
            return now - timedelta(days=int(m.group(1)))
        m = re.search(r'(\d+)\s*week', text)
        if m:
            return now - timedelta(weeks=int(m.group(1)))
        m = re.search(r'(\d+)\s*month', text)
        if m:
            return now - timedelta(days=int(m.group(1)) * 30)
        # Try absolute date formats
        for fmt in ['%Y-%m-%d', '%d %b %Y', '%b %d, %Y', '%d/%m/%Y']:
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
    except Exception:
        pass
    return None

def parse_deadline(text: str) -> datetime | None:
    """Extract deadline date from text like 'Apply by 30 Jun 2025'."""
    if not text:
        return None
    text = text.strip()
    patterns = [
        r'apply\s+by\s+(\d{1,2}\s+\w+\s+\d{4})',
        r'deadline[:\s]+(\d{1,2}\s+\w+\s+\d{4})',
        r'last\s+date[:\s]+(\d{1,2}\s+\w+\s+\d{4})',
        r'closes?\s+on\s+(\d{1,2}\s+\w+\s+\d{4})',
        r'(\d{1,2}\s+\w+\s+\d{4})',
        r'(\d{1,2}/\d{1,2}/\d{4})',
        r'(\d{4}-\d{2}-\d{2})',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            raw = m.group(1)
            for fmt in ['%d %b %Y', '%d %B %Y', '%d/%m/%Y', '%Y-%m-%d']:
                try:
                    return datetime.strptime(raw.strip(), fmt)
                except ValueError:
                    continue
    return None

def freshness_label(posted_dt: datetime | None, deadline_dt: datetime | None):
    """Returns (css_class, badge_html)"""
    now = datetime.now()

    # Deadline takes priority
    if deadline_dt:
        if deadline_dt < now:
            return 'expired', f'<span class="badge badge-expired">⛔ Deadline passed</span>'
        days_left = (deadline_dt - now).days
        if days_left <= 3:
            return 'fresh', f'<span class="badge badge-deadline">🔥 {days_left}d left</span>'
        return 'fresh', f'<span class="badge badge-deadline">⏳ {days_left}d left</span>'

    if posted_dt is None:
        return 'old', '<span class="badge badge-old">📅 Unknown date</span>'

    age_days = (now - posted_dt).days
    if age_days <= FRESHNESS_DAYS['fresh']:
        return 'fresh', f'<span class="badge badge-fresh">🟢 {age_days}d ago</span>'
    elif age_days <= FRESHNESS_DAYS['recent']:
        return 'recent', f'<span class="badge badge-recent">🟡 {age_days}d ago</span>'
    else:
        return 'old', f'<span class="badge badge-old">⚪ {age_days}d ago</span>'

def is_within_cutoff(posted_dt: datetime | None, deadline_dt: datetime | None,
                     cutoff_date: date, hide_expired: bool) -> bool:
    now = datetime.now()
    # If expired and user wants to hide them
    if hide_expired and deadline_dt and deadline_dt < now:
        return False
    # If no dates at all → include (can't filter)
    if posted_dt is None and deadline_dt is None:
        return True
    # Posted-date filter
    if posted_dt:
        return posted_dt.date() >= cutoff_date
    return True

# ─────────────────────────────────────────────
# HTTP HELPER
# ─────────────────────────────────────────────
def safe_request(url, headers=None, timeout=12, retries=2):
    default_headers = {
        'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                       'AppleWebKit/537.36 (KHTML, like Gecko) '
                       'Chrome/124.0.0.0 Safari/537.36'),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'DNT': '1',
        'Connection': 'keep-alive',
    }
    if headers:
        default_headers.update(headers)
    for attempt in range(retries + 1):
        try:
            r = requests.get(url, headers=default_headers, timeout=timeout)
            r.raise_for_status()
            return r
        except requests.exceptions.HTTPError as e:
            code = e.response.status_code
            if code == 403:
                return None
            if code == 429 and attempt < retries:
                time.sleep(5)
                continue
            return None
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            if attempt < retries:
                time.sleep(2 ** attempt)
                continue
            return None
        except Exception:
            return None
    return None

# ─────────────────────────────────────────────
# SCRAPERS
# ─────────────────────────────────────────────

def scrape_internshala(search_term="", location=""):
    internships = []
    try:
        base_url = "https://internshala.com/internships"
        if search_term:
            url = f"{base_url}/keywords-{quote(search_term.replace(' ', '-'))}"
        else:
            url = base_url
        if location:
            url += f"/location-{quote(location.replace(' ', '-'))}"

        response = safe_request(url)
        if not response:
            return [], "Internshala blocked the request. Try again in a few minutes."

        soup = BeautifulSoup(response.content, 'html.parser')
        containers = soup.select('.individual_internship') or \
                     soup.find_all('div', class_=lambda x: x and 'internship' in x.lower())

        for item in containers[:20]:
            try:
                title_e = (item.select_one('.job-internship-name') or
                           item.select_one('h3') or
                           item.select_one('a[href*="/internship/"]'))
                title = title_e.get_text(strip=True) if title_e else "N/A"

                company_e = item.select_one('.company-name') or item.select_one('.heading_6')
                company = company_e.get_text(strip=True) if company_e else "N/A"

                loc_e = item.select_one('#location_names') or item.select_one('[class*="location"]')
                loc_text = loc_e.get_text(strip=True) if loc_e else "Remote/Not specified"

                stipend_e = item.select_one('.stipend') or item.select_one('[class*="stipend"]')
                stipend = "Not disclosed"
                if stipend_e:
                    st_text = stipend_e.get_text(strip=True)
                    if '₹' in st_text or 'stipend' in st_text.lower():
                        stipend = st_text

                duration_e = item.select_one('.duration')
                duration = duration_e.get_text(strip=True) if duration_e else "Not specified"

                link_e = item.select_one('a[href*="/internship/"]')
                link = ("https://internshala.com" + link_e['href']
                        if link_e and link_e.get('href') else "#")

                # ── Date extraction ──
                posted_raw = ""
                deadline_raw = ""

                posted_e = (item.select_one('.status-success') or
                            item.select_one('[class*="posted"]') or
                            item.select_one('.date'))
                if posted_e:
                    posted_raw = posted_e.get_text(strip=True)

                deadline_e = (item.select_one('[class*="deadline"]') or
                              item.select_one('[class*="apply_by"]') or
                              item.select_one('.apply-by'))
                if deadline_e:
                    deadline_raw = deadline_e.get_text(strip=True)

                # Fallback: scan all text for deadline keywords
                if not deadline_raw:
                    full_text = item.get_text(" ", strip=True)
                    m = re.search(r'(apply\s+by|deadline)[:\s]+([^|•\n]+)', full_text, re.IGNORECASE)
                    if m:
                        deadline_raw = m.group(2).strip()

                posted_dt = parse_relative_date(posted_raw)
                deadline_dt = parse_deadline(deadline_raw)

                lid = listing_id(title, company, 'Internshala')
                internships.append({
                    'id': lid,
                    'title': title, 'company': company,
                    'location': loc_text, 'stipend': stipend,
                    'duration': duration, 'link': link,
                    'posted_raw': posted_raw or 'Recently',
                    'deadline_raw': deadline_raw,
                    'posted_dt': posted_dt,
                    'deadline_dt': deadline_dt,
                    'platform': 'Internshala',
                })
            except Exception:
                continue

        if not internships:
            return [], "No results found on Internshala. Site structure may have changed."
        return internships, None
    except Exception as e:
        return [], f"Internshala error: {e}"


def scrape_linkedin(search_term="", location=""):
    jobs = []
    try:
        keywords = quote((search_term + " internship") if search_term else "internship")
        loc = quote(location) if location else "India"
        url = (f"https://www.linkedin.com/jobs/search?"
               f"keywords={keywords}&location={loc}&f_TPR=r604800&f_JT=I")

        response = safe_request(url)
        if not response:
            return [], "LinkedIn is blocking requests. This is common without auth — try later."

        soup = BeautifulSoup(response.content, 'html.parser')
        cards = (soup.find_all('div', class_=lambda x: x and 'job-search-card' in str(x).lower()) or
                 soup.find_all('li', class_=lambda x: x and 'job' in str(x).lower()))

        for card in cards[:20]:
            try:
                title_e = card.select_one('.base-search-card__title') or card.select_one('h3')
                title = title_e.get_text(strip=True) if title_e else "N/A"

                company_e = card.select_one('.base-search-card__subtitle') or card.select_one('[class*="company"]')
                company = company_e.get_text(strip=True) if company_e else "N/A"

                loc_e = card.select_one('.job-search-card__location') or card.select_one('[class*="location"]')
                loc_text = loc_e.get_text(strip=True) if loc_e else "Not specified"

                link_e = card.select_one('a[href*="/jobs/view/"]')
                link = link_e['href'].split('?')[0] if link_e and link_e.get('href') else "#"
                if link and not link.startswith('http'):
                    link = "https://www.linkedin.com" + link

                time_e = card.select_one('time') or card.select_one('.job-search-card__listdate')
                posted_raw = ""
                if time_e:
                    posted_raw = time_e.get('datetime', '') or time_e.get_text(strip=True)

                posted_dt = parse_relative_date(posted_raw)

                lid = listing_id(title, company, 'LinkedIn')
                jobs.append({
                    'id': lid,
                    'title': title, 'company': company,
                    'location': loc_text, 'stipend': "Check listing",
                    'duration': "Check listing", 'link': link,
                    'posted_raw': posted_raw or 'Recently',
                    'deadline_raw': '',
                    'posted_dt': posted_dt,
                    'deadline_dt': None,
                    'platform': 'LinkedIn',
                })
            except Exception:
                continue

        if not jobs:
            return [], "No LinkedIn jobs found (may require login for full results)."
        return jobs, None
    except Exception as e:
        return [], f"LinkedIn error: {e}"


def get_reddit_internships(search_term="internship"):
    posts = []
    subreddits = ['cscareerquestions', 'internships', 'forhire', 'jobbit',
                  'cybersecurity', 'MachineLearning', 'learnmachinelearning']
    try:
        reddit = praw.Reddit(
            client_id=st.secrets.get("REDDIT_CLIENT_ID",
                       st.session_state.get("REDDIT_CLIENT_ID", "")),
            client_secret=st.secrets.get("REDDIT_CLIENT_SECRET",
                          st.session_state.get("REDDIT_CLIENT_SECRET", "")),
            user_agent="InternHunt/2.0"
        )

        seen = set()
        kws = search_term.lower().split()

        for sub_name in subreddits:
            try:
                sub = reddit.subreddit(sub_name)
                for post in list(sub.hot(limit=20)) + list(sub.new(limit=15)):
                    combined = (post.title + " " + post.selftext).lower()
                    if any(kw in combined for kw in kws) and post.id not in seen:
                        seen.add(post.id)
                        posted_dt = datetime.fromtimestamp(post.created_utc)
                        # Try to find deadline in post body
                        deadline_raw = ""
                        m = re.search(r'(apply\s+by|deadline)[:\s]+([^|\n.]+)',
                                      post.selftext, re.IGNORECASE)
                        if m:
                            deadline_raw = m.group(2).strip()
                        deadline_dt = parse_deadline(deadline_raw)

                        lid = listing_id(post.title, str(post.author), 'Reddit')
                        posts.append({
                            'id': lid,
                            'title': post.title,
                            'company': f"r/{sub_name}",
                            'location': 'Online',
                            'stipend': '',
                            'duration': '',
                            'text': post.selftext[:300] + "..." if len(post.selftext) > 300 else post.selftext,
                            'upvotes': post.score,
                            'comments': post.num_comments,
                            'link': f"https://reddit.com{post.permalink}",
                            'posted_raw': posted_dt.strftime('%Y-%m-%d'),
                            'deadline_raw': deadline_raw,
                            'posted_dt': posted_dt,
                            'deadline_dt': deadline_dt,
                            'platform': 'Reddit',
                        })
            except Exception:
                continue

        posts.sort(key=lambda x: x['upvotes'], reverse=True)
        return posts[:20], None
    except Exception as e:
        msg = str(e)
        if '401' in msg or '403' in msg:
            return [], "Reddit API auth failed. Add credentials in sidebar."
        return [], f"Reddit error: {msg}"


def scrape_unstop(search_term="", location=""):
    """Scrape Unstop (formerly Dare2Compete) opportunities."""
    results = []
    try:
        keywords = quote(search_term) if search_term else "software"
        url = f"https://unstop.com/internships?search={keywords}&oppType=internship"

        response = safe_request(url)
        if not response:
            return [], "Unstop blocked the request."

        soup = BeautifulSoup(response.content, 'html.parser')
        cards = (soup.find_all('div', class_=lambda x: x and 'opportunity' in str(x).lower()) or
                 soup.find_all('div', class_=lambda x: x and 'card' in str(x).lower()))

        for card in cards[:15]:
            try:
                title_e = card.select_one('h2') or card.select_one('h3') or card.select_one('[class*="title"]')
                title = title_e.get_text(strip=True) if title_e else "N/A"
                if title == "N/A":
                    continue

                company_e = card.select_one('[class*="org"]') or card.select_one('[class*="company"]')
                company = company_e.get_text(strip=True) if company_e else "N/A"

                deadline_e = card.select_one('[class*="deadline"]') or card.select_one('[class*="end"]')
                deadline_raw = deadline_e.get_text(strip=True) if deadline_e else ""
                deadline_dt = parse_deadline(deadline_raw)

                link_e = card.select_one('a[href]')
                link = link_e['href'] if link_e else "#"
                if link and not link.startswith('http'):
                    link = "https://unstop.com" + link

                lid = listing_id(title, company, 'Unstop')
                results.append({
                    'id': lid,
                    'title': title, 'company': company,
                    'location': 'India / Remote',
                    'stipend': 'Check listing', 'duration': 'Check listing',
                    'link': link,
                    'posted_raw': 'Recently',
                    'deadline_raw': deadline_raw,
                    'posted_dt': None,
                    'deadline_dt': deadline_dt,
                    'platform': 'Unstop',
                })
            except Exception:
                continue

        if not results:
            return [], "No Unstop results. Site may have changed structure."
        return results, None
    except Exception as e:
        return [], f"Unstop error: {e}"

# ─────────────────────────────────────────────
# CARD RENDERER
# ─────────────────────────────────────────────
def render_card(job, cutoff_date, hide_expired):
    posted_dt = job.get('posted_dt')
    deadline_dt = job.get('deadline_dt')

    if not is_within_cutoff(posted_dt, deadline_dt, cutoff_date, hide_expired):
        return  # skip silently

    css_class, freshness_badge = freshness_label(posted_dt, deadline_dt)
    platform = job.get('platform', '').lower().replace('/', '').replace(' ', '')
    lid = job.get('id', '')
    is_queued = lid in st.session_state.agent_queue_ids

    # Build meta line
    meta_parts = []
    if job.get('location'):
        meta_parts.append(f"📍 {job['location']}")
    if job.get('stipend') and job['stipend'] not in ('', 'Check listing'):
        meta_parts.append(f"💰 {job['stipend']}")
    if job.get('duration') and job['duration'] not in ('', 'Not specified', 'Check listing'):
        meta_parts.append(f"⏱ {job['duration']}")
    if job.get('upvotes'):
        meta_parts.append(f"👍 {job['upvotes']}")
    if job.get('comments') is not None and job.get('platform') == 'Reddit':
        meta_parts.append(f"💬 {job['comments']}")

    queued_html = '<span class="queued-banner">✓ IN QUEUE</span>' if is_queued else ''

    st.markdown(f"""
    <div class="icard {css_class}">
        <div style="display:flex; justify-content:space-between; align-items:flex-start;">
            <div style="flex:1; min-width:0;">
                <span class="badge badge-platform-{platform}">{job['platform']}</span>
                {freshness_badge}
                {f'<span class="badge badge-deadline" style="margin-left:4px;">⏳ by {job["deadline_raw"][:30]}</span>' if job.get('deadline_raw') and not deadline_dt else ''}
                {queued_html}
                <div class="card-title" style="margin-top:0.5rem;">{job.get('title','N/A')}</div>
                <div class="card-company">{job.get('company','Unknown')}</div>
                <div class="card-meta">{' &nbsp;|&nbsp; '.join(meta_parts)}</div>
                {f'<div style="font-size:0.8rem;color:#777;margin-top:0.4rem;font-style:italic;">{job.get("text","")[:200]}</div>' if job.get('text') else ''}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b, _ = st.columns([1, 1.4, 4])
    link = job.get('link', '#')
    if link and link != '#':
        with col_a:
            st.markdown(f"[🔗 Open]({link})")
    with col_b:
        if is_queued:
            if st.button("➖ Remove from Queue", key=f"rm_{lid}"):
                st.session_state.agent_queue = [
                    j for j in st.session_state.agent_queue if j['id'] != lid
                ]
                st.session_state.agent_queue_ids.discard(lid)
                st.rerun()
        else:
            if st.button("🤖 Add to Agent Queue", key=f"add_{lid}"):
                st.session_state.agent_queue.append(job)
                st.session_state.agent_queue_ids.add(lid)
                st.rerun()

# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ InternHunt")

    with st.expander("🔑 API Keys", expanded=False):
        st.markdown("**Reddit** (free at reddit.com/prefs/apps)")
        rc_id = st.text_input("Client ID", type="password", key="rc_id")
        rc_sec = st.text_input("Client Secret", type="password", key="rc_sec")
        if rc_id:
            st.session_state['REDDIT_CLIENT_ID'] = rc_id
        if rc_sec:
            st.session_state['REDDIT_CLIENT_SECRET'] = rc_sec

    st.markdown("---")
    st.markdown("### 📅 Date Filters")

    cutoff_days = st.slider(
        "Show listings posted within (days)",
        min_value=1, max_value=90, value=14,
        help="Listings older than this will be hidden"
    )
    cutoff_date = (datetime.now() - timedelta(days=cutoff_days)).date()
    st.caption(f"Cutoff: **{cutoff_date}**")

    hide_expired = st.toggle("Hide expired listings", value=True)
    show_unknown_dates = st.toggle("Include listings with unknown dates", value=True)

    st.markdown("---")
    st.markdown("### 🏷️ Platforms")
    selected_platforms = st.multiselect(
        "Search on",
        ["LinkedIn", "Internshala", "Reddit", "Unstop"],
        default=["Internshala", "Unstop", "Reddit"]
    )

    max_results = st.slider("Max per platform", 5, 25, 10)

    st.markdown("---")
    # Agent queue summary
    q_count = len(st.session_state.agent_queue)
    st.markdown(f"### 🤖 Agent Queue  `{q_count}`")
    if q_count > 0:
        for q_job in st.session_state.agent_queue[:5]:
            st.markdown(f"• {q_job['title'][:30]}... *({q_job['platform']})*")
        if q_count > 5:
            st.caption(f"+ {q_count - 5} more")
        if st.button("🗑️ Clear Queue", use_container_width=True):
            st.session_state.agent_queue = []
            st.session_state.agent_queue_ids = set()
            st.rerun()
    else:
        st.caption("Queue is empty. Mark listings below to queue them for auto-apply.")

# ─────────────────────────────────────────────
# MAIN UI
# ─────────────────────────────────────────────
st.markdown('<span class="main-header">InternHunt 🎯</span>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Fresh internships from Internshala · LinkedIn · Reddit · Unstop — expired filtered out</div>', unsafe_allow_html=True)

# Domain quick-select
st.markdown('<div class="section-label">Quick Domain Presets</div>', unsafe_allow_html=True)
col_domains = st.columns(4)
domain_map = {
    "💻 CSE / SWE": "software engineering intern",
    "🔐 Cybersecurity": "cybersecurity security intern",
    "🤖 AI / ML": "machine learning AI intern",
    "📊 Data Science": "data science analytics intern"
}
preset_chosen = None
for i, (label, query) in enumerate(domain_map.items()):
    with col_domains[i]:
        if st.button(label, use_container_width=True):
            preset_chosen = query

# Search bar
col1, col2 = st.columns([3, 1])
with col1:
    default_val = preset_chosen if preset_chosen else st.session_state.last_search
    search_term = st.text_input(
        "Search internships",
        placeholder="e.g., software engineering, pentesting, LLM, data analyst...",
        value=default_val,
        label_visibility="collapsed"
    )
with col2:
    location = st.text_input(
        "Location",
        placeholder="Bangalore, Remote...",
        label_visibility="collapsed"
    )

search_btn = st.button("🔍 Search", type="primary", use_container_width=True)

# ─────────────────────────────────────────────
# SEARCH EXECUTION
# ─────────────────────────────────────────────
if search_btn and search_term:
    st.session_state.last_search = search_term
    st.session_state.search_history.append({
        'term': search_term, 'time': datetime.now().strftime('%H:%M:%S')
    })

    prog = st.progress(0)
    status = st.empty()
    results = {}
    step = 100 // max(len(selected_platforms), 1)
    progress = 0

    for platform in selected_platforms:
        status.text(f"🔍 Fetching {platform}...")
        if platform == "LinkedIn":
            data, err = scrape_linkedin(search_term, location)
        elif platform == "Internshala":
            data, err = scrape_internshala(search_term, location)
        elif platform == "Reddit":
            data, err = get_reddit_internships(search_term)
        elif platform == "Unstop":
            data, err = scrape_unstop(search_term, location)
        else:
            data, err = [], None
        results[platform] = (data[:max_results], err)
        progress += step
        prog.progress(min(progress, 100))

    prog.empty()
    status.empty()
    st.session_state.last_results = results

    # Stats row
    st.markdown('<div class="section-label">Results Summary</div>', unsafe_allow_html=True)
    stat_cols = st.columns(len(selected_platforms))
    for i, platform in enumerate(selected_platforms):
        data, _ = results[platform]
        # Count non-filtered
        visible = [j for j in data if is_within_cutoff(
            j.get('posted_dt'), j.get('deadline_dt'), cutoff_date, hide_expired)]
        with stat_cols[i]:
            st.markdown(f"""
            <div class="stat-box">
                <div class="stat-num">{len(visible)}</div>
                <div class="stat-lbl">{platform}</div>
            </div>
            """, unsafe_allow_html=True)

    # Errors
    errors = [(p, e) for p, (_, e) in results.items() if e]
    if errors:
        with st.expander("⚠️ Platform warnings", expanded=False):
            for p, e in errors:
                st.markdown(f'<div class="warn-box"><strong>{p}:</strong> {e}</div>',
                            unsafe_allow_html=True)

    st.markdown("---")

    # Results per platform
    for platform in selected_platforms:
        data, err = results[platform]
        visible = [j for j in data if is_within_cutoff(
            j.get('posted_dt'), j.get('deadline_dt'), cutoff_date, hide_expired)]

        emoji_map = {"LinkedIn": "💼", "Internshala": "📚",
                     "Reddit": "🔴", "Unstop": "🟣"}
        st.markdown(f'<div class="section-label">{emoji_map.get(platform,"")} {platform} — {len(visible)} results</div>',
                    unsafe_allow_html=True)

        if visible:
            for job in visible:
                render_card(job, cutoff_date, hide_expired)
        elif err:
            st.markdown(f'<div class="err-box">{err}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="info-box">No {platform} listings within your date window. '
                        f'Try widening the cutoff in the sidebar.</div>', unsafe_allow_html=True)

elif not search_term and search_btn:
    st.warning("Enter a search term or click a domain preset above.")

else:
    # Welcome screen
    st.markdown("""
    <div style="background:#0f0f0f; border-radius:16px; padding:2.5rem 2rem; color:#fff; margin-top:1rem; text-align:center;">
        <div style="font-family:'Space Mono',monospace; font-size:1.1rem; color:#00e5a0; letter-spacing:2px; margin-bottom:1rem;">HOW IT WORKS</div>
        <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:1rem; text-align:left;">
            <div><div style="font-size:1.5rem;">📚</div><div style="font-weight:600; margin:0.3rem 0;">Internshala</div><div style="font-size:0.8rem; color:#aaa;">Direct scrape with deadline extraction</div></div>
            <div><div style="font-size:1.5rem;">💼</div><div style="font-weight:600; margin:0.3rem 0;">LinkedIn</div><div style="font-size:0.8rem; color:#aaa;">Public job listings, no login</div></div>
            <div><div style="font-size:1.5rem;">🔴</div><div style="font-weight:600; margin:0.3rem 0;">Reddit</div><div style="font-size:0.8rem; color:#aaa;">Community posts (needs free API key)</div></div>
            <div><div style="font-size:1.5rem;">🟣</div><div style="font-weight:600; margin:0.3rem 0;">Unstop</div><div style="font-size:0.8rem; color:#aaa;">Campus & open competitions</div></div>
        </div>
    </div>
    <div style="margin-top:1.2rem; padding:1rem 1.2rem; background:#f7f9fc; border-radius:10px; font-size:0.85rem; color:#555;">
        <strong>🔥 New in v2:</strong> &nbsp;
        Expired listings auto-hidden &nbsp;|&nbsp;
        Deadline badges on each card &nbsp;|&nbsp;
        Manual date cutoff slider &nbsp;|&nbsp;
        🤖 Agent queue (mark listings → auto-apply later)
    </div>
    """, unsafe_allow_html=True)

# ─────────────────────────────────────────────
# AGENT QUEUE PANEL (bottom)
# ─────────────────────────────────────────────
if st.session_state.agent_queue:
    st.markdown("---")
    st.markdown('<div class="section-label">🤖 Agent Queue — Ready for Auto-Apply</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="queue-panel">
        <h4>🤖 Auto-Apply Agent Queue &nbsp; <span style="background:#00e5a0;color:#000;border-radius:10px;padding:2px 10px;font-size:0.8rem;">{len(st.session_state.agent_queue)} listings</span></h4>
        <div style="font-size:0.82rem; color:#aaa; margin-bottom:1rem;">
            These listings will be submitted to the auto-apply agent when you trigger it.
            The agent will fill forms, upload your resume, and confirm applications — only on your command.
        </div>
    </div>
    """, unsafe_allow_html=True)

    for i, job in enumerate(st.session_state.agent_queue):
        col_a, col_b, col_c = st.columns([4, 1, 1])
        with col_a:
            st.markdown(f"**{i+1}. {job['title']}** — {job['company']} *(via {job['platform']})*")
        with col_b:
            if job.get('link', '#') != '#':
                st.markdown(f"[Open]({job['link']})")
        with col_c:
            if st.button("✕", key=f"qrm_{job['id']}"):
                st.session_state.agent_queue = [
                    j for j in st.session_state.agent_queue if j['id'] != job['id']
                ]
                st.session_state.agent_queue_ids.discard(job['id'])
                st.rerun()

    col_exp, col_json = st.columns(2)
    with col_exp:
        st.info(f"🚀 Auto-apply agent coming next. Say **'build the agent'** when you're ready.")
    with col_json:
        queue_json = json.dumps(
            [{k: str(v) if not isinstance(v, (str, int, float, bool, type(None))) else v
              for k, v in j.items()} for j in st.session_state.agent_queue],
            indent=2
        )
        st.download_button(
            "📥 Export Queue (JSON)",
            data=queue_json,
            file_name="agent_queue.json",
            mime="application/json"
        )

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align:center; color:#aaa; font-size:0.75rem; padding:0.5rem;">
    InternHunt v2 &nbsp;·&nbsp; Built with Streamlit &nbsp;·&nbsp; Respect platform ToS
</div>
""", unsafe_allow_html=True)
