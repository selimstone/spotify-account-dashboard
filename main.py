"""Spotify Account Generator desktop application."""
from __future__ import annotations

import csv
import json
import queue
import sys
import threading
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, QTimer, QObject, Signal, QRunnable, QThreadPool
from PySide6.QtGui import QAction, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFormLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QInputDialog, QSlider, QPlainTextEdit,
)

from account_studio.core import check_mail_domain, validate_signup_details
from account_studio.vault import Vault, VaultError\nfrom account_studio.generator import generate_and_save
from spotify_oauth import authorize as spotify_authorize, DEFAULT_REDIRECT_URI

SPOTIFY_CLIENT_ID = "cefbc96478d1441b8f6a9d88fc9e7e16"

APP_DIR = Path(__file__).resolve().parent
VAULT_PATH = APP_DIR / "data" / "vault.sqlite3"
SPOTIFY_SIGNUP = "https://www.spotify.com/signup/"
SPOTIFY_LOGIN = "https://accounts.spotify.com/en/login"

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
QPushButton:disabled { color: #657168; background: #171d19; border-color: #252e27; }
QPushButton#primary { background: #1ed760; color: #07140b; border: 0; }
QPushButton#primary:hover { background: #39e477; }
QPushButton#subtle { background: transparent; border: 1px solid #354338; }
QTableWidget { background: #141b16; alternate-background-color: #18211a; border: 1px solid #2b382e; border-radius: 8px; gridline-color: #29342b; }
QHeaderView::section { background: #1b241d; color: #aab9ad; border: 0; padding: 9px; font-weight: 600; }
QTableWidget::item { padding: 7px; }
"""




class GeneratorSignals(QObject):
    finished = Signal(object, str)
    failed = Signal(str)


class GeneratorWorker(QRunnable):
    def __init__(self, count: int, domain: str) -> None:
        super().__init__()
        self.count = count
        self.domain = domain
        self.signals = GeneratorSignals()

    def run(self) -> None:
        try:
            results, output_path = generate_and_save(
                self.count, self.domain, output_dir=APP_DIR / "Accounts"
            )
            self.signals.finished.emit(results, str(output_path))
        except Exception as exc:
            self.signals.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Spotify Account Generator")
        self.setMinimumSize(900, 680)
        self.resize(1080, 780)
        self.vault = Vault(VAULT_PATH)
        self.unlocked = False
        self.oauth_results: queue.Queue = queue.Queue()\n        self.thread_pool = QThreadPool.globalInstance()\n        self.generator_worker = None
        self.oauth_timer = QTimer(self)
        self.oauth_timer.setInterval(400)
        self.oauth_timer.timeout.connect(self._poll_spotify_login)
        self._build_ui()
        self._prompt_unlock()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(34, 28, 34, 28)
        layout.setSpacing(16)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        title = QLabel("Spotify Account Generator")
        title.setObjectName("brand")
        subtitle = QLabel("PERSONAL ACCOUNT DETAILS WORKSPACE")
        subtitle.setObjectName("muted")
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()
        self.vault_status = QLabel("● VAULT LOCKED")
        self.vault_status.setObjectName("muted")
        header.addWidget(self.vault_status, alignment=Qt.AlignmentFlag.AlignVCenter)
        self.lock_button = QPushButton("Unlock vault")
        self.lock_button.clicked.connect(self._toggle_vault)
        header.addWidget(self.lock_button)
        layout.addLayout(header)

        intro = QLabel(
            "Kullanıcı adı, şifre ve e-posta uzantısını kendin belirle. "
            "Uygulama e-posta adresi metnini hazırlar; posta kutusu oluşturmaz."
        )
        intro.setObjectName("muted")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        form = QFormLayout()
        form.setVerticalSpacing(12)
        self.username = QLineEdit()
        self.username.setPlaceholderText("Örn. kullaniciadi")
        self.domain = QLineEdit()
        self.domain.setPlaceholderText("Örn. ornekalanadi.com")
        self.email = QLineEdit()
        self.email.setReadOnly(True)
        self.email.setPlaceholderText("E-posta adresi burada hazırlanacak")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Kendi şifreni gir (en az 8 karakter)")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Kullanıcı adı", self.username)
        form.addRow("E-posta alan adı", self.domain)
        domain_row = QHBoxLayout()
        self.check_domain_button = QPushButton("Alan adını kontrol et")
        self.check_domain_button.clicked.connect(self.check_domain)
        domain_row.addWidget(self.check_domain_button)
        self.domain_status = QLabel("Özel alan adı için MX kaydı kontrol edilebilir.")
        self.domain_status.setObjectName("muted")
        self.domain_status.setWordWrap(True)
        domain_row.addWidget(self.domain_status, 1)
        form.addRow("E-posta alımı", domain_row)
        form.addRow("Hazırlanan e-posta", self.email)
        password_row = QHBoxLayout()
        password_row.addWidget(self.password, 1)
        self.reveal_button = QPushButton("Show")
        self.reveal_button.setObjectName("subtle")
        self.reveal_button.setCheckable(True)
        self.reveal_button.toggled.connect(self._toggle_password_visibility)
        password_row.addWidget(self.reveal_button)
        form.addRow("Belirlediğin şifre", password_row)
        layout.addLayout(form)

        actions = QHBoxLayout()
        self.prepare_button = QPushButton("Prepare email")
        self.prepare_button.setObjectName("primary")
        self.prepare_button.clicked.connect(self.prepare)
        actions.addWidget(self.prepare_button)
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

        generator_header = QLabel("Number of accounts to generate:")
        generator_header.setObjectName("section")
        layout.addWidget(generator_header)
        self.account_count = QSlider(Qt.Orientation.Horizontal)
        self.account_count.setRange(1, 100)
        self.account_count.setValue(5)
        self.account_count.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.account_count.setTickInterval(10)
        self.account_count.valueChanged.connect(
            lambda value: self.account_count_label.setText(str(value))
        )
        count_row = QHBoxLayout()
        count_row.addWidget(self.account_count, 1)
        self.account_count_label = QLabel("5")
        count_row.addWidget(self.account_count_label)
        layout.addLayout(count_row)

        generator_actions = QHBoxLayout()
        self.generate_button = QPushButton("Generate Accounts")
        self.generate_button.setObjectName("primary")
        self.generate_button.clicked.connect(self.generate_accounts)
        generator_actions.addWidget(self.generate_button)
        self.open_signup_button = QPushButton("Open official Spotify signup")
        self.open_signup_button.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(SPOTIFY_SIGNUP))
        )
        generator_actions.addWidget(self.open_signup_button)
        layout.addLayout(generator_actions)

        self.generated_output = QPlainTextEdit()
        self.generated_output.setReadOnly(True)
        self.generated_output.setPlaceholderText("EMAIL:PASSWORD results will appear here")
        self.generated_output.setMinimumHeight(150)
        layout.addWidget(self.generated_output)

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
        self.export_button.setEnabled(False)
        vault_header.addWidget(self.export_button)
        layout.addLayout(vault_header)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Username", "Email", "Created"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table, 1)

        spotify_row = QHBoxLayout()
        self.spotify_status = QLabel("Spotify hesabı bağlı değil.")
        self.spotify_status.setObjectName("muted")
        spotify_row.addWidget(self.spotify_status, 1)
        self.spotify_connect = QPushButton("Spotify ile güvenli giriş")
        self.spotify_connect.setObjectName("primary")
        self.spotify_connect.clicked.connect(self.connect_spotify)
        spotify_row.addWidget(self.spotify_connect)
        layout.addLayout(spotify_row)

        footer = QHBoxLayout()
        note = QLabel("LOCAL ENCRYPTED VAULT · CSV EXPORT CONTAINS PLAINTEXT PASSWORDS")
        note.setObjectName("muted")
        footer.addWidget(note)
        footer.addStretch()
        signup = QPushButton("Spotify signup ↗")
        signup.setObjectName("primary")
        signup.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SPOTIFY_SIGNUP)))
        footer.addWidget(signup)
        login = QPushButton("Spotify login ↗")
        login.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SPOTIFY_LOGIN)))
        footer.addWidget(login)
        layout.addLayout(footer)

        delete_action = QAction("Delete selected", self)
        delete_action.triggered.connect(self.delete_selected)
        delete_action.setShortcut("Delete")
        self.addAction(delete_action)
        self.setCentralWidget(root)


    def generate_accounts(self) -> None:
        domain = self.domain.text().strip()
        if not domain:
            QMessageBox.warning(self, "Email Domain", "Please enter a valid email domain.")
            return
        try:
            # Syntax validation happens before launching background work.
            from account_studio.core import prepare_email
            prepare_email("validation", domain)
        except ValueError as exc:
            QMessageBox.warning(self, "Email Domain", str(exc))
            return

        self.generate_button.setEnabled(False)
        self.generated_output.clear()
        self.generated_output.appendPlainText("Preparing signup details…")
        worker = GeneratorWorker(self.account_count.value(), domain)
        self.generator_worker = worker
        worker.signals.finished.connect(self._generation_finished)
        worker.signals.failed.connect(self._generation_failed)
        self.thread_pool.start(worker)

    def _generation_finished(self, results, output_path: str) -> None:
        self.generate_button.setEnabled(True)
        self.generated_output.clear()
        for item in results:
            self.generated_output.appendPlainText(f"{item.email}:{item.password}")
        self.generated_output.appendPlainText("")
        self.generated_output.appendPlainText(f"Saved to: {output_path}")
        self.statusBar().showMessage(
            f"{len(results)} signup detail sets generated and saved to TXT.", 6000
        )
        QMessageBox.information(
            self,
            "Generation complete",
            f"{len(results)} credential sets were prepared.\n\n"
            "They are not Spotify accounts yet. Complete each registration yourself "
            "on Spotify's official signup page.\n\n"
            f"TXT file: {output_path}",
        )

    def _generation_failed(self, message: str) -> None:
        self.generate_button.setEnabled(True)
        self.generated_output.clear()
        QMessageBox.critical(self, "Generation failed", message)

    def connect_spotify(self) -> None:
        if not self.unlocked:
            return
        self.spotify_connect.setEnabled(False)
        self.spotify_status.setText("Spotify tarayıcı oturumu bekleniyor…")
        def worker():
            try:
                self.oauth_results.put(("success", spotify_authorize(SPOTIFY_CLIENT_ID, DEFAULT_REDIRECT_URI)))
            except Exception as exc:
                self.oauth_results.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()
        self.oauth_timer.start()

    def _poll_spotify_login(self) -> None:
        try:
            status, payload = self.oauth_results.get_nowait()
        except queue.Empty:
            return
        self.oauth_timer.stop()
        self.spotify_connect.setEnabled(self.unlocked)
        if status != "success":
            self.spotify_status.setText("Spotify bağlantısı başarısız.")
            QMessageBox.warning(self, "Spotify bağlantısı", str(payload))
            return
        token, profile = payload
        email = str(profile.get("email") or profile.get("id") or "Spotify hesabı")
        display_name = str(profile.get("display_name") or profile.get("id") or "Spotify hesabı")
        try:
            self.vault.save_oauth_session(token, profile)
            self.vault.add(email, "", display_name, username="Spotify OAuth")
        except (VaultError, OSError) as exc:
            QMessageBox.critical(self, "Token saklanamadı", str(exc))
            return
        self.spotify_status.setText(f"Bağlandı: {display_name} · {email}")
        self.statusBar().showMessage("Spotify profili doğrulandı; OAuth belirteci şifreli kasaya kaydedildi.", 6000)
        self.refresh_entries()

    def _toggle_password_visibility(self, visible: bool) -> None:
        self.password.setEchoMode(
            QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        )
        self.reveal_button.setText("Hide" if visible else "Show")

    def _set_unlocked(self, unlocked: bool) -> None:
        self.unlocked = unlocked
        self.vault_status.setText("● VAULT UNLOCKED" if unlocked else "● VAULT LOCKED")
        self.vault_status.setStyleSheet(
            "color: #1ed760; font-weight: 700;" if unlocked else "color: #89958c;"
        )
        self.lock_button.setText("Lock vault" if unlocked else "Unlock vault")
        self.save_button.setEnabled(unlocked and bool(self.email.text()) and bool(self.password.text()))
        self.export_button.setEnabled(unlocked)
        self.prepare_button.setEnabled(unlocked)
        self.check_domain_button.setEnabled(unlocked)
        self.spotify_connect.setEnabled(unlocked)
        if not unlocked:
            self.table.setRowCount(0)

    def _prompt_unlock(self) -> bool:
        creating = not self.vault.is_initialized
        title = "Create encrypted vault" if creating else "Unlock vault"
        prompt = (
            "Create a master password (at least 10 characters):"
            if creating else "Enter your vault master password:"
        )
        password, ok = QInputDialog.getText(self, title, prompt, QLineEdit.EchoMode.Password)
        if not ok:
            return False
        if creating:
            confirm, ok = QInputDialog.getText(
                self, "Confirm master password", "Enter the master password again:",
                QLineEdit.EchoMode.Password,
            )
            if not ok or password != confirm:
                QMessageBox.warning(self, "Vault not created", "The passwords did not match.")
                return False
        try:
            if creating:
                self.vault.initialize(password)
            else:
                self.vault.unlock(password)
        except (ValueError, VaultError) as exc:
            QMessageBox.critical(self, "Vault error", str(exc))
            return False
        self._set_unlocked(True)
        self.refresh_entries()
        return True

    def _toggle_vault(self) -> None:
        if self.unlocked:
            self.vault.lock()
            self.username.clear()
            self.email.clear()
            self.password.clear()
            self.reveal_button.setChecked(False)
            self._set_unlocked(False)
            self.statusBar().showMessage("Vault locked", 2500)
        elif self._prompt_unlock():
            self.statusBar().showMessage("Vault unlocked", 2500)

    def check_domain(self) -> None:
        domain = self.domain.text().strip()
        try:
            available, message = check_mail_domain(domain)
        except ValueError as exc:
            QMessageBox.warning(self, "Alan adını kontrol et", str(exc))
            return
        self.domain_status.setText(("✓ " if available else "✕ ") + message)
        self.domain_status.setStyleSheet(
            "color: #1ed760;" if available else "color: #f0a36b;"
        )
        self.statusBar().showMessage(
            "MX kaydı bulundu" if available else "E-posta alımı doğrulanamadı", 4000
        )

    def prepare(self) -> None:
        try:
            details = validate_signup_details(
                self.username.text(), self.password.text(), self.domain.text()
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Bilgileri kontrol et", str(exc))
            return
        self.email.setText(details.email)
        self.save_button.setEnabled(self.unlocked)
        self.statusBar().showMessage("E-posta adresi metni hazırlandı", 2500)

    def copy_value(self, value: str) -> None:
        if value:
            QApplication.clipboard().setText(value)
            self.statusBar().showMessage("Copied to clipboard. Clear it when finished.", 3500)

    def save_entry(self) -> None:
        if not self.unlocked:
            return
        try:
            details = validate_signup_details(
                self.username.text(), self.password.text(), self.domain.text()
            )
            self.email.setText(details.email)
            self.vault.add(
                details.email, details.password, details.display_name,
                username=details.username,
            )
            self.refresh_entries()
            self.statusBar().showMessage("Saved in encrypted local vault", 3000)
        except (ValueError, VaultError, OSError) as exc:
            QMessageBox.critical(self, "Save failed", str(exc))

    def refresh_entries(self) -> None:
        if not self.unlocked:
            return
        try:
            entries = self.vault.list_entries()
        except VaultError as exc:
            QMessageBox.warning(self, "Vault error", str(exc))
            return
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            self.table.setItem(row, 0, QTableWidgetItem(str(entry["username"])))
            self.table.setItem(row, 1, QTableWidgetItem(str(entry["email"])))
            self.table.setItem(row, 2, QTableWidgetItem(str(entry["created_at"])))
            self.table.item(row, 0).setData(Qt.ItemDataRole.UserRole, entry["id"])

    def delete_selected(self) -> None:
        if not self.unlocked:
            return
        row = self.table.currentRow()
        if row < 0:
            return
        entry_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        answer = QMessageBox.question(
            self, "Delete entry", "Permanently delete the selected saved entry?"
        )
        if answer == QMessageBox.StandardButton.Yes:
            try:
                self.vault.delete(int(entry_id))
                self.refresh_entries()
                self.statusBar().showMessage("Entry deleted", 2500)
            except (VaultError, OSError) as exc:
                QMessageBox.critical(self, "Delete failed", str(exc))

    def export_csv(self) -> None:
        if not self.unlocked:
            return
        try:
            entries = self.vault.list_entries()
        except VaultError as exc:
            QMessageBox.warning(self, "Vault locked", str(exc))
            return
        if not entries:
            QMessageBox.information(self, "Nothing to export", "The vault is empty.")
            return
        answer = QMessageBox.warning(
            self, "Export sensitive data",
            "CSV files are not encrypted and contain passwords in plain text. "
            "Store the export securely. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export saved details", "spotify-details.csv", "CSV files (*.csv)"
        )
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                fields = ["username", "email", "password", "display_name", "created_at"]
                writer = csv.DictWriter(file, fieldnames=fields)
                writer.writeheader()
                for entry in entries:
                    writer.writerow({key: entry.get(key, "") for key in fields})
        except OSError as exc:
            QMessageBox.critical(self, "Export failed", f"Could not write the CSV file:\n{exc}")
            return
        QMessageBox.information(
            self, "Export complete", "CSV exported successfully. Keep this file private."
        )

    def closeEvent(self, event) -> None:
        self.vault.lock()
        super().closeEvent(event)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Spotify Account Generator")
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLE)
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    if not window.unlocked:
        return 0
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
