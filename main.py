"""Spotify Account Generator desktop application."""
from __future__ import annotations

import csv
import sys
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QInputDialog,
)
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl

from account_studio.core import generate_signup_details
from account_studio.vault import Vault, VaultError

APP_DIR = Path(__file__).resolve().parent
VAULT_PATH = APP_DIR / "data" / "vault.sqlite3"
SPOTIFY_SIGNUP = "https://www.spotify.com/signup"


DARK_STYLE = """
QWidget { background: #101411; color: #e8eee9; font-family: 'Segoe UI'; font-size: 10pt; }
QMainWindow { background: #101411; }
QLabel#muted { color: #89958c; }
QLabel#brand { color: #dff7e8; font-size: 23pt; font-weight: 700; }
QLabel#section { color: #e7f1e9; font-size: 13pt; font-weight: 650; }
QLineEdit { background: #171e19; border: 1px solid #2b382e; border-radius: 8px; padding: 10px; selection-background-color: #1ed760; }
QLineEdit:focus { border: 1px solid #1ed760; }
QPushButton { background: #202a22; border: 1px solid #354338; border-radius: 8px; padding: 10px 14px; font-weight: 600; }
QPushButton:hover { background: #29372c; border-color: #58735d; }
QPushButton#primary { background: #1ed760; color: #07140b; border: 0; }
QPushButton#primary:hover { background: #39e477; }
QPushButton#subtle { background: transparent; border: 1px solid #354338; }
QTableWidget { background: #141b16; alternate-background-color: #18211a; border: 1px solid #2b382e; border-radius: 8px; gridline-color: #29342b; }
QHeaderView::section { background: #1b241d; color: #aab9ad; border: 0; padding: 9px; font-weight: 600; }
QTableWidget::item { padding: 7px; }
"""


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Spotify Account Generator")
        self.resize(980, 720)
        self.vault = Vault(VAULT_PATH)
        self.current = None
        self._build_ui()
        self._prompt_unlock()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(34, 28, 34, 28)
        layout.setSpacing(18)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        title = QLabel("Spotify Account Generator")
        title.setObjectName("brand")
        subtitle = QLabel("PERSONAL SIGNUP WORKSPACE  ·  LOCAL-FIRST")
        subtitle.setObjectName("muted")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()
        self.vault_status = QLabel("VAULT LOCKED")
        self.vault_status.setObjectName("muted")
        header.addWidget(self.vault_status, alignment=Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(header)

        intro = QLabel("Prepare your details. Complete registration securely on Spotify.")
        intro.setObjectName("muted")
        layout.addWidget(intro)

        form = QFormLayout()
        form.setVerticalSpacing(12)
        self.domain = QLineEdit()
        self.domain.setPlaceholderText("example.com or you@example.com")
        form.addRow("Email domain / address", self.domain)
        self.email = QLineEdit()
        self.email.setReadOnly(True)
        self.password = QLineEdit()
        self.password.setReadOnly(True)
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.display_name = QLineEdit()
        self.display_name.setReadOnly(True)
        form.addRow("Prepared email", self.email)
        form.addRow("Strong password", self.password)
        form.addRow("Display name", self.display_name)
        layout.addLayout(form)

        actions = QHBoxLayout()
        generate = QPushButton("Generate details")
        generate.setObjectName("primary")
        generate.clicked.connect(self.generate)
        actions.addWidget(generate)
        self.save_button = QPushButton("Save to encrypted vault")
        self.save_button.clicked.connect(self.save_entry)
        self.save_button.setEnabled(False)
        actions.addWidget(self.save_button)
        copy_email = QPushButton("Copy email")
        copy_email.clicked.connect(lambda: self.copy_value(self.email.text()))
        actions.addWidget(copy_email)
        copy_password = QPushButton("Copy password")
        copy_password.clicked.connect(lambda: self.copy_value(self.password.text()))
        actions.addWidget(copy_password)
        actions.addStretch()
        layout.addLayout(actions)

        vault_header = QHBoxLayout()
        section = QLabel("Your saved details")
        section.setObjectName("section")
        vault_header.addWidget(section)
        vault_header.addStretch()
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh_entries)
        vault_header.addWidget(refresh)
        self.export_button = QPushButton("Export CSV")
        self.export_button.clicked.connect(self.export_csv)
        vault_header.addWidget(self.export_button)
        layout.addLayout(vault_header)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Email", "Display name", "Created"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table, 1)

        footer = QHBoxLayout()
        note = QLabel("No automatic Spotify registration · No private API · Your vault stays on this device")
        note.setObjectName("muted")
        footer.addWidget(note)
        footer.addStretch()
        open_spotify = QPushButton("Open official Spotify signup ↗")
        open_spotify.setObjectName("primary")
        open_spotify.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SPOTIFY_SIGNUP)))
        footer.addWidget(open_spotify)
        layout.addLayout(footer)

        delete_action = QAction("Delete selected", self)
        delete_action.triggered.connect(self.delete_selected)
        self.addAction(delete_action)
        delete_action.setShortcut("Delete")
        self.setCentralWidget(root)

    def _prompt_unlock(self) -> None:
        if not self.vault.is_initialized:
            password, ok = QInputDialog.getText(
                self, "Create encrypted vault", "Create a master password (at least 10 characters):",
                QLineEdit.EchoMode.Password,
            )
            if not ok:
                self.close()
                return
            confirm, ok = QInputDialog.getText(
                self, "Confirm master password", "Enter the master password again:",
                QLineEdit.EchoMode.Password,
            )
            if not ok or password != confirm:
                QMessageBox.warning(self, "Vault not created", "The passwords did not match.")
                self.close()
                return
            try:
                self.vault.initialize(password)
            except (ValueError, VaultError) as exc:
                QMessageBox.critical(self, "Vault error", str(exc))
                self.close()
                return
        else:
            password, ok = QInputDialog.getText(
                self, "Unlock vault", "Enter your vault master password:",
                QLineEdit.EchoMode.Password,
            )
            if not ok:
                self.close()
                return
            try:
                self.vault.unlock(password)
            except (ValueError, VaultError) as exc:
                QMessageBox.critical(self, "Unable to unlock", str(exc))
                self.close()
                return
        self.vault_status.setText("● VAULT UNLOCKED")
        self.vault_status.setStyleSheet("color: #1ed760; font-weight: 700;")
        self.refresh_entries()

    def generate(self) -> None:
        try:
            self.current = generate_signup_details(self.domain.text())
        except ValueError as exc:
            QMessageBox.warning(self, "Check email domain", str(exc))
            return
        self.email.setText(self.current.email)
        self.password.setText(self.current.password)
        self.display_name.setText(self.current.display_name)
        self.save_button.setEnabled(True)

    def copy_value(self, value: str) -> None:
        if value:
            QApplication.clipboard().setText(value)
            self.statusBar().showMessage("Copied to clipboard", 2500)

    def save_entry(self) -> None:
        if not self.current:
            return
        try:
            self.vault.add(self.current.email, self.current.password, self.current.display_name)
            self.refresh_entries()
            self.statusBar().showMessage("Saved in encrypted local vault", 3000)
        except Exception as exc:
            QMessageBox.critical(self, "Save failed", str(exc))

    def refresh_entries(self) -> None:
        try:
            entries = self.vault.list_entries()
        except VaultError:
            return
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            for col, key in enumerate(("email", "display_name", "created_at")):
                self.table.setItem(row, col, QTableWidgetItem(str(entry[key])))
            self.table.item(row, 0).setData(Qt.ItemDataRole.UserRole, entry["id"])

    def delete_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            return
        entry_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        answer = QMessageBox.question(self, "Delete entry", "Permanently delete the selected saved entry?")
        if answer == QMessageBox.StandardButton.Yes:
            self.vault.delete(int(entry_id))
            self.refresh_entries()

    def export_csv(self) -> None:
        try:
            entries = self.vault.list_entries()
        except VaultError as exc:
            QMessageBox.warning(self, "Vault locked", str(exc))
            return
        if not entries:
            QMessageBox.information(self, "Nothing to export", "The vault is empty.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export saved details", "spotify-details.csv", "CSV files (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=["email", "password", "display_name", "created_at"])
            writer.writeheader()
            for entry in entries:
                writer.writerow({key: entry[key] for key in writer.fieldnames})
        QMessageBox.information(self, "Export complete", "CSV exported. Keep this file private and secure.")


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLE)
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
