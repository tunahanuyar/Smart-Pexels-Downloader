# Smart Pexels Downloader 📸

A high-efficiency Python tool for bulk downloading images from Pexels with built-in duplicate detection and history management.

## 🌟 Key Features

- **Duplicate Prevention:** Uses a JSON-based database to track downloaded image IDs, ensuring you never download the same image twice, even across different search sessions.
- **Persistent Settings:** Remembers your API key and preferred download directory for a seamless experience.
- **Bulk Downloading:** Supports downloading hundreds of high-resolution images with a single click.
- **Real-time Statistics:** Live counters for new downloads, skipped duplicates, and total database size.
- **Smart Path Handling:** Robust architecture that works perfectly as both a standalone script and a compiled executable.
- **Modern UI:** Clean and intuitive interface built with Tkinter and custom themes.

## 🛠 Technical Stack

- **Language:** Python 3.12
- **Network:** Requests (API interaction)
- **Data Persistence:** JSON (Database & Settings)
- **GUI:** Tkinter / ttk
- **Concurrency:** Threading (To prevent UI freezing during downloads)

## 🏗 Engineering Highlights

- **Data Integrity:** Implemented atomic-like saving for the history database to prevent data loss.
- **Optimization:** Optimized API pagination logic to maximize fetch speed while respecting rate limits.
- **Scalability:** Designed to handle databases with thousands of image records efficiently using Python `sets`.

## 🚀 Getting Started

1. **Get an API Key:** Sign up at [Pexels API](https://www.pexels.com/api/).
2. **Installation:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Usage:**
   - Launch the app: `python main.py`
   - Enter your API Key.
   - Set your search query and target count.
   - Hit **START**.

---
*Note: This tool is designed for content creators and researchers who need large, unique datasets of high-quality imagery.*
