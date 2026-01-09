from flask import Blueprint, render_template, request, redirect, url_for, jsonify
from .models import db, Feed, Article, Config
from .services import rss_service
from datetime import datetime, timedelta
from sqlalchemy import extract
import os

bp = Blueprint('main', __name__)

@bp.context_processor
def inject_service_status():
    """Make service_running available to all templates"""
    return {'service_running': rss_service.is_running()}

@bp.route('/')
def dashboard():
    # Filter by time if requested
    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)
    week = request.args.get('week', type=int)
    
    query = Article.query.order_by(Article.published.desc())
    
    if year:
        query = query.filter(Article.year == year)
    if month:
        query = query.filter(Article.month == month)
    if week:
        query = query.filter(Article.week == week)
        
    articles = query.limit(50).all()
    
    # Get available years for the timeline
    years = db.session.query(Article.year).distinct().order_by(Article.year.desc()).all()
    years = [y[0] for y in years if y[0]]

    # Get months for the selected year
    months = []
    if year:
        months_query = db.session.query(Article.month).filter(Article.year == year).distinct().order_by(Article.month.asc()).all()
        months = [m[0] for m in months_query if m[0]]

    # Helper for month names
    import calendar
    month_names = {i: calendar.month_name[i] for i in range(1, 13)}
    
    source_info = {}
    for feed in Feed.query.all():
        source_info[feed.url] = {
            "name": feed.name or feed.url,
            "count": Article.query.filter_by(feed_id=feed.id).count(),
            "last_update": feed.last_fetched
        }

    # Graph Data: Last 14 days activity
    from sqlalchemy import func
    graph_days = 14
    end_date = datetime.now()
    start_date = end_date - timedelta(days=graph_days-1)
    
    # Simple query to get daily counts
    daily_stats = db.session.query(
        func.date(Article.published).label('date'),
        func.count(Article.id).label('count')
    ).filter(Article.published >= start_date.date())\
     .group_by(func.date(Article.published))\
     .all()
    
    # Format for Chart.js
    stats_map = {str(d.date): d.count for d in daily_stats if d.date}
    graph_labels = []
    graph_values = []
    
    for i in range(graph_days):
        day = (start_date + timedelta(days=i)).date()
        day_str = str(day)
        graph_labels.append(day.strftime("%b %d"))
        graph_values.append(stats_map.get(day_str, 0))

    now = datetime.now()
    return render_template('dashboard.html', 
                          articles=articles, 
                          years=years,
                          months=months,
                          month_names=month_names,
                          selected_year=year,
                          selected_month=month,
                          selected_week=week,
                          source_info=source_info,
                          now=now,
                          now_week=now.isocalendar()[1],
                          graph_labels=graph_labels,
                          graph_values=graph_values)

@bp.route('/settings')
def settings():
    feeds = Feed.query.all()
    config = {c.key: c.value for c in Config.query.all()}
    failed_articles = Article.query.filter(Article.telegram_error != None).order_by(Article.published.desc()).limit(20).all()
    
    # Check if auto-startup is active
    startup_path = os.path.join(os.environ['APPDATA'], r'Microsoft\Windows\Start Menu\Programs\Startup', 'AmritvinDashboard.lnk')
    startup_active = os.path.exists(startup_path)
    
    return render_template('settings.html', feeds=feeds, config=config, failed_articles=failed_articles, startup_active=startup_active)

@bp.route('/about')
def about():
    return render_template('about.html')

