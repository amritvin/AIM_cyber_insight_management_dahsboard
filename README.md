# Amritvin Cyber Insights Dashboard 🛡️

A premium, glassmorphic RSS feed dashboard designed for cybersecurity researchers and threat analysts. This application tracks real-time threat activity, classifies malware families, and broadcasts critical updates directly to Telegram.

## 🚀 Key Features

### 1. Intelligent Feed Management
- **Universal Fetching**: Monitors multiple high-authority cybersecurity RSS feeds simultaneously.
- **Enhanced Media Extraction**: Automatically scrapes direct article links for `og:image` and `twitter:image` to ensure every article has a high-quality visual preview.
- **Configurable Intervals**: Adjust background sync frequency directly from the Settings UI (1–1440 minutes).

### 2. Threat Intelligence Center
- **Advanced Analytics**: 14-day activity graphing, spike detection, and source distribution metrics.
- **Interactive Filtering**: One-click drill-down by **Malware Family** (Ransomware, Exploit, etc.), **Source**, or **Security Keyword**.
- **Contextual Threat Badges**: Automated priority tagging (CRITICAL, HIGH, MEDIUM) based on title and metadata analysis.

### 3. Telegram Integration
- **Live Broadcasts**: Automatically send new, verified articles to a Telegram group.
- **Manual Control**: Directly broadcast any logged article using the integrated paper-plane shortcut.
- **Connection Testing**: Built-in "Test Connection" tool to verify bot tokens and chat IDs.

### 4. Windows System Automation
- **Silent Background Launcher**: Run the dashboard invisibly in the background.
- **Run on Startup**: Integrated toggle in the Settings page to automatically start the dashboard when you log in.
- **Low Footprint**: Highly optimized Python backend with near-zero idle CPU usage.

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.8+
- Windows OS (for startup features)

### Quick Start
1. **Install Dependencies**:
   ```ps1
   pip install -r requirements.txt
   ```
2. **Run the Dashboard**:
   ```ps1
   python run.py
   ```
3. **Enable Auto-Startup**:
   - Open the dashboard at `http://localhost:5001`.
   - Go to **Settings** > **Windows Integration**.
   - Click **Enable** to register the app with Windows Startup.

## 🔮 Future Roadmap (P2P & AI)
We are aiming to turn this dashboard into a decentralized organism:
- **AI Summarization**: Using local LLMs to generate technical briefs for long articles.
- **IOC Extraction**: Automatically pulling IP addresses and file hashes into downloadable blocklists.
- **P2P Mesh Network**: Sharing and chatting about feeds without a central server using `libp2p`.
- **Global Threat Map**: Visualizing activity spikes on a 3D tactical map.

---
**Author**: [Amritanand C.](https://amritvin.github.io/)
**Version**: 2.0 (Premium Enhanced)
