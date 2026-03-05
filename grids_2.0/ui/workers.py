import os
import hashlib
import requests
from PySide6.QtCore import QThread, Signal, QObject, QRunnable, Slot, QThreadPool

CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

_pool = QThreadPool.globalInstance()
_pool.setMaxThreadCount(6)


def _cache_path(url):
    h = hashlib.md5(url.encode()).hexdigest()
    return os.path.join(CACHE_DIR, f"{h}.jpg")


def download_image(url):
    if not url:
        return None
    path = _cache_path(url)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    try:
        resp = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        if resp.status_code == 200 and len(resp.content) > 100:
            with open(path, "wb") as f:
                f.write(resp.content)
            return path
    except Exception:
        pass
    return None


class _ImageSignals(QObject):
    finished = Signal(str, str)


class ImageDownloadRunnable(QRunnable):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.signals = _ImageSignals()
        self.setAutoDelete(True)

    @Slot()
    def run(self):
        path = download_image(self.url)
        self.signals.finished.emit(self.url, path or "")


def queue_image_download(url, callback):
    """Queue an image download on the global pool. callback(url, local_path)."""
    runnable = ImageDownloadRunnable(url)
    runnable.signals.finished.connect(callback)
    _pool.start(runnable)


class FeedLoaderThread(QThread):
    feed_loaded = Signal(list)
    stories_loaded = Signal(list)
    error = Signal(str)

    def __init__(self, client, parent=None):
        super().__init__(parent)
        self.client = client

    def run(self):
        try:
            stories = self.client.get_stories_tray_web()
            self.stories_loaded.emit(stories)
        except Exception as e:
            self.error.emit(f"Stories: {e}")

        try:
            feed = self.client.get_feed_web()
            self.feed_loaded.emit(feed)
        except Exception as e:
            self.error.emit(f"Feed: {e}")
