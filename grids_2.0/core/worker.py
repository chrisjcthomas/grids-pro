from PySide6.QtCore import QThread, Signal

class MediaWorker(QThread):
    finished = Signal(list)
    error = Signal(str)
    
    def __init__(self, client_wrapper, task_type="feed"):
        super().__init__()
        self.client_wrapper = client_wrapper
        self.task_type = task_type
        
    def run(self):
        try:
            if self.task_type == "feed":
                # This will be replaced with real instagrapi calls
                items = self.client_wrapper.get_home_feed()
                self.finished.emit(items)
        except Exception as e:
            self.error.emit(str(e))
