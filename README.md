# Claude Usage Widget

A lightweight, always-on-top desktop widget for tracking your Claude AI usage (session and weekly limits). It features a dynamic mascot that changes mood based on your usage and shifts color palettes throughout the day.

## ✨ Features

* **Real-Time Tracking**: Automatically scrapes and displays your current Session and Weekly Claude AI usage percentages.
* **Always-On-Top Widget**: A frameless, draggable, and resizable desktop widget that stays out of your way while keeping you informed.
* **Dynamic Mascot**: 
  * The mascot's facial expression (mood) changes as your usage limits increase.
  * The color palette rotates hourly for a fresh look throughout the day.
* **Auto-Refresh**: Background task updates your stats every 10 minutes.
* **Secure & Local**: No API keys required. It uses a hidden webview to securely scrape the usage from your active web session.
* **Persistent Session**: Saves your login state and previous usage data locally for seamless restarts.

## 🚀 Installation

### Prerequisites
* Python 3.x
* `pywebview`

### Setup
1. Clone this repository:
   ```bash
   git clone https://github.com/yourusername/claude-usage-widget.git
   cd claude-usage-widget
   ```
2. Install the required dependencies:
   ```bash
   pip install pywebview
   ```
3. Run the application:
   ```bash
   python main.py
   ```

## 🛠️ How to Use

1. **First Launch / Login**: When you first run the widget, a secondary browser window will appear if you are not logged in. Log in to your Claude account. Once authenticated, the window will automatically hide, and the widget will start displaying your stats.
2. **Interacting with the Widget**:
   * **Move**: Click and drag anywhere on the widget's background or the mascot to move it around your screen.
   * **Resize**: Drag the grip in the bottom-right corner to adjust the widget's size.
3. **Widget Controls** (Top Right Icons):
   * 👤 **Profile Icon**: Toggles the visibility of the hidden browser window (useful if you need to re-authenticate or check the page manually).
   * 🔄 **Refresh Icon**: Forces an immediate update of your usage statistics.
   * ✖️ **Close Icon**: Safely exits the application.

## 🏗️ Technical Details

* **Framework**: Built entirely in Python using `pywebview` for the GUI and hidden browser rendering.
* **Frontend**: The widget UI is built with plain HTML, CSS (CSS variables, flexbox), and inline SVG.
* **Data Storage**: Application state and cached data are saved to `%LOCALAPPDATA%/ClaudeUsageWidget/state.json`.
* **Scraping Logic**: The app periodically polls `https://claude.ai/settings/usage`, extracts the required metrics using Regex, and pushes the updates to the frontend via PyWebView's JavaScript API bridging.

## 📝 License
MIT License
