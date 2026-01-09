from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_socketio import SocketIO
from .models import db

migrate = Migrate()
socketio = SocketIO()

def create_app():
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///dashboard.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'dev-key-123'

    db.init_app(app)
    migrate.init_app(app, db)
    socketio.init_app(app, cors_allowed_origins="*")

    with app.app_context():
        from . import routes
        app.register_blueprint(routes.bp)
        db.create_all()
        
        # Initialize default feeds if none exist
        from .models import Feed
        if Feed.query.count() == 0:
            default_feeds = [
                "https://krebsonsecurity.com/feed/",
                "https://feeds.feedburner.com/TheHackersNews",
                "https://www.mcafee.com/blogs/feed/",
                "https://www.bleepingcomputer.com/feed/",
                "https://blog.malwarebytes.com/feed/",
                "https://cyble.com/blog/feed/",
                "https://www.sentinelone.com/feed/",
                "https://www.bitdefender.com/blog/api/rss/labs/",
                "https://any.run/cybersecurity-blog/category/malware-analysis/feed/",
                "https://russianpanda.com/feed.xml",
                "https://www.securityweek.com/feed/",
                "https://securityscorecard.com/blog/feed/",
                "https://securityaffairs.com/feed",
                "https://www.webroot.com/blog/feed/"
            ]
            for url in default_feeds:
                db.session.add(Feed(url=url))
            db.session.commit()

    return app
