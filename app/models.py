from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Feed(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(500), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    last_fetched = db.Column(db.DateTime, nullable=True)
    articles = db.relationship('Article', backref='feed', lazy=True)

    @property
    def article_count(self):
        return len(self.articles)

class Article(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    feed_id = db.Column(db.Integer, db.ForeignKey('feed.id'), nullable=False)
    title = db.Column(db.String(500), nullable=False)
    link = db.Column(db.String(1000), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    thumbnail = db.Column(db.String(1000), nullable=True)
    published = db.Column(db.DateTime, nullable=True)
    source_name = db.Column(db.String(200), nullable=True)

    # For timeline filtering
    year = db.Column(db.Integer)
    month = db.Column(db.Integer)
    week = db.Column(db.Integer)

    # Telegram broadcast status
    telegram_sent = db.Column(db.Boolean, default=False)
    telegram_error = db.Column(db.String(500), nullable=True)

    def __init__(self, **kwargs):
        super(Article, self).__init__(**kwargs)
        if self.published:
            self.year = self.published.year
            self.month = self.published.month
            self.week = self.published.isocalendar()[1]

class Config(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=True)
