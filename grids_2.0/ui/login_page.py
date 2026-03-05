from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QLabel, QStackedWidget, QFrame, QApplication,
    QGraphicsDropShadowEffect,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor


class LoginPage(QWidget):
    """Login widget embedded inside MainWindow's content stack."""
    login_success = Signal()

    def __init__(self, client=None, parent=None):
        super().__init__(parent)
        self.client = client
        self.setObjectName("LoginPage")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # --- Card ---
        card = QFrame()
        card.setObjectName("LoginCard")
        card.setFixedSize(340, 320)
        card.setStyleSheet("""
            #LoginCard {
                background-color: #2a2a2a;
                border: 1px solid #3a3a3a;
                border-top: 3px solid #e1306c;
                border-radius: 4px;
            }
        """)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 120))
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(40, 30, 40, 30)
        card_layout.setSpacing(0)

        self.stack = QStackedWidget()
        card_layout.addWidget(self.stack)

        # --- Page 0: Login ---
        self.login_page_widget = QWidget()
        lp = QVBoxLayout(self.login_page_widget)
        lp.setContentsMargins(0, 0, 0, 0)
        lp.setSpacing(16)

        self.username_input = self._make_underline_input("Username")
        if self.username_input:
            lp.addWidget(self.username_input)

        pw_row = QHBoxLayout()
        pw_row.setSpacing(0)
        self.password_input = self._make_underline_input("Password", password=True)
        if self.password_input:
            pw_row.addWidget(self.password_input)
        
        forgot_btn = QPushButton("Forgot?")
        forgot_btn.setObjectName("ForgotLink")
        forgot_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        forgot_btn.setStyleSheet("""
            #ForgotLink {
                background: transparent; border: none;
                color: #8e8e8e; font-size: 12px;
                padding: 0px 0px 2px 4px;
            }
            #ForgotLink:hover { color: #c8c8c8; }
        """)
        pw_row.addWidget(forgot_btn, 0, Qt.AlignmentFlag.AlignBottom)
        lp.addLayout(pw_row)

        lp.addSpacing(8)

        self.login_btn = QPushButton("Log In With Instagram")
        self.login_btn.setObjectName("LoginBtn")
        self.login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_btn.setFixedHeight(38)
        self.login_btn.clicked.connect(self._on_login_clicked)
        lp.addWidget(self.login_btn)

        self.proxy_toggle = QPushButton("Advanced Options")
        self.proxy_toggle.setObjectName("ProxyToggle")
        self.proxy_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.proxy_toggle.setStyleSheet("""
            #ProxyToggle {
                background: transparent; border: none;
                color: #666666; font-size: 11px;
                text-align: center; padding: 4px;
            }
            #ProxyToggle:hover { color: #aaaaaa; }
        """)
        self.proxy_toggle.clicked.connect(self._toggle_proxy)
        lp.addWidget(self.proxy_toggle, 0, Qt.AlignmentFlag.AlignCenter)

        self.proxy_input = self._make_underline_input("Proxy (http://host:port)")
        if self.proxy_input:
            self.proxy_input.setVisible(False)
            self.proxy_input.setStyleSheet(self.proxy_input.styleSheet() + " font-size: 11px;")
            lp.addWidget(self.proxy_input)

        self.stack.addWidget(self.login_page_widget)

        # --- Page 1: 2FA ---
        self.verify_page = QWidget()
        vp = QVBoxLayout(self.verify_page)
        vp.setContentsMargins(0, 0, 0, 0)
        vp.setSpacing(16)

        self.verify_label = QLabel("Two-Factor Authentication")
        self.verify_label.setWordWrap(True)
        self.verify_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.verify_label.setStyleSheet("color: #c8c8c8; font-size: 13px;")
        vp.addWidget(self.verify_label)
        vp.addSpacing(4)

        self.code_input = self._make_underline_input("6-digit code")
        if self.code_input:
            vp.addWidget(self.code_input)
        
        vp.addSpacing(8)

        self.verify_btn = QPushButton("Verify")
        self.verify_btn.setObjectName("LoginBtn")
        self.verify_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.verify_btn.setFixedHeight(38)
        self.verify_btn.clicked.connect(self._on_verify_clicked)
        vp.addWidget(self.verify_btn)

        self.back_btn = QPushButton("Back to Login")
        self.back_btn.setObjectName("BackBtn")
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_btn.setFixedHeight(32)
        self.back_btn.clicked.connect(self._on_back_clicked)
        vp.addWidget(self.back_btn)

        self.stack.addWidget(self.verify_page)

        # --- Status / Error ---
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: #8e8e8e; font-size: 11px; margin-top: 6px;")
        self.status_label.setWordWrap(True)
        card_layout.addWidget(self.status_label)

        self.error_label = QLabel("")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setStyleSheet("color: #ed4956; font-size: 11px;")
        self.error_label.setWordWrap(True)
        card_layout.addWidget(self.error_label)

        outer.addWidget(card, 0, Qt.AlignmentFlag.AlignCenter)

    def _make_underline_input(self, placeholder, password=False):
        inp = QLineEdit()
        inp.setPlaceholderText(placeholder)
        inp.setObjectName("UnderlineInput")
        if password:
            inp.setEchoMode(QLineEdit.EchoMode.Password)
        inp.setStyleSheet("""
            #UnderlineInput {
                background: transparent; border: none;
                border-bottom: 1px solid #4a4a4a;
                color: #e0e0e0; font-size: 13px; padding: 6px 2px;
            }
            #UnderlineInput:focus { border-bottom: 1px solid #e1306c; }
            #UnderlineInput::placeholder { color: #6a6a6a; }
        """)
        return inp

    def _toggle_proxy(self):
        if self.proxy_input:
            visible = not self.proxy_input.isVisible()
            self.proxy_input.setVisible(visible)
            self.proxy_toggle.setText("Hide Advanced" if visible else "Advanced Options")

    def _set_busy(self, busy):
        self.login_btn.setEnabled(not busy)
        self.verify_btn.setEnabled(not busy)
        if busy:
            self.error_label.setText("")
            self.status_label.setText("Connecting to Instagram...")
        else:
            self.status_label.setText("")
        QApplication.processEvents()

    def _on_login_clicked(self):
        if not self.username_input or not self.password_input or not self.proxy_input:
            return

        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        proxy = self.proxy_input.text().strip()

        if not username or not password:
            self.error_label.setText("Please enter your username and password.")
            return

        self._set_busy(True)

        if proxy and self.client:
            self.client.set_proxy(proxy)

        if self.client:
            try:
                self.client.login(username, password)
                self.status_label.setText("")
                self.login_success.emit()
            except Exception as e:
                self._set_busy(False)
                from core.client import WebTwoFactorRequired
                if isinstance(e, WebTwoFactorRequired):
                    self.verify_label.setText(
                        "Two-Factor Authentication Required\n"
                        "Enter the code sent to your email or authenticator app."
                    )
                    if self.code_input:
                        self.code_input.clear()
                        self.code_input.setFocus()
                    self.stack.setCurrentIndex(1)
                    self.error_label.setText("")
                else:
                    self.error_label.setText(f"Login failed: {e}")

    def _on_verify_clicked(self):
        if not self.code_input or not self.username_input:
            return

        code = self.code_input.text().strip()
        if not code:
            self.error_label.setText("Please enter the verification code.")
            return

        username = self.username_input.text().strip()
        self._set_busy(True)

        if self.client:
            try:
                self.client.submit_2fa_code(username, code)
                self.status_label.setText("")
                self.login_success.emit()
            except Exception as e:
                self._set_busy(False)
                self.error_label.setText(f"Verification failed: {e}")

    def _on_back_clicked(self):
        self.stack.setCurrentIndex(0)
        self.error_label.setText("")
        self.status_label.setText("")
        if self.code_input:
            self.code_input.clear()
