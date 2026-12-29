
import sys
import time
import os
import shutil

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QCheckBox,
    QFileDialog,
    QListWidget,
    QMessageBox,
    QDialog,
    QDialogButtonBox,
)

from core.knowledge_base import KnowledgeBase


# ============================================================
# KNOWLEDGE BASE WORKER
# ============================================================

class KnowledgeWorker(QThread):

    loaded = pyqtSignal(int, float)
    error = pyqtSignal(str)

    def __init__(self, knowledge_base):
        super().__init__()

        self.knowledge_base = knowledge_base

    def run(self):

        try:

            start = time.time()

            self.knowledge_base.refresh()

            elapsed = time.time() - start

            self.loaded.emit(
                len(self.knowledge_base.documents),
                elapsed
            )

        except Exception as e:

            self.error.emit(
                str(e)
            )


# ============================================================
# AI WORKER
# ============================================================

class AIWorker(QThread):

    started = pyqtSignal(str, str)
    chunk = pyqtSignal(str)
    finished = pyqtSignal(float)
    error = pyqtSignal(str)

    def __init__(
        self,
        engine,
        task,
        agent,
        model,
        knowledge_base=None,
        use_knowledge=False
    ):

        super().__init__()

        self.engine = engine
        self.task = task
        self.agent = agent
        self.model = model

        self.knowledge_base = knowledge_base
        self.use_knowledge = use_knowledge

    def run(self):

        try:

            start = time.time()

            actual_task = self.task

            # =================================================
            # KNOWLEDGE BASE
            # =================================================

            if (
                self.use_knowledge
                and self.knowledge_base is not None
            ):

                context = self.knowledge_base.build_context(
                    self.task,
                    max_results=5,
                    max_chars=6000
                )

                if context:

                    actual_task = (
                        "Use the following local knowledge "
                        "when answering the user's question. "
                        "Only use it when relevant.\n\n"
                        "LOCAL KNOWLEDGE:\n"
                        "====================\n"
                        f"{context}\n"
                        "====================\n\n"
                        "USER QUESTION:\n"
                        f"{self.task}"
                    )

            # =================================================
            # RUN MODEL
            # =================================================

            # Route on the user's question only, not the added knowledge text
            selected_agent = self.agent

            if selected_agent == "auto":
                selected_agent = self.engine.choose_agent(self.task)

            agent, model, stream = self.engine.stream(
                actual_task,
                selected_agent=selected_agent,
                selected_model=self.model
            )

            self.started.emit(
                agent,
                model
            )

            for part in stream:

                text = part["message"]["content"]

                if text:

                    self.chunk.emit(
                        text
                    )

            elapsed = time.time() - start

            self.finished.emit(
                elapsed
            )

        except Exception as e:

            self.error.emit(
                str(e)
            )


# ============================================================
# KNOWLEDGE BASE DIALOG
# ============================================================

