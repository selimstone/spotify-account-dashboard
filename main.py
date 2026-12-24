from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QSettings, QThread, Signal, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import (
    QApplication, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from spotify_profile import ProfileError, parse_profile
from spotify_oauth import authorize, DEFAULT_REDIRECT_URI

APP_NAME = "Spotify Profile Assistant"
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "").strip()

STYLE = """
QMainWindow, QWidget { background: #101411; color: #e8eee9; font-family: 'Segoe UI'; font-size: 10pt; }
QLabel#brand { color: #e8f7ec; font-size: 24pt; font-weight: 700; }
QLabel#muted { color: #91a096; }
QLabel#section { color: #e4eee6; font-size: 12pt; font-weight: 650; }
QFrame#panel { background: #171e19; border: 1px solid #2b382e; border-radius: 12px; }
QLineEdit { background: #101713; border: 1px solid #344237; border-radius: 8px; padding: 11px; color: #f0f5f1; }
QLineEdit:focus { border: 1px solid #1ed760; }
QPushButton { background: #202b23; border: 1px solid #3a4b3d; border-radius: 8px; padding: 10px 14px; font-weight: 600; }
QPushButton:hover { background: #2a392e; }
QPushButton:disabled { color: #647168; background: #171d19; }
QPushButton#primary { background: #1ed760; color: #07140b; border: 0; }
QPushButton#primary:hover { background: #3be477; }
"""

class AuthWorker(QObject):
    finished = Signal(dict, dict)
    failed = Signal(str)

    def __init__(self, client_id: str):
        super().__init__()
        self.client_id = client_id

    def run(self):
        try:
            token, profile = authorize(self.client_id)
            self.finished.emit(token, profile)
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(760, 600)
        self.resize(900, 680)
        self.settings = QSettings("SelimStone", "SpotifyProfileAssistant")
        self.thread = None
        self.worker = None
        self._build()

    def _build(self):
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(18)

        header = QVBoxLayout()
        title = QLabel("Spotify Profile Assistant")
        title.setObjectName("brand")
        subtitle = QLabel("OFFICIAL LOGIN · PROFILE SHORTCUTS · MANUAL FOLLOW")
        subtitle.setObjectName("muted")
        header.addWidget(title)
        header.addWidget(subtitle)
        layout.addLayout(header)

        panel = QFrame()
        panel.setObjectName("panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 22, 22, 22)
        panel_layout.setSpacing(14)

        section = QLabel("Target profile")
        section.setObjectName("section")
        panel_layout.addWidget(section)
        hint = QLabel("Spotify kullanıcı profil bağlantısını veya spotify:user biçimini yapıştır.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        panel_layout.addWidget(hint)

        self.profile_input = QLineEdit()
        self.profile_input.setPlaceholderText("https://open.spotify.com/user/...")
        panel_layout.addWidget(self.profile_input)

        self.profile_status = QLabel("Henüz profil seçilmedi.")
        self.profile_status.setObjectName("muted")
        panel_layout.addWidget(self.profile_status)

        actions = QHBoxLayout()
        self.open_button = QPushButton("Open profile in Spotify")
        self.open_button.setObjectName("primary")
        self.open_button.clicked.connect(self.open_profile)
        actions.addWidget(self.open_button)
        self.copy_button = QPushButton("Copy profile link")
        self.copy_button.clicked.connect(self.copy_profile)
        actions.addWidget(self.copy_button)
        panel_layout.addLayout(actions)
        layout.addWidget(panel)

        auth_panel = QFrame()
        auth_panel.setObjectName("panel")
        auth_layout = QVBoxLayout(auth_panel)
        auth_layout.setContentsMargins(22, 22, 22, 22)
        auth_layout.setSpacing(12)
        auth_title = QLabel("Connect your Spotify account")
        auth_title.setObjectName("section")
        auth_layout.addWidget(auth_title)
        auth_hint = QLabel(
            "Spotify Developer Dashboard uygulamanın Client ID değerini gir. "
            "Redirect URI olarak " + DEFAULT_REDIRECT_URI + " tanımlanmalıdır."
        )
        auth_hint.setObjectName("muted")
        auth_hint.setWordWrap(True)
        auth_layout.addWidget(auth_hint)

        self.client_id = QLineEdit()
        self.client_id.setPlaceholderText("Spotify Client ID")
        self.client_id.setText(self.settings.value("client_id", CLIENT_ID))
        auth_layout.addWidget(self.client_id)

        auth_actions = QHBoxLayout()
        self.connect_button = QPushButton("Connect with Spotify")
        self.connect_button.setObjectName("primary")
        self.connect_button.clicked.connect(self.connect_spotify)
        auth_actions.addWidget(self.connect_button)
        self.signup_button = QPushButton("Create / manage account")
        self.signup_button.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl("https://www.spotify.com/signup/"))
        )
        auth_actions.addWidget(self.signup_button)
        auth_layout.addLayout(auth_actions)

        self.account_status = QLabel("Not connected")
        self.account_status.setObjectName("muted")
        self.account_status.setWordWrap(True)
        auth_layout.addWidget(self.account_status)
        layout.addWidget(auth_panel)

        footer = QLabel(
            "Follow işlemi Spotify uygulamasında kullanıcı tarafından tamamlanır. "
            "Bu araç hesap oluşturmaz, proxy kullanmaz ve otomatik takip isteği göndermez."
        )
        footer.setObjectName("muted")
        footer.setWordWrap(True)
        layout.addStretch(1)
        layout.addWidget(footer)
        self.setCentralWidget(root)

    def _get_profile(self):
        try:
            return parse_profile(self.profile_input.text())
        except ProfileError as exc:
            QMessageBox.warning(self, "Invalid profile", str(exc))
            return None

    def open_profile(self):
        profile = self._get_profile()
        if not profile:
            return
        self.profile_status.setText(f"Profile ID: {profile.user_id} · Spotify link is ready.")
        QDesktopServices.openUrl(QUrl(profile.url))

    def copy_profile(self):
        profile = self._get_profile()
        if not profile:
            return
        QApplication.clipboard().setText(profile.url)
        self.profile_status.setText("Profile link copied.")

    def connect_spotify(self):
        client_id = self.client_id.text().strip()
        if len(client_id) < 20:
            QMessageBox.warning(self, "Client ID required", "Spotify Client ID değerini gir.")
            return
        self.settings.setValue("client_id", client_id)
        self.connect_button.setEnabled(False)
        self.account_status.setText("Spotify authorization is waiting in your browser…")
        self.thread = QThread(self)
        self.worker = AuthWorker(client_id)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.auth_success)
        self.worker.failed.connect(self.auth_failed)
        self.worker.finished.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)
        self.thread.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def auth_success(self, token: dict, profile: dict):
        display_name = profile.get("display_name") or "Spotify user"
        user_id = profile.get("id", "unknown")
        self.account_status.setText(f"Connected as {display_name} · ID: {user_id}")
        self.connect_button.setEnabled(True)

    def auth_failed(self, message: str):
        self.account_status.setText("Connection failed.")
        self.connect_button.setEnabled(True)
        QMessageBox.warning(self, "Spotify connection failed", message)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