@bp.route('/activity')
def activity():
    from sqlalchemy import func
    selected_family = request.args.get('family')
    selected_source = request.args.get('source')
    selected_keyword = request.args.get('keyword')
    
    # 1. Graph Data (Last 14 days)
    graph_days = 14
    end_date = datetime.now()
    start_date = end_date - timedelta(days=graph_days-1)
    
    daily_stats = db.session.query(
        func.date(Article.published).label('date'),
        func.count(Article.id).label('count')
    ).filter(Article.published >= start_date.date())\
     .group_by(func.date(Article.published))\
     .all()
    
    stats_map = {str(d.date): d.count for d in daily_stats if d.date}
    graph_labels = []
    graph_values = []
    for i in range(graph_days):
        day = (start_date + timedelta(days=i)).date()
        graph_labels.append(day.strftime("%b %d"))
        graph_values.append(stats_map.get(str(day), 0))

    # 2. Spike Detection & Avgs
    today_count = graph_values[-1]
    avg_count = sum(graph_values) / len(graph_values) if graph_values else 0
    spike_percent = round(((today_count - avg_count) / avg_count * 100)) if avg_count > 0 else 0
    avg_per_day = round(avg_count, 1)

    # 3. Trending Malware Families & Filtering
    families = ["Ransomware", "Trojan", "Phishing", "Backdoor", "Exploit", "Botnet", "Infostealer", "Cobalt Strike", "LockBit", "BlackCat", "Emotet", "Qakbot", "RedLine"]
    family_counts = {}
    
    # Check last 200 articles for better trending stats
    recent_articles_for_stats = Article.query.order_by(Article.published.desc()).limit(200).all()
    for art in recent_articles_for_stats:
        text = (art.title + " " + (art.description or "")).lower()
        for fam in families:
            if fam.lower() in text:
                family_counts[fam] = family_counts.get(fam, 0) + 1
    
    trending_families = sorted(family_counts.items(), key=lambda x: x[1], reverse=True)[:6]

    # COMPREHENSIVE FILTERING LOGIC
    filtered_articles = []
    filter_label = ""
    
    if selected_family:
        filtered_articles = Article.query.filter(
            (Article.title.ilike(f'%{selected_family}%')) | 
            (Article.description.ilike(f'%{selected_family}%'))
        ).order_by(Article.published.desc()).limit(30).all()
        filter_label = f"Malware Family: {selected_family}"
    
    elif selected_source:
        filtered_articles = Article.query.filter(Article.source_name == selected_source)\
            .order_by(Article.published.desc()).limit(30).all()
        filter_label = f"Source: {selected_source}"
        
    elif selected_keyword:
        filtered_articles = Article.query.filter(
            (Article.title.ilike(f'%{selected_keyword}%')) | 
            (Article.description.ilike(f'%{selected_keyword}%'))
        ).order_by(Article.published.desc()).limit(30).all()
        filter_label = f"Security Keyword: {selected_keyword.upper()}"

    # 4. Source Distribution & Weekly Top
    source_stats = db.session.query(
        Article.source_name,
        func.count(Article.id)
    ).group_by(Article.source_name).order_by(func.count(Article.id).desc()).all()
    
    # Weekly Top Source
    weekly_start = end_date - timedelta(days=7)
    weekly_top = db.session.query(
        Article.source_name,
        func.count(Article.id)
    ).filter(Article.published >= weekly_start)\
     .group_by(Article.source_name).order_by(func.count(Article.id).desc()).first()

    # 5. Simple Security Pulse (Risk Metrics)
    risk_keywords = {
        "critical": 0,
        "exploit": 0,
        "zero-day": 0,
        "ransomware": 0,
        "emergency": 0
    }
    for art in recent_articles_for_stats[:50]:
        text = (art.title + " " + (art.description or "")).lower()
        for kw in risk_keywords:
            if kw in text:
                risk_keywords[kw] += 1
    
    return render_template('activity.html',
                          graph_labels=graph_labels,
                          graph_values=graph_values,
                          spike_percent=spike_percent,
                          today_count=today_count,
                          avg_per_day=avg_per_day,
                          trending_families=trending_families,
                          source_stats=source_stats,
                          weekly_top=weekly_top,
                          risk_keywords=risk_keywords,
                          selected_family=selected_family,
                          selected_source=selected_source,
                          selected_keyword=selected_keyword,
                          filtered_articles=filtered_articles,
                          filter_label=filter_label)

@bp.route('/add-feed', methods=['POST'])
def add_feed():
    url = request.form.get('url')
    if url:
        if not Feed.query.filter_by(url=url).first():
            new_feed = Feed(url=url)
            db.session.add(new_feed)
            db.session.commit()
    return redirect(url_for('main.settings'))

@bp.route('/delete-feed/<int:id>')
def delete_feed(id):
    try:
        feed = Feed.query.get_or_404(id)
        # Delete associated articles first
        Article.query.filter_by(feed_id=id).delete(synchronize_session=False)
        db.session.delete(feed)
        db.session.commit()
        print(f"Successfully deleted feed {id}")
    except Exception as e:
        db.session.rollback()
        print(f"Error deleting feed {id}: {e}")
    return redirect(url_for('main.settings'))