class KnowledgeDialog(QDialog):

    def __init__(
        self,
        knowledge_base,
        parent=None
    ):

        super().__init__(parent)

        self.knowledge_base = knowledge_base

        self.setWindowTitle(
            "Jayesh Knowledge Base"
        )

        self.resize(
            650,
            500
        )

        self.build_ui()

        self.refresh_list()

    # ========================================================
    # UI
    # ========================================================

    def build_ui(self):

        layout = QVBoxLayout(
            self
        )

        title = QLabel(
            "📚  KNOWLEDGE BASE"
        )

        title.setObjectName(
            "dialogTitle"
        )

        layout.addWidget(
            title
        )

        self.status_label = QLabel(
            "Local knowledge storage"
        )

        self.status_label.setObjectName(
            "dialogStatus"
        )

        layout.addWidget(
            self.status_label
        )

        self.file_list = QListWidget()

        layout.addWidget(
            self.file_list
        )

        button_layout = QHBoxLayout()

        add_button = QPushButton(
            "＋  Add Files"
        )

        add_button.clicked.connect(
            self.add_files
        )

        button_layout.addWidget(
            add_button
        )

        remove_button = QPushButton(
            "🗑  Remove"
        )

        remove_button.clicked.connect(
            self.remove_file
        )

        button_layout.addWidget(
            remove_button
        )

        refresh_button = QPushButton(
            "🔄  Refresh / Index"
        )

        refresh_button.clicked.connect(
            self.refresh_index
        )

        button_layout.addWidget(
            refresh_button
        )

        layout.addLayout(
            button_layout
        )

        close_buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Close
        )

        close_buttons.rejected.connect(
            self.reject
        )

        close_buttons.accepted.connect(
            self.accept
        )

        layout.addWidget(
            close_buttons
        )

        self.setStyleSheet("""
            QDialog {
                background: #111318;
                color: #e6e9ef;
            }

            QLabel {
                color: #e6e9ef;
            }

            #dialogTitle {
                font-size: 22px;
                font-weight: bold;
            }

            #dialogStatus {
                color: #6fdb8b;
                padding-bottom: 8px;
            }

            QListWidget {
                background: #181b22;
                color: #e8ebf0;
                border: 1px solid #2c313a;
                border-radius: 8px;
                padding: 8px;
            }

            QListWidget::item {
                padding: 9px;
            }

            QListWidget::item:selected {
                background: #343a46;
            }

            QPushButton {
                background: #22262e;
                color: #e8ebf0;
                border: 1px solid #353a45;
                border-radius: 7px;
                padding: 9px 14px;
            }

            QPushButton:hover {
                background: #303641;
            }
        """)

    # ========================================================
    # REFRESH LIST
    # ========================================================

    def refresh_list(self):

        self.file_list.clear()

        files = self.knowledge_base.list_files()

        for filename in files:

            self.file_list.addItem(
                filename
            )

        self.status_label.setText(
            f"📚 {len(files)} document(s) in local Knowledge Base"
        )

    # ========================================================
    # ADD FILES
    # ========================================================

    def add_files(self):

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Add Knowledge Files",
            "",
            "Supported Files (*.pdf *.txt *.docx *.xlsx *.csv)"
        )

        if not files:

            return

        destination = os.path.abspath(
            self.knowledge_base.knowledge_folder
        )

        os.makedirs(
            destination,
            exist_ok=True
        )

        copied = 0

        for source in files:

            try:

                filename = os.path.basename(
                    source
                )

                target = os.path.join(
                    destination,
                    filename
                )

                shutil.copy2(
                    source,
                    target
                )

                copied += 1

            except Exception as e:

                QMessageBox.warning(
                    self,
                    "Copy Error",
                    f"Could not copy:\n{source}\n\n{e}"
                )

        self.refresh_list()

        if copied:

            QMessageBox.information(
                self,
                "Files Added",
                f"{copied} file(s) added.\n\n"
                "Click 'Refresh / Index' to process them."
            )

    # ========================================================
    # REMOVE FILE
    # ========================================================

    def remove_file(self):

        item = self.file_list.currentItem()

        if item is None:

            QMessageBox.information(
                self,
                "Remove File",
                "Select a file first."
            )

            return

        filename = item.text()

        answer = QMessageBox.question(
            self,
            "Remove File",
            f"Remove '{filename}' from the Knowledge Base?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:

            return

        path = os.path.join(
            self.knowledge_base.knowledge_folder,
            filename
        )

        try:

            if os.path.exists(path):

                os.remove(path)

            self.knowledge_base.refresh()

            self.refresh_list()

        except Exception as e:

            QMessageBox.warning(
                self,
                "Remove Error",
                str(e)
            )

    # ========================================================
    # REFRESH INDEX
    # ========================================================

    def refresh_index(self):

        self.status_label.setText(
            "⏳ Refreshing Knowledge Base..."
        )

        QApplication.processEvents()

        try:

            start = time.time()

            self.knowledge_base.refresh()

            elapsed = time.time() - start

            self.refresh_list()

            self.status_label.setText(
                f"✓ Indexed {len(self.knowledge_base.documents)} "
                f"document(s) in {elapsed:.2f}s"
            )

        except Exception as e:

            self.status_label.setText(
                "Knowledge Base error"
            )

            QMessageBox.critical(
                self,
                "Knowledge Base Error",
                str(e)
            )


# ============================================================
# MAIN WINDOW
# ============================================================

class JayeshCore(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Jayesh Core Engine"
        )

        self.resize(
            1400,
            850
        )

        from core.orchestrator import Orchestrator

        self.engine = Orchestrator()

        self.worker = None

        # =====================================================
        # KNOWLEDGE BASE
        # =====================================================

        self.knowledge_base = KnowledgeBase()

        self.knowledge_worker = None

        self.knowledge_ready = False

        self.build_ui()

        self.load_models()

        self.update_selection_status()

        # Load KB in background
        self.start_knowledge_loading()

    # ========================================================
    # UI
    # ========================================================

    def build_ui(self):

        central = QWidget()

        self.setCentralWidget(
            central
        )

        main_layout = QHBoxLayout(
            central
        )

        main_layout.setContentsMargins(
            0,
            0,
            0,
            0
        )

        main_layout.setSpacing(
            0
        )

        # ====================================================
        # SIDEBAR
        # ====================================================

        sidebar = QFrame()

        sidebar.setFixedWidth(
            250
        )

        sidebar.setObjectName(
            "sidebar"
        )

        sidebar_layout = QVBoxLayout(
            sidebar
        )

        sidebar_layout.setContentsMargins(
            18,
            22,
            18,
            18
        )

        sidebar_layout.setSpacing(
            10
        )

        logo = QLabel(
            "JAYESH"
        )

        logo.setObjectName(
            "logo"
        )

        sidebar_layout.addWidget(
            logo
        )

        subtitle = QLabel(
            "CORE ENGINE"
        )

        subtitle.setObjectName(
            "subtitle"
        )

        sidebar_layout.addWidget(
            subtitle
        )

        sidebar_layout.addSpacing(
            25
        )

        agents_title = QLabel(
            "AGENTS"
        )

        agents_title.setObjectName(
            "sectionTitle"
        )

        sidebar_layout.addWidget(
            agents_title
        )

        # ====================================================
        # AGENT BUTTONS
        # ====================================================

        self.auto_button = QPushButton(
            "🤖  AUTO"
        )

        self.research_button = QPushButton(
            "🔬  Research"
        )

        self.writing_button = QPushButton(
            "✍  Writing"
        )

        self.coding_button = QPushButton(
            "💻  Coding"
        )

        self.qa_button = QPushButton(
            "📊  QA / Data"
        )

        self.agent_buttons = [
            self.auto_button,
            self.research_button,
            self.writing_button,
            self.coding_button,
            self.qa_button,
        ]

        for button in self.agent_buttons:

            button.setCheckable(
                True
            )

            button.setMinimumHeight(
                45
            )

            sidebar_layout.addWidget(
                button
            )

        self.auto_button.clicked.connect(
            lambda: self.select_agent("auto")
        )

        self.research_button.clicked.connect(
            lambda: self.select_agent("research")
        )

        self.writing_button.clicked.connect(
            lambda: self.select_agent("writing")
        )

        self.coding_button.clicked.connect(
            lambda: self.select_agent("coding")
        )

        self.qa_button.clicked.connect(
            lambda: self.select_agent("qa")
        )

        sidebar_layout.addSpacing(
            25
        )

        workspace_title = QLabel(
            "WORKSPACE"
        )

        workspace_title.setObjectName(
            "sectionTitle"
        )

        sidebar_layout.addWidget(
            workspace_title
        )

        # ====================================================
        # KNOWLEDGE BUTTON
        # ====================================================

        files_button = QPushButton(
            "📁  Knowledge Base"
        )

        files_button.setMinimumHeight(
            42
        )

        files_button.clicked.connect(
            self.open_knowledge_base
        )

        sidebar_layout.addWidget(
            files_button
        )

        settings_button = QPushButton(
            "⚙  Settings"
        )

        settings_button.setMinimumHeight(
            42
        )

        settings_button.clicked.connect(
            self.settings_message
        )

        sidebar_layout.addWidget(
            settings_button
        )

        sidebar_layout.addStretch()

        self.local_status = QLabel(
            "●  LOCAL / STARTING"
        )

        self.local_status.setObjectName(
            "localStatus"
        )

        sidebar_layout.addWidget(
            self.local_status
        )

        main_layout.addWidget(
            sidebar
        )

        # ====================================================
        # MAIN WORKSPACE
        # ====================================================

        workspace = QWidget()

        workspace.setObjectName(
            "workspace"
        )

        workspace_layout = QVBoxLayout(
            workspace
        )

        workspace_layout.setContentsMargins(
            35,
            30,
            35,
            30
        )

        workspace_layout.setSpacing(
            15
        )

        # ====================================================
        # HEADER
        # ====================================================

        header_layout = QHBoxLayout()

        header_title = QLabel(
            "AI WORKSPACE"
        )

        header_title.setObjectName(
            "headerTitle"
        )

        header_layout.addWidget(
            header_title
        )

        header_layout.addStretch()

        self.header_status = QLabel(
            "● LOCAL"
        )

        self.header_status.setObjectName(
            "headerStatus"
        )

        header_layout.addWidget(
            self.header_status
        )

        workspace_layout.addLayout(
            header_layout
        )

        # ====================================================
        # AGENT / MODEL
        # ====================================================

        selection_frame = QFrame()

        selection_frame.setObjectName(
            "selectionFrame"
        )

        selection_layout = QHBoxLayout(
            selection_frame
        )

        selection_layout.setContentsMargins(
            15,
            10,
            15,
            10
        )

        agent_label = QLabel(
            "Agent"
        )

        selection_layout.addWidget(
            agent_label
        )

        self.agent_combo = QComboBox()

        self.agent_combo.addItem(
            "AUTO",
            "auto"
        )

        self.agent_combo.addItem(
            "Research",
            "research"
        )

        self.agent_combo.addItem(
            "Writing",
            "writing"
        )

        self.agent_combo.addItem(
            "Coding",
            "coding"
        )

        self.agent_combo.addItem(
            "QA / Data",
            "qa"
        )

        selection_layout.addWidget(
            self.agent_combo
        )

        selection_layout.addSpacing(
            20
        )

        model_label = QLabel(
            "Model"
        )

        selection_layout.addWidget(
            model_label
        )

        self.model_combo = QComboBox()

        self.model_combo.addItem(
            "AUTO",
            "auto"
        )

        selection_layout.addWidget(
            self.model_combo
        )

        selection_layout.addStretch()

        # ====================================================
        # KNOWLEDGE CHECKBOX
        # ====================================================

        self.knowledge_checkbox = QCheckBox(
            "📚 Use Knowledge Base"
        )

        self.knowledge_checkbox.setObjectName(
            "knowledgeCheck"
        )

        self.knowledge_checkbox.setEnabled(
            False
        )

        self.knowledge_checkbox.setToolTip(
            "Search your local documents before answering."
        )

        selection_layout.addWidget(
            self.knowledge_checkbox
        )

        workspace_layout.addWidget(
            selection_frame
        )

        # ====================================================
        # TASK
        # ====================================================

        task_label = QLabel(
            "WHAT SHOULD JAYESH DO?"
        )

        task_label.setObjectName(
            "sectionTitle"
        )

        workspace_layout.addWidget(
            task_label
        )

        self.prompt_box = QTextEdit()

        self.prompt_box.setPlaceholderText(
            "Enter your task here..."
        )

        self.prompt_box.setMinimumHeight(
            140
        )

        workspace_layout.addWidget(
            self.prompt_box
        )

        # ====================================================
        # RUN
        # ====================================================

        self.run_button = QPushButton(
            "▶   RUN JAYESH"
        )

        self.run_button.setObjectName(
            "runButton"
        )

        self.run_button.setMinimumHeight(
            50
        )

        self.run_button.clicked.connect(
            self.run_task
        )

        workspace_layout.addWidget(
            self.run_button
        )

        # ====================================================
        # STATUS
        # ====================================================

        self.execution_label = QLabel(
            "Agent: AUTO    Model: AUTO    Status: READY"
        )

        self.execution_label.setObjectName(
            "executionStatus"
        )

        workspace_layout.addWidget(
            self.execution_label
        )

        # ====================================================
        # RESPONSE
        # ====================================================

        response_label = QLabel(
            "JAYESH RESPONSE"
        )

        response_label.setObjectName(
            "sectionTitle"
        )

        workspace_layout.addWidget(
            response_label
        )

        self.response_box = QTextEdit()

        self.response_box.setReadOnly(
            True
        )

        workspace_layout.addWidget(
            self.response_box
        )

        main_layout.addWidget(
            workspace
        )

        # ====================================================
        # EVENTS
        # ====================================================

        self.agent_combo.currentIndexChanged.connect(
            self.update_selection_status
        )

        self.model_combo.currentIndexChanged.connect(
            self.update_selection_status
        )

        # ====================================================
        # DARK THEME
        # ====================================================

        self.setStyleSheet("""

            QMainWindow {
                background: #111318;
            }

            QWidget {
                color: #e6e9ef;
            }

            #workspace {
                background: #111318;
            }

            #sidebar {
                background: #080a0e;
                border-right: 1px solid #292d35;
            }

            #logo {
                color: #ffffff;
                font-size: 27px;
                font-weight: bold;
            }

            #subtitle {
                color: #727985;
                font-size: 12px;
                letter-spacing: 2px;
            }

            #sectionTitle {
                color: #858c98;
                font-size: 11px;
                font-weight: bold;
                padding-top: 5px;
                padding-bottom: 5px;
            }

            #sidebar #sectionTitle {
                color: #626975;
            }

            QPushButton {
                border: none;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 14px;
            }

            #sidebar QPushButton {
                background: transparent;
                color: #b9bec8;
                text-align: left;
            }

            #sidebar QPushButton:hover {
                background: #191d25;
                color: #ffffff;
            }

            #sidebar QPushButton:checked {
                background: #252a34;
                color: #ffffff;
                font-weight: bold;
            }

            #localStatus {
                color: #6fdb8b;
                font-weight: bold;
                padding: 8px;
            }

            #headerTitle {
                color: #f0f2f5;
                font-size: 25px;
                font-weight: bold;
            }

            #headerStatus {
                color: #6fdb8b;
                font-weight: bold;
            }

            #selectionFrame {
                background: #181b22;
                border: 1px solid #2b3039;
                border-radius: 10px;
            }

            #selectionFrame QLabel {
                color: #aeb4bf;
            }

            QComboBox {
                background: #22262e;
                color: #f0f2f5;
                border: 1px solid #353a45;
                border-radius: 7px;
                padding: 8px 12px;
                min-width: 160px;
            }

            QComboBox:hover {
                border: 1px solid #555c68;
            }

            QComboBox QAbstractItemView {
                background: #20242c;
                color: #f0f2f5;
                selection-background-color: #343a46;
                selection-color: white;
                border: 1px solid #3a404b;
            }

            QCheckBox {
                color: #cbd0d9;
                spacing: 8px;
            }

            QCheckBox:disabled {
                color: #5e6470;
            }

            QTextEdit {
                background: #181b22;
                color: #e8ebf0;
                border: 1px solid #2c313a;
                border-radius: 10px;
                padding: 12px;
                font-size: 14px;
                selection-background-color: #3b4350;
            }

            QTextEdit:focus {
                border: 1px solid #4a5260;
            }

            #runButton {
                background: #e8eaed;
                color: #111318;
                text-align: center;
                font-weight: bold;
                font-size: 15px;
                border-radius: 9px;
            }

            #runButton:hover {
                background: #ffffff;
            }

            #runButton:disabled {
                background: #4a4f58;
                color: #aeb3bb;
            }

            #executionStatus {
                background: #181b22;
                color: #aeb4bf;
                border: 1px solid #2c313a;
                border-radius: 8px;
                padding: 10px;
                font-weight: bold;
            }

        """)

    # ========================================================
    # MODELS
    # ========================================================

    def load_models(self):

        self.model_combo.addItem(
            "Gemma 3 4B",
            "gemma3:4b"
        )

        self.model_combo.addItem(
            "Gemma 4 Latest",
            "gemma4:latest"
        )

        self.model_combo.addItem(
            "Qwen 3 4B",
            "qwen3:4b"
        )

    # ========================================================
    # KNOWLEDGE LOADING
    # ========================================================

    def start_knowledge_loading(self):

        self.local_status.setText(
            "●  LOCAL / INDEXING"
        )

        self.knowledge_worker = KnowledgeWorker(
            self.knowledge_base
        )

        self.knowledge_worker.loaded.connect(
            self.knowledge_loaded
        )

        self.knowledge_worker.error.connect(
            self.knowledge_error
        )

        self.knowledge_worker.start()

    # ========================================================
    # KNOWLEDGE LOADED
    # ========================================================

    def knowledge_loaded(
        self,
        count,
        elapsed
    ):

        self.knowledge_ready = True

        self.knowledge_checkbox.setEnabled(
            True
        )

        self.local_status.setText(
            "●  LOCAL / READY"
        )

        self.header_status.setText(
            "● LOCAL"
        )

        self.execution_label.setText(
            f"Agent: AUTO    "
            f"Model: AUTO    "
            f"Status: READY • KB {count} files"
        )

    # ========================================================
    # KNOWLEDGE ERROR
    # ========================================================

    def knowledge_error(
        self,
        message
    ):

        self.knowledge_ready = False

        self.knowledge_checkbox.setEnabled(
            False
        )

        self.local_status.setText(
            "●  LOCAL / KB ERROR"
        )

        self.execution_label.setText(
            "Knowledge Base error"
        )

        print(
            "[KNOWLEDGE ERROR]",
            message
        )

    # ========================================================
    # OPEN KNOWLEDGE BASE
    # ========================================================

    def open_knowledge_base(self):

        dialog = KnowledgeDialog(
            self.knowledge_base,
            self
        )

        dialog.exec()

        # Refresh after dialog closes
        self.start_knowledge_loading()

    # ========================================================
    # AGENT SELECTION
    # ========================================================

    def select_agent(
        self,
        agent
    ):

        agent_index = {
            "auto": 0,
            "research": 1,
            "writing": 2,
            "coding": 3,
            "qa": 4
        }

        self.agent_combo.setCurrentIndex(
            agent_index[agent]
        )

        for button in self.agent_buttons:

            button.setChecked(
                False
            )

        button_map = {
            "auto": self.auto_button,
            "research": self.research_button,
            "writing": self.writing_button,
            "coding": self.coding_button,
            "qa": self.qa_button
        }

        button_map[agent].setChecked(
            True
        )

    # ========================================================
    # STATUS
    # ========================================================

    def update_selection_status(self):

        agent = self.agent_combo.currentData()

        model = self.model_combo.currentData()

        agent_names = {
            "auto": "AUTO",
            "research": "RESEARCH",
            "writing": "WRITING",
            "coding": "CODING",
            "qa": "QA / DATA"
        }

        model_names = {
            "auto": "AUTO",
            "gemma3:4b": "Gemma 3 4B",
            "gemma4:latest": "Gemma 4 Latest",
            "qwen3:4b": "Qwen 3 4B"
        }

        self.execution_label.setText(
            f"Agent: {agent_names.get(agent, agent)}    "
            f"Model: {model_names.get(model, model)}    "
            f"Status: READY"
        )

        self.select_agent(
            agent
        )

    # ========================================================
    # RUN TASK
    # ========================================================

    def run_task(self):

        task = self.prompt_box.toPlainText().strip()

        if not task:

            self.execution_label.setText(
                "Agent: —    Model: —    "
                "Status: ENTER A TASK"
            )

            return

        agent = self.agent_combo.currentData()

        model = self.model_combo.currentData()

        use_knowledge = (
            self.knowledge_checkbox.isChecked()
            and self.knowledge_ready
        )

        self.response_box.clear()

        self.run_button.setEnabled(
            False
        )

        self.local_status.setText(
            "●  LOCAL / RUNNING"
        )

        self.header_status.setText(
            "● RUNNING"
        )

        if use_knowledge:

            self.execution_label.setText(
                "Agent: ANALYZING    "
                "Model: SELECTING    "
                "Status: SEARCHING KNOWLEDGE..."
            )

        else:

            self.execution_label.setText(
                "Agent: ANALYZING    "
                "Model: SELECTING    "
                "Status: STARTING..."
            )

        self.worker = AIWorker(
            self.engine,
            task,
            agent,
            model,
            self.knowledge_base,
            use_knowledge
        )

        self.worker.started.connect(
            self.worker_started
        )

        self.worker.chunk.connect(
            self.receive_chunk
        )

        self.worker.finished.connect(
            self.worker_finished
        )

        self.worker.error.connect(
            self.worker_error
        )

        self.worker.start()

    # ========================================================
    # STARTED
    # ========================================================

    def worker_started(
        self,
        agent,
        model
    ):

        model_names = {
            "gemma3:4b": "Gemma 3 4B",
            "gemma4:latest": "Gemma 4 Latest",
            "qwen3:4b": "Qwen 3 4B"
        }

        display_model = model_names.get(
            model,
            model
        )

        kb_text = ""

        if self.knowledge_checkbox.isChecked():

            kb_text = " • KB ON"

        self.execution_label.setText(
            f"Agent: {agent.upper()}    "
            f"Model: {display_model}    "
            f"Status: GENERATING..."
            f"{kb_text}"
        )

    # ========================================================
    # STREAMING RESPONSE
    # ========================================================

    def receive_chunk(
        self,
        text
    ):

        self.response_box.moveCursor(
            self.response_box.textCursor().MoveOperation.End
        )

        self.response_box.insertPlainText(
            text
        )

        self.response_box.ensureCursorVisible()

    # ========================================================
    # FINISHED
    # ========================================================

    def worker_finished(
        self,
        elapsed
    ):

        current = self.execution_label.text()

        current = current.replace(
            "GENERATING...",
            f"READY • {elapsed:.2f}s"
        )

        self.execution_label.setText(
            current
        )

        self.local_status.setText(
            "●  LOCAL / READY"
        )

        self.header_status.setText(
            "● LOCAL"
        )

        self.run_button.setEnabled(
            True
        )

    # ========================================================
    # ERROR
    # ========================================================

    def worker_error(
        self,
        message
    ):

        self.execution_label.setText(
            "Agent: —    Model: —    "
            "Status: ERROR"
        )

        self.local_status.setText(
            "●  LOCAL / ERROR"
        )

        self.header_status.setText(
            "● ERROR"
        )

        self.response_box.setPlainText(
            "An error occurred:\n\n"
            + message
        )

        self.run_button.setEnabled(
            True
        )

    # ========================================================
    # SETTINGS
    # ========================================================

    def settings_message(self):

        self.execution_label.setText(
            "Settings: coming in the next stage."
        )


# ============================================================
# START APPLICATION
# ============================================================

def main():

    app = QApplication(
        sys.argv
    )

    window = JayeshCore()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":

    main()