import feedparser
import threading
import time
from datetime import datetime
from dateutil import parser as date_parser
import requests
from bs4 import BeautifulSoup
from .models import db, Feed, Article, Config
from flask import current_app
from . import socketio

class RSSService:
    _instance = None
    _lock = threading.Lock()
    _running = False
    _thread = None

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(RSSService, cls).__new__(cls)
        return cls._instance

    def start(self, app):
        with self._lock:
            if not self._running:
                self._running = True
                self._thread = threading.Thread(target=self._run, args=(app,))
                self._thread.daemon = True
                self._thread.start()
                print("RSS Background Service Started")

    def stop(self):
        with self._lock:
            self._running = False
            print("RSS Background Service Stopping...")

    def is_running(self):
        return self._running

    def _run(self, app):
        while self._running:
            with app.app_context():
                self.fetch_all_feeds()
                self.process_telegram_queue()
                
                # Get interval from config or default to 15
                interval_cfg = Config.query.filter_by(key='fetch_interval').first()
                interval = int(interval_cfg.value) if interval_cfg and interval_cfg.value.isdigit() else 15
            
            # Wait for the specified interval (in minutes)
            for _ in range(interval * 60):
                if not self._running:
                    break
                time.sleep(1)

    def fetch_all_feeds(self):
        try:
            feeds = Feed.query.filter_by(is_active=True).all()
            for feed in feeds:
                if not self._running:
                    break
                self.fetch_feed(feed)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"Global fetch error: {e}")

    def fetch_feed(self, feed_obj):
        try:
            feed = feedparser.parse(feed_obj.url)
            for entry in feed.entries:
                if not Article.query.filter_by(link=entry.link).first():
                    published = None
                    if hasattr(entry, 'published'):
                        published = date_parser.parse(entry.published)
                    elif hasattr(entry, 'updated'):
                        published = date_parser.parse(entry.updated)
                    else:
                        published = datetime.now()

                    description = entry.summary if hasattr(entry, 'summary') else ""
                    # Enhanced thumbnail extraction
                    thumbnail = self.get_thumbnail(entry, entry.link)

                    article = Article(
                        feed_id=feed_obj.id,
                        title=entry.title,
                        link=entry.link,
                        description=description,
                        thumbnail=thumbnail,
                        published=published,
                        source_name=feed.feed.title if hasattr(feed.feed, 'title') else feed_obj.url
                    )
                    db.session.add(article)
                    
                    # Emit live update
                    socketio.emit('new_article', {
                        "title": article.title,
                        "link": article.link,
                        "description": article.description[:200] + "..." if article.description else "",
                        "thumbnail": article.thumbnail,
                        "source": article.source_name
                    })

                    # Telegram Broadcast (asynchronous)
                    self.send_telegram_notification(article)
            
            db.session.commit()
            feed_obj.last_fetched = datetime.now()
            if not feed_obj.name and hasattr(feed.feed, 'title'):
                feed_obj.name = feed.feed.title
            db.session.commit()
            
        except Exception as e:
            db.session.rollback()
            print(f"Error fetching {feed_obj.url}: {e}")

    def get_thumbnail(self, entry, link):
        # 1. Try media_content
        media_content = entry.get("media_content", [])
        if media_content:
            return media_content[0]["url"]
        
        # 2. Try media_thumbnail
        media_thumbnail = entry.get("media_thumbnail", [])
        if media_thumbnail:
            return media_thumbnail[0]["url"]

        # 3. Try to find image in description/summary
        summary = entry.get("summary", "")
        if summary:
            soup = BeautifulSoup(summary, 'html.parser')
            img = soup.find('img')
            if img and img.get('src'):
                return img.get('src')

        # 4. Scrape the link for og:image (Enhanced)
        try:
            # Quick request to get OpenGraph images
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(link, timeout=5, headers=headers)
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                og_image = soup.find('meta', property='og:image')
                if og_image and og_image.get('content'):
                    return og_image['content']
                
                # Try twitter:image as fallback
                tw_image = soup.find('meta', name='twitter:image')
                if tw_image and tw_image.get('content'):
                    return tw_image['content']
        except:
            pass
            
        return None

    def process_telegram_queue(self):
        """Re-attempt to send articles that failed or are pending"""
        try:
            is_enabled = Config.query.filter_by(key='telegram_service_enabled').first()
            if not is_enabled or is_enabled.value != 'true':
                return

            # Get up to 10 articles that haven't been sent successfully
            pending = Article.query.filter_by(telegram_sent=False).order_by(Article.published.desc()).limit(10).all()
            for article in pending:
                self.send_telegram_notification(article)
        except Exception as e:
            print(f"Error in telegram queue processing: {e}")

    def send_telegram_notification(self, article):
        try:
            # Check if global Telegram service is enabled
            is_enabled = Config.query.filter_by(key='telegram_service_enabled').first()
            if not is_enabled or is_enabled.value != 'true':
                return

            if article.telegram_sent:
                return

            bot_token = Config.query.filter_by(key='telegram_bot_token').first()
            chat_id = Config.query.filter_by(key='telegram_chat_id').first()
            
            if bot_token and chat_id and bot_token.value and chat_id.value:
                message = f"<b>{article.title}</b>\n\n"
                if article.description:
                    soup = BeautifulSoup(article.description, 'html.parser')
                    clean_desc = soup.get_text()[:300] + "..." if len(soup.get_text()) > 300 else soup.get_text()
                    message += f"{clean_desc}\n\n"
                
                message += f"<a href=\"{article.link}\">Read More</a>"
                
                url = f"https://api.telegram.org/bot{bot_token.value}/sendMessage"
                payload = {
                    "chat_id": chat_id.value,
                    "text": message,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": False
                }
                
                response = requests.post(url, json=payload, timeout=10)
                if response.status_code == 200:
                    article.telegram_sent = True
                    article.telegram_error = None
                else:
                    article.telegram_error = f"API Error {response.status_code}: {response.text[:200]}"
                
                db.session.commit()
        except Exception as e:
            # We don't commit here to avoid partial state, but we log it
            print(f"Error sending telegram notification for article {article.id}: {e}")
            try:
                article.telegram_error = str(e)[:200]
                db.session.commit()
            except:
                db.session.rollback()

    def test_telegram_connection(self):
        """Sends a test message to the configured Telegram chat"""
        bot_token = Config.query.filter_by(key='telegram_bot_token').first()
        chat_id = Config.query.filter_by(key='telegram_chat_id').first()
        
        if not bot_token or not chat_id or not bot_token.value or not chat_id.value:
            return False, "Bot token or Chat ID missing."

        url = f"https://api.telegram.org/bot{bot_token.value}/sendMessage"
        payload = {
            "chat_id": chat_id.value,
            "text": "✅ <b>RSS Dashboard Test Message</b>\n\nYour Telegram integration is working correctly!",
            "parse_mode": "HTML"
        }
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            if response.status_code == 200:
                # If test is successful, auto-enable service if it was off
                cfg = Config.query.filter_by(key='telegram_service_enabled').first()
                if not cfg:
                    cfg = Config(key='telegram_service_enabled', value='true')
                    db.session.add(cfg)
                else:
                    cfg.value = 'true'
                db.session.commit()
                return True, "Test message sent successfully!"
            return False, f"API Error {response.status_code}: {response.text[:200]}"
        except Exception as e:
            return False, str(e)

rss_service = RSSService()
