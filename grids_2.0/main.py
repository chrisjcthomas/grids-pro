import sys
import os
import logging
from PySide6.QtWidgets import QApplication, QInputDialog, QLineEdit
from ui.main_window import MainWindow
from core.client import ClientWrapper

logging.getLogger("instagrapi").setLevel(logging.INFO)


def get_challenge_code_gui(username, method):
    code, ok = QInputDialog.getText(
        None,
        "Instagram Security Challenge",
        f"Instagram sent a verification code via {method}.\n"
        f"Enter the 6-digit code for @{username}:",
        QLineEdit.EchoMode.Normal,
        "",
    )
    if ok and code.strip():
        return code.strip()
    return ""


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Grids")
    app.setOrganizationName("Grids")

    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    client = ClientWrapper()
    client.set_challenge_code_callback(get_challenge_code_gui)

    window = MainWindow(client=client)

    # Try to resume saved session (most recently updated file first)
    try:
        session_files = [f for f in os.listdir("sessions") if f.endswith(".json")]
        session_files.sort(
            key=lambda f: os.path.getmtime(os.path.join("sessions", f)),
            reverse=True,
        )
        sessions = [os.path.splitext(f)[0] for f in session_files]
    except FileNotFoundError:
        sessions = []

    if sessions:
        username = sessions[0]
        try:
            client.login_from_session(username)
            window.show_feed()
            print(f"Resumed session for {username}")
        except Exception as e:
            print(f"Session resume failed for {username}: {e}")

    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
