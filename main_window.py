import pandas as pd
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QPushButton, QLabel, QFileDialog, QTabWidget, 
                               QComboBox, QMessageBox, QTextEdit, QSplitter,
                               QHeaderView, QTableWidgetItem, QTableWidget,
                               QMdiArea, QMdiSubWindow, QColorDialog, QFormLayout, 
                               QGroupBox, QFrame, QListWidget, QTreeWidgetItem, 
                               QInputDialog, QLineEdit, QSizePolicy)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QAction, QColor

from core.data_manager import DataManager
from core.project_manager import ProjectManager
from ui.widgets import DataTable
from ui.dashboard_card import ChartCard
from ui.drag_widgets import DraggableTree, DroppableInput
from ui.ml_tab import MLTab

class MainWindow(QMainWindow):
    def __init__(self, project_name=None):
        super().__init__()
        self.current_project = None
        self.setWindowTitle("Pro Data Studio - Home")
        self.resize(1400, 900)
        
        self.data_manager = DataManager()
        self.pm = ProjectManager()
        
        # PERSISTENT HISTORY STORAGE
        self.console_history = [] 
        
        # Menu Bar
        self.act_save = self.menuBar().addMenu("File").addAction("Save Project")
        self.act_save.setShortcut("Ctrl+S")
        self.act_save.triggered.connect(self.save_current_project)
        self.act_save.setEnabled(False)

        # Main Layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        self.layout = QVBoxLayout(main_widget)
        
        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)
        
        # Initialize Tabs
        self.init_hub_tab()      # 0
        self.init_upload_tab()   # 1
        self.init_process_tab()  # 2
        self.init_sql_tab()      # 3
        self.init_viz_tab()      # 4
        self.init_ml_tab()       # 5

        self.set_tabs_enabled(False)
        self.status_label = QLabel("Welcome.")
        self.statusBar().addWidget(self.status_label)

    def init_ml_tab(self):
        self.ml_tab = MLTab(self.data_manager)
        self.tabs.addTab(self.ml_tab, "5. Machine Learning")

    # --- TAB 0: HUB ---
    def init_hub_tab(self):
        tab = QWidget()
        layout = QHBoxLayout(tab)
        
        left = QFrame()
        left.setStyleSheet("background-color: #2b2b2b; border-radius: 8px;")
        l_layout = QVBoxLayout(left)
        l_layout.addWidget(QLabel("<b>Your Projects</b>"))
        
        self.project_list = QListWidget()
        self.project_list.itemDoubleClicked.connect(self.load_selected_project)
        l_layout.addWidget(self.project_list)
        
        btn_refresh = QPushButton("🔄 Refresh")
        btn_refresh.clicked.connect(self.refresh_project_list)
        l_layout.addWidget(btn_refresh)
        
        right = QWidget()
        r_layout = QVBoxLayout(right)
        r_layout.setAlignment(Qt.AlignCenter)
        
        btn_new = QPushButton("✨ Create New Project")
        btn_new.setFixedSize(200, 50)
        btn_new.setStyleSheet("background-color: #27ae60; font-weight: bold;")
        btn_new.clicked.connect(self.create_new_project)
        
        btn_load = QPushButton("📂 Open Selected")
        btn_load.setFixedSize(200, 50)
        btn_load.setStyleSheet("background-color: #2980b9; font-weight: bold;")
        btn_load.clicked.connect(self.load_selected_project)
        
        btn_del = QPushButton("🗑 Delete Selected")
        btn_del.setFixedSize(200, 40)
        btn_del.setStyleSheet("background-color: #c0392b;")
        btn_del.clicked.connect(self.delete_project)
        
        r_layout.addWidget(btn_new)
        r_layout.addSpacing(10)
        r_layout.addWidget(btn_load)
        r_layout.addSpacing(20)
        r_layout.addWidget(btn_del)
        
        layout.addWidget(left, stretch=1)
        layout.addWidget(right, stretch=2)
        self.tabs.addTab(tab, "🏠 Project Hub")
        self.refresh_project_list()

    # --- TAB 1: DATA SOURCES ---
    def init_upload_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        splitter = QSplitter(Qt.Horizontal)
        
        left = QWidget()
        l_layout = QVBoxLayout(left)
        self.btn_load = QPushButton("📂 Add Data File")
        self.btn_load.clicked.connect(self.load_file)
        self.file_list = QListWidget()
        self.file_list.itemClicked.connect(self.on_file_selected)
        l_layout.addWidget(QLabel("<b>Project Files:</b>"))
        l_layout.addWidget(self.btn_load)
        l_layout.addWidget(self.file_list)
        
        right = QWidget()
        r_layout = QVBoxLayout(right)
        self.lbl_preview_title = QLabel("Select a file")
        
        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(7)
        self.stats_table.setHorizontalHeaderLabels(["Column", "Count", "Mean", "Median", "Std", "Min", "Max"])
        self.stats_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.stats_table.setMaximumHeight(150)
        
        self.preview_table = DataTable()
        r_layout.addWidget(self.lbl_preview_title)
        r_layout.addWidget(QLabel("<b>Descriptive Statistics (Numerical):</b>"))
        r_layout.addWidget(self.stats_table)
        r_layout.addWidget(QLabel("<b>Data Preview:</b>"))
        r_layout.addWidget(self.preview_table)
        
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([250, 950])
        layout.addWidget(splitter)
        self.tabs.addTab(tab, "1. Data Sources")

    # --- TAB 2: PREPROCESSING ---
    def init_process_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Top Bar
        top_bar_frame = QFrame()
        top_bar_frame.setStyleSheet("background-color: #333; border-radius: 5px;")
        top_bar = QHBoxLayout(top_bar_frame)
        self.cb_clean_target = QComboBox()
        self.cb_clean_target.setMinimumWidth(150)
        self.cb_clean_target.currentIndexChanged.connect(self.refresh_clean_tab)
        self.cb_duplicates = QComboBox()
        self.cb_duplicates.addItems(["Keep Duplicates", "Remove Duplicates"])
        self.cb_missing = QComboBox()
        self.cb_missing.addItems(["Do Nothing", "Drop Rows with NaN", "Fill Mean", "Fill Median"])
        btn_apply = QPushButton("⚡ Auto-Clean")
        btn_apply.setStyleSheet("background-color: #27ae60; font-weight: bold;")
        btn_apply.clicked.connect(self.apply_cleaning)
        top_bar.addWidget(QLabel("Target Dataset:"))
        top_bar.addWidget(self.cb_clean_target)
        top_bar.addSpacing(20)
        top_bar.addWidget(QLabel("Duplicates:"))
        top_bar.addWidget(self.cb_duplicates)
        top_bar.addWidget(QLabel("Missing:"))
        top_bar.addWidget(self.cb_missing)
        top_bar.addWidget(btn_apply)
        top_bar.addStretch()
        layout.addWidget(top_bar_frame)

        # Middle
        middle_splitter = QSplitter(Qt.Horizontal)
        grp_py = QGroupBox("Python Compiler")
        p_layout = QVBoxLayout()
        self.code_edit = QTextEdit()
        self.code_edit.setPlaceholderText("# df is selected dataset.\n# Type code and click Run.\ndf.head()")
        self.code_edit.setFont(QFont("Consolas", 10))
        btn_run_code = QPushButton("▶ Run Code")
        btn_run_code.setStyleSheet("background-color: #e67e22; font-weight: bold;")
        btn_run_code.clicked.connect(self.run_custom_code)
        
        btn_clear_console = QPushButton("🗑 Clear Console")
        btn_clear_console.clicked.connect(self.clear_console)
        
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(btn_run_code)
        btn_layout.addWidget(btn_clear_console)
        
        p_layout.addWidget(self.code_edit)
        p_layout.addLayout(btn_layout)
        grp_py.setLayout(p_layout)

        grp_out = QGroupBox("Output Console (History)")
        o_layout = QVBoxLayout()
        self.output_edit = QTextEdit()
        self.output_edit.setReadOnly(True)
        self.output_edit.setAcceptRichText(True)
        self.output_edit.setStyleSheet("""
            QTextEdit { background-color: #1e1e1e; color: #e0e0e0; font-family: Consolas; font-size: 11px; }
            table { border-collapse: collapse; width: 100%; margin-top: 10px; border: 1px solid #888; }
            th { background-color: #333; color: white; padding: 6px; border: 1px solid #888; font-weight: bold; }
            td { padding: 6px; border: 1px solid #888; color: #ddd; }
        """)
        o_layout.addWidget(self.output_edit)
        grp_out.setLayout(o_layout)
        middle_splitter.addWidget(grp_py)
        middle_splitter.addWidget(grp_out)
        layout.addWidget(middle_splitter, stretch=1)
        
        self.lbl_clean_stats = QLabel("Rows: - | Cols: -")
        self.clean_table = DataTable()
        layout.addWidget(QLabel("<b>Dataset Preview:</b>"))
        layout.addWidget(self.lbl_clean_stats)
        layout.addWidget(self.clean_table, stretch=1)
        self.tabs.addTab(tab, "2. Preprocessing")

    # --- TAB 3: SQL ---
    def init_sql_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        toolbar = QHBoxLayout()
        btn_run = QPushButton("▶ Run Query")
        btn_run.clicked.connect(self.run_sql)
        self.lbl_tables = QLabel("Tables: None")
        toolbar.addWidget(btn_run)
        toolbar.addWidget(self.lbl_tables)
        toolbar.addStretch()
        self.sql_input = QTextEdit()
        self.sql_input.setPlaceholderText("SELECT * FROM table_name")
        self.sql_input.setFont(QFont("Consolas", 11))
        self.sql_table = DataTable()
        layout.addLayout(toolbar)
        layout.addWidget(self.sql_input, stretch=1)
        layout.addWidget(self.sql_table, stretch=2)
        self.tabs.addTab(tab, "3. SQL")

    # --- TAB 4: VIZ ---
    def init_viz_tab(self):
        tab = QWidget()
        layout = QHBoxLayout(tab)
        left = QFrame()
        left.setFixedWidth(320)
        left.setStyleSheet("background-color: #333;")
        l_layout = QVBoxLayout(left)
        self.col_tree = DraggableTree()
        l_layout.addWidget(QLabel("<b>Columns:</b>"))
        l_layout.addWidget(self.col_tree)
        
        grp = QGroupBox("Chart Config")
        form = QFormLayout()
        self.viz_type = QComboBox()
        self.viz_type.addItems(["Bar", "Line", "Scatter", "Histogram", "Pie", "Box Plot", "Area", "Heatmap (Density)"])
        self.inp_x = DroppableInput("Drag X Here")
        self.inp_y = DroppableInput("Drag Y Here")
        form.addRow("Type:", self.viz_type)
        form.addRow("X:", self.inp_x)
        form.addRow("Y:", self.inp_y)
        grp.setLayout(form)
        
        grp_filt = QGroupBox("Active Filters")
        f_layout = QVBoxLayout()
        self.list_filters = QListWidget()
        self.list_filters.setMaximumHeight(80)
        f_controls = QHBoxLayout()
        self.inp_filter_col = DroppableInput("Drag Col")
        self.cb_filter_op = QComboBox()
        self.cb_filter_op.addItems(["=", ">", "<", "Top N"])
        self.inp_filter_val = QLineEdit()
        self.inp_filter_val.setPlaceholderText("Val")
        self.inp_filter_val.setFixedWidth(50)
        btn_add_filt = QPushButton("+")
        btn_add_filt.clicked.connect(self.add_filter_to_list)
        btn_del_filt = QPushButton("-")
        btn_del_filt.clicked.connect(self.remove_filter_from_list)
        f_controls.addWidget(self.inp_filter_col)
        f_controls.addWidget(self.cb_filter_op)
        f_controls.addWidget(self.inp_filter_val)
        f_controls.addWidget(btn_add_filt)
        f_controls.addWidget(btn_del_filt)
        f_layout.addWidget(self.list_filters)
        f_layout.addLayout(f_controls)
        grp_filt.setLayout(f_layout)
        
        self.btn_add_viz = QPushButton("➕ Create Chart")
        self.btn_add_viz.setStyleSheet("background-color: #27ae60; font-weight: bold;")
        self.btn_add_viz.clicked.connect(self.add_chart)
        
        l_layout.addWidget(grp)
        l_layout.addWidget(grp_filt)
        l_layout.addWidget(self.btn_add_viz)
        
        self.mdi_area = QMdiArea()
        self.mdi_area.setBackground(QColor("#1e1e1e"))
        self.mdi_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.mdi_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        layout.addWidget(left)
        layout.addWidget(self.mdi_area)
        self.tabs.addTab(tab, "4. Dashboard")

    # --- LOGIC ---
    def refresh_project_list(self):
        self.project_list.clear()
        self.project_list.addItems(self.pm.list_projects())

    def create_new_project(self):
        name, ok = QInputDialog.getText(self, "New", "Name:")
        if ok and name:
            if self.pm.create_project(name)[0]:
                self.refresh_project_list()
                self.activate_project(name)

    def load_selected_project(self):
        item = self.project_list.currentItem()
        if item:
            self.activate_project(item.text())

    def delete_project(self):
        item = self.project_list.currentItem()
        if item and QMessageBox.question(self, "Delete", "Sure?", QMessageBox.Yes|QMessageBox.No) == QMessageBox.Yes:
            self.pm.delete_project(item.text())
            self.refresh_project_list()

    def set_tabs_enabled(self, enabled):
        for i in range(1, self.tabs.count()):
            self.tabs.setTabEnabled(i, enabled)

    def load_file(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Open", "", "*.csv *.xlsx")
        for path in paths:
            success, name = self.data_manager.load_data(path)
            if success:
                self.file_list.addItem(name)
                self.cb_clean_target.addItem(name)
        self.update_tables_list()
        self.refresh_tree_view()

    def on_file_selected(self, item):
        name = item.text()
        self.lbl_preview_title.setText(f"Dataset: {name}")
        self.preview_table.update_data(self.data_manager.get_dataset(name))
        self.update_stats_table(name)

    def update_stats_table(self, name):
        stats = self.data_manager.get_detailed_stats(name)
        self.stats_table.setRowCount(0)
        if stats is not None:
            self.stats_table.setRowCount(len(stats))
            for i, (col, row) in enumerate(stats.iterrows()):
                self.stats_table.setItem(i, 0, QTableWidgetItem(col))
                self.stats_table.setItem(i, 1, QTableWidgetItem(f"{row.get('count', 0):.0f}"))
                self.stats_table.setItem(i, 2, QTableWidgetItem(f"{row.get('mean', 0):.2f}"))
                self.stats_table.setItem(i, 3, QTableWidgetItem(f"{row.get('median', 0):.2f}"))
                self.stats_table.setItem(i, 4, QTableWidgetItem(f"{row.get('std', 0):.2f}"))
                self.stats_table.setItem(i, 5, QTableWidgetItem(f"{row.get('min', 0):.2f}"))
                self.stats_table.setItem(i, 6, QTableWidgetItem(f"{row.get('max', 0):.2f}"))

    def update_tables_list(self):
        self.lbl_tables.setText(f"Tables: {', '.join(self.data_manager.get_all_tables())}")

    def refresh_tree_view(self):
        self.col_tree.clear()
        for t in self.data_manager.get_all_tables():
            p = QTreeWidgetItem([t])
            for c in self.data_manager.get_dataset(t).columns:
                QTreeWidgetItem(p, [c])
            self.col_tree.addTopLevelItem(p)
        self.col_tree.expandAll()

    def refresh_clean_tab(self):
        df = self.data_manager.get_dataset(self.cb_clean_target.currentText())
        self.clean_table.update_data(df)
        if df is not None:
            self.lbl_clean_stats.setText(f"Rows: {df.shape[0]} | Cols: {df.shape[1]}")

    def apply_cleaning(self):
        target = self.cb_clean_target.currentText()
        if not target: return
        dup = "Remove" in self.cb_duplicates.currentText()
        miss = self.cb_missing.currentText()
        method = 'drop' if 'Drop' in miss else 'mean' if 'Mean' in miss else 'median' if 'Median' in miss else None
        self.data_manager.clean_specific_dataset(target, dup, method)
        self.refresh_clean_tab()
        self.on_file_selected(self.file_list.currentItem())
        self.update_console_history(f"> Auto-Clean applied to {target}")

    def run_custom_code(self):
        t = self.cb_clean_target.currentText()
        c = self.code_edit.toPlainText()
        if not t or not c: return
        self.update_console_history(f">>> {c}")
        s, m, results = self.data_manager.execute_custom_code(t, c)
        for res in results:
            if "<table" in res:
                res = res.replace('<table border="1" class="dataframe">', 
                                  '<table border="1" style="border-collapse: collapse; border: 1px solid white; width: 100%;">')
                res = res.replace('<th>', '<th style="border: 1px solid white; padding: 5px; background-color: #333;">')
                res = res.replace('<td>', '<td style="border: 1px solid white; padding: 5px;">')
            self.update_console_history(res)
        self.update_console_history("-" * 40)
        if s: 
            self.refresh_clean_tab()
            self.on_file_selected(self.file_list.currentItem())

    def update_console_history(self, html_content):
        if not html_content.strip().startswith("<"):
            html_content = f"<pre>{html_content}</pre>"
        self.console_history.append(html_content)
        full_html = "".join(self.console_history)
        self.output_edit.setHtml(full_html)
        sb = self.output_edit.verticalScrollBar()
        sb.setValue(sb.maximum())

    def clear_console(self):
        self.console_history = []
        self.output_edit.clear()

    def run_sql(self):
        c = self.sql_input.textCursor()
        q = str(c.selectedText()).strip()
        if not q: q = str(self.sql_input.toPlainText()).strip()
        if not q: return
        q = q.replace('\u2029', '\n')
        r, e = self.data_manager.run_sql_query(q)
        if e:
            QMessageBox.critical(self, "Error", e)
        else:
            self.sql_table.update_data(r)
            self.statusBar().showMessage(f"SQL: {len(r)} rows")

    def add_filter_to_list(self):
        c = self.inp_filter_col.text()
        o = self.cb_filter_op.currentText()
        v = self.inp_filter_val.text()
        if c and v:
            self.list_filters.addItem(f"{c} | {o} | {v}")
            self.inp_filter_col.clear()
            self.inp_filter_val.clear()

    def remove_filter_from_list(self):
        for i in self.list_filters.selectedItems():
            self.list_filters.takeItem(self.list_filters.row(i))

    def add_chart(self):
        self._create_chart_internal()

    def _create_chart_internal(self):
        raw_x, raw_y = self.inp_x.text(), self.inp_y.text()
        ptype = self.viz_type.currentText()
        if not raw_x and ptype not in ["Histogram", "Box Plot"]:
            QMessageBox.warning(self, "Error", "X Axis required.")
            return
        try:
            def parse(txt):
                if '.' not in txt: return None, None
                parts = txt.split('.')
                return parts[0], '.'.join(parts[1:])
            t_x, c_x = parse(raw_x)
            t_y, c_y = parse(raw_y)
            target = t_x if t_x else t_y
            if not target: return
            df = self.data_manager.get_dataset(target)
            plot_df = df.copy()
            for i in range(self.list_filters.count()):
                item_txt = self.list_filters.item(i).text()
                f_col_raw, op, val = item_txt.split(" | ")
                t_f, c_f = parse(f_col_raw)
                if c_f in plot_df.columns:
                    try:
                        if op == "Top N": plot_df = plot_df.nlargest(int(val), c_f)
                        elif op == "=":
                            if str(val).isnumeric(): plot_df = plot_df[plot_df[c_f] == float(val)]
                            else: plot_df = plot_df[plot_df[c_f].astype(str) == val]
                        elif op == ">": plot_df = plot_df[plot_df[c_f] > float(val)]
                        elif op == "<": plot_df = plot_df[plot_df[c_f] < float(val)]
                    except: pass
            title = f"{ptype}: {c_x}" + (f" vs {c_y}" if c_y else "")
            card = ChartCard(title=title)
            card.sig_deleted.connect(self.save_current_project)
            card.render_plot(plot_df, c_x, c_y, ptype, "#3498db")
            filters = [self.list_filters.item(i).text() for i in range(self.list_filters.count())]
            card.config = {"x_raw": raw_x, "y_raw": raw_y, "type": ptype, "color": "#3498db", "filters": filters}
            sub = QMdiSubWindow()
            sub.setWidget(card)
            sub.setWindowTitle(title)
            sub.resize(500, 400)
            self.mdi_area.addSubWindow(sub)
            sub.show()
            self.inp_x.clear()
            self.inp_y.clear()
        except Exception as e:
            QMessageBox.critical(self, "Plot Error", str(e))

    def restore_chart(self, cfg):
        self.inp_x.setText(cfg.get('x_raw', ''))
        self.inp_y.setText(cfg.get('y_raw', ''))
        self.viz_type.setCurrentText(cfg.get('type', 'Bar'))
        self.list_filters.clear()
        for f in cfg.get('filters', []):
            self.list_filters.addItem(f)
        self._create_chart_internal()

    def pick_color(self):
        c = QColorDialog.getColor()
        if c.isValid():
            self.selected_color = c.name()
            self.btn_color.setStyleSheet(f"background-color: {c.name()}")

    def activate_project(self, name):
        self.current_project = name
        self.setWindowTitle(f"Pro Data Studio - {name}")
        self.status_label.setText(f"Loading Project: {name}...")
        
        self.data_manager.clear_all()
        self.file_list.clear()
        self.cb_clean_target.clear()
        self.col_tree.clear()
        self.sql_input.clear()
        self.output_edit.clear()
        self.list_filters.clear()
        self.stats_table.setRowCount(0)
        self.lbl_preview_title.setText("Select a file")
        self.preview_table.clear()
        self.lbl_clean_stats.setText("Rows: - | Cols: -")
        self.clean_table.clear()
        self.mdi_area.closeAllSubWindows()
        
        self.console_history = [] 
        self.ml_tab.ml_engine.models = {}
        self.ml_tab.ml_engine.label_encoders = {}
        self.ml_tab.refresh_models_list()
        
        data, meta, ml_state = self.pm.load_project(name)
        
        if data:
            if isinstance(data, dict): self.data_manager.set_all_data_state(data)
            elif isinstance(data, pd.DataFrame): self.data_manager.set_all_data_state({"uploaded_file": data})
            for t in self.data_manager.get_all_tables():
                self.file_list.addItem(t)
                self.cb_clean_target.addItem(t)
        
        if ml_state:
            self.ml_tab.ml_engine.models = ml_state.get('models', {})
            self.ml_tab.ml_engine.label_encoders = ml_state.get('encoders', {})
            self.ml_tab.refresh_models_list()
        
        if meta:
            self.sql_input.setPlainText(meta.get('sql_query', ''))
            for c in meta.get('charts', []):
                try: self.restore_chart(c)
                except: pass
        
        self.update_tables_list()
        self.refresh_tree_view()
        self.ml_tab.refresh_datasets()
        
        self.set_tabs_enabled(True)
        self.tabs.setCurrentIndex(1)
        self.act_save.setEnabled(True)
        self.status_label.setText(f"Project '{name}' Loaded Successfully.")

    def save_current_project(self):
        if self.current_project:
            charts = []
            for sub in self.mdi_area.subWindowList():
                widget = sub.widget()
                if isinstance(widget, ChartCard) and hasattr(widget, 'config') and widget.isVisible():
                    charts.append(widget.config)
            models = self.ml_tab.ml_engine.models
            encoders = self.ml_tab.ml_engine.label_encoders
            self.pm.save_project(self.current_project, self.data_manager.get_all_data_state(), 
                                 self.sql_input.toPlainText(), charts, models, encoders)
            self.status_label.setText("Project Saved.")

    def closeEvent(self, event):
        self.save_current_project()
        event.accept()