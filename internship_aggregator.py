import streamlit as st
import requests
from bs4 import BeautifulSoup
import praw
from datetime import datetime, timedelta
import time
import re
from urllib.parse import quote
import json

# Page configuration
st.set_page_config(
    page_title="Internship Aggregator",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 2rem;
    }
    .section-header {
        font-size: 1.8rem;
        font-weight: bold;
        color: #333;
        margin-top: 2rem;
        margin-bottom: 1rem;
        padding: 0.5rem;
        background: linear-gradient(90deg, #f0f2f6 0%, #ffffff 100%);
        border-left: 5px solid #1E88E5;
        border-radius: 5px;
    }
    .card {
        background-color: #ffffff;
        border-radius: 10px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        border: 1px solid #e0e0e0;
        transition: transform 0.2s;
    }
    .card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    .job-title {
        font-size: 1.2rem;
        font-weight: bold;
        color: #1565C0;
        margin-bottom: 0.5rem;
    }
    .company-name {
        font-size: 1rem;
        color: #424242;
        font-weight: 500;
    }
    .meta-info {
        font-size: 0.9rem;
        color: #666;
        margin-top: 0.5rem;
    }
    .stipend {
        color: #2E7D32;
        font-weight: bold;
    }
    .error-box {
        background-color: #ffebee;
        border-left: 4px solid #f44336;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #fff3e0;
        border-left: 4px solid #ff9800;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .success-box {
        background-color: #e8f5e9;
        border-left: 4px solid #4caf50;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .platform-badge {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: bold;
        margin-right: 0.5rem;
    }
    .badge-linkedin { background-color: #0077b5; color: white; }
    .badge-internshala { background-color: #00a5ec; color: white; }
    .badge-reddit { background-color: #ff4500; color: white; }
    .badge-twitter { background-color: #1da1f2; color: white; }
    .stats-box {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        margin: 0.5rem;
    }
    .stats-number {
        font-size: 2rem;
        font-weight: bold;
    }
    .stats-label {
        font-size: 0.9rem;
        opacity: 0.9;
    }
</style>
""", unsafe_allow_html=True)

# Session state initialization
if 'search_history' not in st.session_state:
    st.session_state.search_history = []
if 'last_search' not in st.session_state:
    st.session_state.last_search = ""

def safe_request(url, headers=None, timeout=10, retries=2):
    """Make HTTP request with error handling and retries"""
    default_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
    }
    if headers:
        default_headers.update(headers)

    for attempt in range(retries + 1):
        try:
            response = requests.get(url, headers=default_headers, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            if attempt < retries:
                time.sleep(2 ** attempt)
                continue
            return None
        except requests.exceptions.ConnectionError:
            if attempt < retries:
                time.sleep(2 ** attempt)
                continue
            return None
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 403:
                return None  # Access denied
            if e.response.status_code == 429:
                if attempt < retries:
                    time.sleep(5)
                    continue
            return None
        except Exception:
            return None
    return None

def scrape_internshala(search_term="", location=""):
    """Scrape Internshala with error handling"""
    internships = []
    try:
        base_url = "https://internshala.com/internships"
        if search_term:
            search_query = quote(search_term.replace(" ", "-"))
            url = f"{base_url}/keywords-{search_query}"
        else:
            url = base_url

        if location:
            url += f"/location-{quote(location.replace(' ', '-'))}"

        response = safe_request(url)
        if not response:
            return [], "Failed to fetch Internshala. Site may be blocking requests."

        soup = BeautifulSoup(response.content, 'html.parser')

        # Try multiple selectors as site structure may vary
        selectors = [
            '.individual_internship',
            '.internship_meta',
            '[class*="internship"]',
            '.container-fluid .internship'
        ]

        containers = []
        for selector in selectors:
            containers = soup.select(selector)
            if containers:
                break

        if not containers:
            # Fallback: look for any job listing patterns
            containers = soup.find_all('div', class_=lambda x: x and 'internship' in x.lower())

        for item in containers[:15]:  # Limit to 15 results
            try:
                # Extract title
                title_elem = (item.select_one('.job-internship-name') or 
                             item.select_one('[class*="heading"]') or
                             item.select_one('h3') or
                             item.select_one('a[href*="/internship/"]'))
                title = title_elem.get_text(strip=True) if title_elem else "N/A"

                # Extract company
                company_elem = (item.select_one('.company-name') or
                               item.select_one('[class*="company"]') or
                               item.select_one('.heading_6'))
                company = company_elem.get_text(strip=True) if company_elem else "N/A"

                # Extract location
                loc_elem = (item.select_one('#location_names') or
                           item.select_one('[class*="location"]') or
                           item.select_one('.internship_other_details_item'))
                location_text = loc_elem.get_text(strip=True) if loc_elem else "Remote/Not specified"

                # Extract stipend
                stipend_elem = (item.select_one('.stipend') or
                               item.select_one('[class*="stipend"]') or
                               item.select_one('.internship_other_details_container'))
                stipend = "Not disclosed"
                if stipend_elem:
                    stipend_text = stipend_elem.get_text(strip=True)
                    if '₹' in stipend_text or 'stipend' in stipend_text.lower():
                        stipend = stipend_text

                # Extract duration
                duration_elem = item.select_one('.duration')
                duration = duration_elem.get_text(strip=True) if duration_elem else "Not specified"

                # Extract link
                link_elem = item.select_one('a[href*="/internship/"]')
                link = "https://internshala.com" + link_elem['href'] if link_elem and link_elem.get('href') else "#"

                # Extract posted time
                posted_elem = (item.select_one('.status-success') or
                              item.select_one('[class*="posted"]') or
                              item.select_one('.date'))
                posted = posted_elem.get_text(strip=True) if posted_elem else "Recently"

                internships.append({
                    'title': title,
                    'company': company,
                    'location': location_text,
                    'stipend': stipend,
                    'duration': duration,
                    'link': link,
                    'posted': posted,
                    'platform': 'Internshala'
                })
            except Exception:
                continue

        if not internships:
            return [], "No internships found. The site structure may have changed."

        return internships, None

    except Exception as e:
        return [], f"Error scraping Internshala: {str(e)}"

def scrape_linkedin(search_term="", location=""):
    """Scrape LinkedIn jobs with error handling"""
    jobs = []
    try:
        # LinkedIn public jobs page (no login required for basic search)
        keywords = quote(search_term + " internship") if search_term else "internship"
        loc = quote(location) if location else ""

        url = f"https://www.linkedin.com/jobs/search?keywords={keywords}&f_TPR=r604800"
        if loc:
            url += f"&location={loc}"

        response = safe_request(url)
        if not response:
            return [], "LinkedIn is blocking requests. Try using a different network or VPN."

        soup = BeautifulSoup(response.content, 'html.parser')

        # LinkedIn job cards
        job_cards = soup.find_all('div', class_=lambda x: x and 'job-search-card' in str(x).lower())

        if not job_cards:
            # Try alternative selectors
            job_cards = soup.find_all('div', {'data-job-id': True})

        if not job_cards:
            job_cards = soup.find_all('li', class_=lambda x: x and 'job' in str(x).lower())

        for card in job_cards[:15]:
            try:
                # Title
                title_elem = (card.select_one('.base-search-card__title') or
                             card.select_one('h3') or
                             card.select_one('[class*="title"]'))
                title = title_elem.get_text(strip=True) if title_elem else "N/A"

                # Company
                company_elem = (card.select_one('.base-search-card__subtitle') or
                               card.select_one('.company-name') or
                               card.select_one('[class*="company"]'))
                company = company_elem.get_text(strip=True) if company_elem else "N/A"

                # Location
                loc_elem = (card.select_one('.job-search-card__location') or
                           card.select_one('[class*="location"]'))
                location_text = loc_elem.get_text(strip=True) if loc_elem else "Not specified"

                # Link
                link_elem = card.select_one('a[href*="/jobs/view/"]')
                link = link_elem['href'].split('?')[0] if link_elem and link_elem.get('href') else "#"
                if link and not link.startswith('http'):
                    link = "https://www.linkedin.com" + link

                # Time posted
                time_elem = (card.select_one('time') or
                            card.select_one('[class*="date"]') or
                            card.select_one('.job-search-card__listdate'))
                posted = time_elem.get_text(strip=True) if time_elem else "Recently"

                # Description snippet
                desc_elem = card.select_one('.base-search-card__metadata')
                description = desc_elem.get_text(strip=True) if desc_elem else ""

                jobs.append({
                    'title': title,
                    'company': company,
                    'location': location_text,
                    'stipend': "Check listing",
                    'duration': "Check listing",
                    'link': link,
                    'posted': posted,
                    'description': description[:200] + "..." if len(description) > 200 else description,
                    'platform': 'LinkedIn'
                })
            except Exception:
                continue

        if not jobs:
            return [], "No LinkedIn jobs found. LinkedIn may require authentication for detailed results."

        return jobs, None

    except Exception as e:
        return [], f"Error scraping LinkedIn: {str(e)}"

def get_reddit_internships(search_term="internship", subreddits=None):
    """Fetch internship posts from Reddit using PRAW"""
    posts = []

    if subreddits is None:
        subreddits = ['cscareerquestions', 'internships', 'forhire', 'jobbit']

    try:
        # Check if Reddit credentials are available
        reddit = praw.Reddit(
            client_id=st.secrets.get("REDDIT_CLIENT_ID", ""),
            client_secret=st.secrets.get("REDDIT_CLIENT_SECRET", ""),
            user_agent="InternshipAggregator/1.0 by /u/internship_bot"
        )

        search_queries = [
            f"{search_term} hiring",
            f"{search_term} opportunity",
            f"{search_term} opening",
            search_term
        ]

        seen_ids = set()

        for subreddit_name in subreddits:
            try:
                subreddit = reddit.subreddit(subreddit_name)

                # Get hot and new posts
                for post in subreddit.hot(limit=15):
                    if any(query.split()[0] in post.title.lower() for query in search_queries):
                        if post.id not in seen_ids:
                            seen_ids.add(post.id)
                            posts.append({
                                'title': post.title,
                                'text': post.selftext[:300] + "..." if len(post.selftext) > 300 else post.selftext,
                                'upvotes': post.score,
                                'comments': post.num_comments,
                                'url': f"https://reddit.com{post.permalink}",
                                'author': str(post.author) if post.author else "[deleted]",
                                'subreddit': subreddit_name,
                                'created': datetime.fromtimestamp(post.created_utc).strftime('%Y-%m-%d %H:%M'),
                                'platform': 'Reddit'
                            })

                for post in subreddit.new(limit=10):
                    if any(query.split()[0] in post.title.lower() for query in search_queries):
                        if post.id not in seen_ids:
                            seen_ids.add(post.id)
                            posts.append({
                                'title': post.title,
                                'text': post.selftext[:300] + "..." if len(post.selftext) > 300 else post.selftext,
                                'upvotes': post.score,
                                'comments': post.num_comments,
                                'url': f"https://reddit.com{post.permalink}",
                                'author': str(post.author) if post.author else "[deleted]",
                                'subreddit': subreddit_name,
                                'created': datetime.fromtimestamp(post.created_utc).strftime('%Y-%m-%d %H:%M'),
                                'platform': 'Reddit'
                            })

            except Exception as e:
                continue

        # Sort by upvotes
        posts.sort(key=lambda x: x['upvotes'], reverse=True)
        return posts[:20], None

    except Exception as e:
        error_msg = str(e)
        if "401" in error_msg or "403" in error_msg:
            return [], "Reddit API authentication failed. Please check your credentials in Streamlit secrets."
        elif "404" in error_msg:
            return [], "Subreddit not found."
        else:
            return [], f"Reddit error: {error_msg}. Note: Reddit requires API credentials (free to obtain at reddit.com/prefs/apps)."

def get_twitter_posts(search_term="internship"):
    """Fetch internship-related posts from Twitter/X"""
    posts = []

    try:
        # Check for Twitter API credentials
        bearer_token = st.secrets.get("TWITTER_BEARER_TOKEN", "")

        if not bearer_token:
            return [], """Twitter/X API requires authentication.

**To enable Twitter search:**
1. Go to [developer.twitter.com](https://developer.twitter.com)
2. Create a free developer account
3. Generate a Bearer Token
4. Add it to your Streamlit secrets as `TWITTER_BEARER_TOKEN`

Note: Free tier allows limited searches (500 posts/month)."""

        import tweepy

        client = tweepy.Client(bearer_token=bearer_token)

        query = f"{search_term} internship hiring -is:retweet lang:en"

        tweets = client.search_recent_tweets(
            query=query,
            max_results=20,
            tweet_fields=['created_at', 'public_metrics', 'author_id', 'context_annotations']
        )

        if tweets.data:
            for tweet in tweets.data:
                metrics = tweet.public_metrics
                posts.append({
                    'text': tweet.text,
                    'likes': metrics.get('like_count', 0),
                    'retweets': metrics.get('retweet_count', 0),
                    'replies': metrics.get('reply_count', 0),
                    'date': tweet.created_at.strftime('%Y-%m-%d %H:%M') if tweet.created_at else "Unknown",
                    'url': f"https://twitter.com/i/web/status/{tweet.id}",
                    'platform': 'Twitter/X'
                })

        return posts, None

    except ImportError:
        return [], "Tweepy not installed. Run: `pip install tweepy`"
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg:
            return [], "Twitter rate limit exceeded. Please wait 15 minutes before trying again."
        elif "401" in error_msg or "403" in error_msg:
            return [], "Twitter authentication failed. Please check your Bearer Token."
        else:
            return [], f"Twitter error: {error_msg}"

def render_job_card(job, platform_type="job"):
    """Render a job/internship card"""
    with st.container():
        st.markdown(f"""
        <div class="card">
            <div style="display: flex; justify-content: space-between; align-items: start;">
                <div style="flex: 1;">
                    <span class="platform-badge badge-{job['platform'].lower().replace('/', '')}">{job['platform']}</span>
                    <div class="job-title">{job.get('title', 'N/A')}</div>
                    <div class="company-name">{job.get('company', job.get('author', 'Unknown'))}</div>
                    <div class="meta-info">
                        📍 {job.get('location', job.get('subreddit', 'Online'))} 
                        {'| 💰 ' + job.get('stipend', '') if job.get('stipend') and job.get('stipend') != 'Check listing' else ''}
                        {'| ⏱️ ' + job.get('duration', '') if job.get('duration') and job.get('duration') != 'Not specified' else ''}
                        {'| 👍 ' + str(job.get('upvotes', '')) + ' upvotes' if job.get('upvotes') else ''}
                        {'| 💬 ' + str(job.get('comments', '')) + ' comments' if job.get('comments') is not None else ''}
                    </div>
                    {'<div class="meta-info" style="margin-top: 0.5rem; color: #555;">' + job.get('description', '') + '</div>' if job.get('description') else ''}
                    {'<div class="meta-info" style="margin-top: 0.5rem; font-style: italic; color: #666;">' + job.get('text', '')[:200] + '</div>' if job.get('text') else ''}
                    <div class="meta-info" style="margin-top: 0.5rem; color: #888;">
                        Posted: {job.get('posted', job.get('created', job.get('date', 'Recently')))}
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Add link button
        link = job.get('link', job.get('url', '#'))
        if link and link != '#':
            st.markdown(f"[🔗 Open Post]({link})")

def render_stats(linkedin_count, internshala_count, reddit_count, twitter_count):
    """Render statistics boxes"""
    cols = st.columns(4)
    stats = [
        ("LinkedIn", linkedin_count, "💼"),
        ("Internshala", internshala_count, "📚"),
        ("Reddit", reddit_count, "🔴"),
        ("Twitter/X", twitter_count, "🐦")
    ]

    for i, (name, count, emoji) in enumerate(stats):
        with cols[i]:
            st.markdown(f"""
            <div class="stats-box">
                <div class="stats-number">{emoji} {count}</div>
                <div class="stats-label">{name} Results</div>
            </div>
            """, unsafe_allow_html=True)

# Sidebar configuration
with st.sidebar:
    st.markdown("## ⚙️ Configuration")

    # API Keys section
    with st.expander("🔑 API Keys (Optional)", expanded=False):
        st.markdown("""
        **Reddit API** (free):
        1. Go to [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
        2. Create a "script" app
        3. Copy Client ID and Secret

        **Twitter/X API** (free tier available):
        1. Go to [developer.twitter.com](https://developer.twitter.com)
        2. Create a project
        3. Generate Bearer Token
        """)

        reddit_client_id = st.text_input("Reddit Client ID", type="password", key="reddit_id")
        reddit_client_secret = st.text_input("Reddit Client Secret", type="password", key="reddit_secret")
        twitter_bearer = st.text_input("Twitter Bearer Token", type="password", key="twitter_bearer")

        if reddit_client_id and reddit_client_secret:
            st.session_state['REDDIT_CLIENT_ID'] = reddit_client_id
            st.session_state['REDDIT_CLIENT_SECRET'] = reddit_client_secret
        if twitter_bearer:
            st.session_state['TWITTER_BEARER_TOKEN'] = twitter_bearer

    # Filters
    st.markdown("## 🔍 Filters")

    selected_platforms = st.multiselect(
        "Select Platforms",
        ["LinkedIn", "Internshala", "Reddit", "Twitter/X"],
        default=["LinkedIn", "Internshala", "Reddit", "Twitter/X"]
    )

    sort_by = st.selectbox(
        "Sort Results By",
        ["Relevance", "Latest", "Most Popular"],
        index=0
    )

    max_results = st.slider("Max Results per Platform", 5, 25, 10)

    st.markdown("---")
    st.markdown("### 📊 About")
    st.markdown("""
    This aggregator searches multiple platforms for internship opportunities.

    **Note:** Some platforms may require API keys or have rate limits.
    """)

# Main content
st.markdown('<div class="main-header">🎯 Internship Aggregator</div>', unsafe_allow_html=True)

# Search bar
col1, col2 = st.columns([3, 1])
with col1:
    search_term = st.text_input(
        "Search for internships",
        placeholder="e.g., software engineering, marketing, data science...",
        value=st.session_state.last_search
    )
with col2:
    location = st.text_input(
        "Location (optional)",
        placeholder="e.g., Bangalore, Remote, Mumbai..."
    )

search_button = st.button("🔍 Search Internships", type="primary", use_container_width=True)

if search_button and search_term:
    st.session_state.last_search = search_term
    st.session_state.search_history.append({
        'term': search_term,
        'location': location,
        'time': datetime.now().strftime('%H:%M:%S')
    })

    # Progress tracking
    progress_bar = st.progress(0)
    status_text = st.empty()

    results = {
        'LinkedIn': ([], None),
        'Internshala': ([], None),
        'Reddit': ([], None),
        'Twitter/X': ([], None)
    }

    # Scrape LinkedIn
    if "LinkedIn" in selected_platforms:
        status_text.text("🔍 Searching LinkedIn...")
        with st.spinner("Fetching LinkedIn jobs..."):
            jobs, error = scrape_linkedin(search_term, location)
            results['LinkedIn'] = (jobs[:max_results], error)
        progress_bar.progress(25)

    # Scrape Internshala
    if "Internshala" in selected_platforms:
        status_text.text("📚 Searching Internshala...")
        with st.spinner("Fetching Internshala internships..."):
            internships, error = scrape_internshala(search_term, location)
            results['Internshala'] = (internships[:max_results], error)
        progress_bar.progress(50)

    # Fetch Reddit
    if "Reddit" in selected_platforms:
        status_text.text("🔴 Searching Reddit...")
        with st.spinner("Fetching Reddit discussions..."):
            posts, error = get_reddit_internships(search_term)
            results['Reddit'] = (posts[:max_results], error)
        progress_bar.progress(75)

    # Fetch Twitter
    if "Twitter/X" in selected_platforms:
        status_text.text("🐦 Searching Twitter/X...")
        with st.spinner("Fetching Twitter posts..."):
            tweets, error = get_twitter_posts(search_term)
            results['Twitter/X'] = (tweets[:max_results], error)
        progress_bar.progress(100)

    status_text.empty()
    progress_bar.empty()

    # Display stats
    linkedin_jobs, linkedin_error = results['LinkedIn']
    internshala_jobs, internshala_error = results['Internshala']
    reddit_posts, reddit_error = results['Reddit']
    twitter_posts, twitter_error = results['Twitter/X']

    render_stats(
        len(linkedin_jobs),
        len(internshala_jobs),
        len(reddit_posts),
        len(twitter_posts)
    )

    st.markdown("---")

    # Display errors if any
    errors = []
    if linkedin_error:
        errors.append(("LinkedIn", linkedin_error))
    if internshala_error:
        errors.append(("Internshala", internshala_error))
    if reddit_error:
        errors.append(("Reddit", reddit_error))
    if twitter_error:
        errors.append(("Twitter/X", twitter_error))

    if errors:
        with st.expander("⚠️ Platform Errors (Click to view)", expanded=True):
            for platform, error in errors:
                st.markdown(f"""
                <div class="warning-box">
                    <strong>{platform}:</strong> {error}
                </div>
                """, unsafe_allow_html=True)

    # Display results by platform
    if "LinkedIn" in selected_platforms:
        st.markdown('<div class="section-header">💼 LinkedIn Jobs</div>', unsafe_allow_html=True)
        if linkedin_jobs:
            for job in linkedin_jobs:
                render_job_card(job)
        else:
            st.info("No LinkedIn results found. LinkedIn may require authentication or the search terms need adjustment.")

    if "Internshala" in selected_platforms:
        st.markdown('<div class="section-header">📚 Internshala Internships</div>', unsafe_allow_html=True)
        if internshala_jobs:
            for job in internshala_jobs:
                render_job_card(job)
        else:
            st.info("No Internshala results found. Try different keywords or check if the site structure has changed.")

    if "Reddit" in selected_platforms:
        st.markdown('<div class="section-header">🔴 Reddit Discussions</div>', unsafe_allow_html=True)
        if reddit_posts:
            for post in reddit_posts:
                render_job_card(post, platform_type="social")
        else:
            st.info("No Reddit results found. Add Reddit API credentials in the sidebar to enable this feature.")

    if "Twitter/X" in selected_platforms:
        st.markdown('<div class="section-header">🐦 Twitter/X Posts</div>', unsafe_allow_html=True)
        if twitter_posts:
            for post in twitter_posts:
                render_job_card(post, platform_type="social")
        else:
            st.info("No Twitter results found. Add Twitter Bearer Token in the sidebar to enable this feature.")

elif not search_term and search_button:
    st.warning("Please enter a search term to find internships.")

else:
    # Default view when no search
    st.markdown("""
    <div style="text-align: center; padding: 3rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 15px; color: white; margin-top: 2rem;">
        <h2>Welcome to Internship Aggregator! 🚀</h2>
        <p style="font-size: 1.2rem; opacity: 0.9;">Search across multiple platforms to find your perfect internship opportunity.</p>
        <div style="display: flex; justify-content: center; gap: 2rem; margin-top: 2rem; flex-wrap: wrap;">
            <div style="text-align: center;">
                <div style="font-size: 2rem;">💼</div>
                <div>LinkedIn</div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 2rem;">📚</div>
                <div>Internshala</div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 2rem;">🔴</div>
                <div>Reddit</div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 2rem;">🐦</div>
                <div>Twitter/X</div>
            </div>
        </div>
    </div>

    <div style="margin-top: 2rem; padding: 1.5rem; background-color: #f5f5f5; border-radius: 10px;">
        <h3>📖 How to Use</h3>
        <ol>
            <li><strong>Search:</strong> Enter keywords like "software engineering", "marketing", "data science"</li>
            <li><strong>Location:</strong> Optionally add location like "Bangalore", "Remote", "Mumbai"</li>
            <li><strong>Platforms:</strong> Select which platforms to search (default: all)</li>
            <li><strong>API Keys:</strong> Add Reddit/Twitter API keys in sidebar for better results (optional)</li>
        </ol>

        <h3>⚡ Features</h3>
        <ul>
            <li>✅ <strong>LinkedIn:</strong> Scrapes public job listings (no API key needed, but may be rate-limited)</li>
            <li>✅ <strong>Internshala:</strong> Direct web scraping of internship listings</li>
            <li>🔑 <strong>Reddit:</strong> Requires free API key from reddit.com/prefs/apps</li>
            <li>🔑 <strong>Twitter/X:</strong> Requires free API key from developer.twitter.com</li>
        </ul>

        <div class="warning-box" style="margin-top: 1rem;">
            <strong>Note:</strong> Some platforms may block scraping attempts. If you see errors, try:
            <ul>
                <li>Using a VPN or different network</li>
                <li>Adding API keys for Reddit and Twitter</li>
                <li>Waiting a few minutes between searches (rate limits)</li>
            </ul>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; padding: 1rem;">
    <p>Built with ❤️ using Streamlit | Data sourced from LinkedIn, Internshala, Reddit, and Twitter/X</p>
    <p style="font-size: 0.8rem;">Note: This tool is for educational purposes. Respect each platform's Terms of Service.</p>
</div>
""", unsafe_allow_html=True)
