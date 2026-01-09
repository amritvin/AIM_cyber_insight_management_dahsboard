from app import create_app, socketio
from app.services import rss_service

app = create_app()

if __name__ == "__main__":
    # Start the RSS service background thread
    rss_service.start(app)
    
    # Run the Flask app with SocketIO support
    socketio.run(app, debug=True, host="0.0.0.0", port=5001)
