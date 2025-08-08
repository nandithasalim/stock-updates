import tweepy
import datetime
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template
from flask_caching import Cache

# --- IMPORTANT: PASTE YOUR BEARER TOKEN HERE ---
bearer_token = "bearer token"

# Define the list of usernames you want to search
usernames = ["elonmusk", "gautam_adani", "DeepakShenoy"]

# Define the list of keywords you want to search for
STOCK_KEYWORDS = [
    "stock", "stock market", "nifty", "sensex", "nasdaq", "dow jones", "ipo", "dividend",
    "investment", "trading", "inflation", "interest rate", "recession",
    "gdp", "merger", "acquisition", "profit", "revenue", 
    "financial", "bank", "mutual fund", "shares", "investor", "portfolio", "currency", "economy",
]

# Set up Flask app
app = Flask(__name__)

# Simple in-memory cache
app.config["CACHE_TYPE"] = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 900  # 15 min
cache = Cache(app)


@cache.cached(timeout=900)
def get_yesterdays_tweets():
    """Fetch recent tweets from a list of users that match stock-related keywords."""
    try:
        if not bearer_token:
            return {"error": "Bearer Token not set."}

        client = tweepy.Client(bearer_token=bearer_token)

        now = datetime.datetime.now(datetime.timezone.utc)
        yesterday = now - datetime.timedelta(days=1)
        start_time = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end_time = now.replace(hour=0, minute=0, second=0, microsecond=0)

        keyword_query = " OR ".join([f'"{kw}"' if " " in kw else kw for kw in STOCK_KEYWORDS])
        all_tweets = []

        for username in usernames:
            query = f"from:{username} ({keyword_query})"

            response = client.search_recent_tweets(
                query=query,
                start_time=start_time,
                end_time=end_time,
                tweet_fields=["created_at"],
                max_results=100
            )

            if response.data:
                for tweet in response.data:
                    all_tweets.append({
                        "id": tweet.id,
                        "created_at": tweet.created_at,
                        "text": tweet.text,
                        "user": username
                    })

        return all_tweets
    except Exception as e:
        # Better error handling to see what went wrong
        return []


@cache.cached(timeout=900)
def get_cnn_news():
    """Scrape CNN homepage and extract top 10 stock-related news articles."""
    try:
        URL = "https://edition.cnn.com"
        response = requests.get(URL, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')

        articles = soup.find_all('a', href=True)
        news_items = []
        seen = set()

        def contains_stock_keywords(text):
            text = text.lower()
            if len(text) < 15:
                return False
            # Check if any keyword in the list is in the text
            return any(keyword in text for keyword in STOCK_KEYWORDS)

        for a in articles:
            title = a.get_text(strip=True)
            href = a.get('href', '')

            if not title or not href:
             
                continue

            title = ' '.join(title.split())

            if len(title) < 20 or any(nav in title for nav in ['show all', 'business trends']):
                continue

            if not contains_stock_keywords(title):
                continue

            if href.startswith('/'):
                link = URL + href
            else:
                link = href

            if link in seen:
                continue
            seen.add(link)

            news_items.append({
                "title": title,
                "url": link
            })

            if len(news_items) >= 10:
                break

        return news_items

    except Exception as e:
        # Instead of returning an error dictionary, return an empty list
        print(f"Error scraping CNN news: {e}")
        return []

@app.route('/')
def home():
    tweets = get_yesterdays_tweets()
    news = get_cnn_news()
    yesterday_date = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%B %d, %Y')
    return render_template('index.html', tweets=tweets, news=news, date=yesterday_date)


if __name__ == '__main__':
    app.run(debug=True)