@bp.route('/toggle-service')
def toggle_service():
    from flask import current_app
    if rss_service.is_running():
        rss_service.stop()
    else:
        # We need to pass the actual app object, which we can get from current_app._get_current_object()
        app = current_app._get_current_object()
        rss_service.start(app)
    return redirect(request.referrer or url_for('main.dashboard'))

@bp.route('/force-update')
def force_update():
    rss_service.fetch_all_feeds()
    return redirect(request.referrer or url_for('main.dashboard'))

@bp.route('/api/articles')
def api_articles():
    articles = Article.query.order_by(Article.published.desc()).limit(20).all()
    return jsonify([{
        "title": a.title,
        "link": a.link,
        "description": a.description[:200] + "..." if a.description else "",
        "thumbnail": a.thumbnail,
        "published": a.published.strftime("%Y-%m-%d %H:%M"),
        "source": a.source_name
    } for a in articles])

@bp.route('/save-telegram-config', methods=['POST'])
def save_telegram_config():
    bot_token = request.form.get('bot_token')
    chat_id = request.form.get('chat_id')
    
    # Update or create bot_token
    token_cfg = Config.query.filter_by(key='telegram_bot_token').first()
    if not token_cfg:
        token_cfg = Config(key='telegram_bot_token')
        db.session.add(token_cfg)
    token_cfg.value = bot_token
    
    # Update or create chat_id
    id_cfg = Config.query.filter_by(key='telegram_chat_id').first()
    if not id_cfg:
        id_cfg = Config(key='telegram_chat_id')
        db.session.add(id_cfg)
    id_cfg.value = chat_id
    
    db.session.commit()
    return redirect(url_for('main.settings'))

@bp.route('/save-system-config', methods=['POST'])
def save_system_config():
    fetch_interval = request.form.get('fetch_interval')
    
    if fetch_interval and fetch_interval.isdigit():
        cfg = Config.query.filter_by(key='fetch_interval').first()
        if not cfg:
            cfg = Config(key='fetch_interval')
            db.session.add(cfg)
        cfg.value = fetch_interval
        db.session.commit()
        
    return redirect(url_for('main.settings'))

@bp.route('/toggle-telegram-service')
def toggle_telegram_service():
    cfg = Config.query.filter_by(key='telegram_service_enabled').first()
    if not cfg:
        cfg = Config(key='telegram_service_enabled', value='false')
        db.session.add(cfg)
    
    cfg.value = 'true' if cfg.value != 'true' else 'false'
    db.session.commit()
    return redirect(url_for('main.settings'))

@bp.route('/test-telegram')
def test_telegram():
    success, msg = rss_service.test_telegram_connection()
    # In a real app we'd use flash messages, but here we'll just redirect
    print(f"Telegram Test: {success}, {msg}")
    return redirect(url_for('main.settings'))

@bp.route('/broadcast-article/<int:id>')
def broadcast_article(id):
    article = Article.query.get_or_404(id)
    # Force broadcast regardless of status
    article.telegram_sent = False 
    rss_service.send_telegram_notification(article)
    return redirect(request.referrer or url_for('main.dashboard'))

@bp.route('/retry-telegram/<int:id>')
def retry_telegram(id):
    article = Article.query.get_or_404(id)
    rss_service.send_telegram_notification(article)
    return redirect(request.referrer or url_for('main.settings'))
@bp.route('/toggle-startup')
def toggle_startup():
    import subprocess
    from flask import current_app
    
    # Get the project root folder dynamically
    project_root = current_app.root_path
    
    startup_folder = os.path.join(os.environ['APPDATA'], r'Microsoft\Windows\Start Menu\Programs\Startup')
    link_name = "AmritvinDashboard.lnk"
    link_path = os.path.join(startup_folder, link_name)
    
    # Point to the silent launcher in the project root
    vbs_path = os.path.join(project_root, "start_silently.vbs")
    
    if os.path.exists(link_path):
        os.remove(link_path)
    else:
        # Create shortcut using PowerShell
        ps_cmd = f"$s=(New-Object -COM WScript.Shell).CreateShortcut('{link_path}');$s.TargetPath='{vbs_path}';$s.Save()"
        subprocess.run(["powershell", "-Command", ps_cmd], shell=True)
        
    return redirect(url_for('main.settings'))
