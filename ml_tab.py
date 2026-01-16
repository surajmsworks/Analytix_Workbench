from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QPushButton, QComboBox, QListWidget, QListWidgetItem,
                               QGroupBox, QTextEdit, QProgressBar, QLineEdit, QSplitter, 
                               QFormLayout, QTabWidget, QScrollArea, QMenu, QInputDialog, QMessageBox)
from PySide6.QtCore import Qt, QThread, Signal
from core.ml_engine import MLEngine

class TrainingWorker(QThread):
    finished = Signal(bool, str)
    def __init__(self, engine, df, name, target, features, algo):
        super().__init__()
        self.engine = engine; self.df = df; self.name = name
        self.target = target; self.features = features; self.algo = algo
    def run(self):
        success, msg = self.engine.train_model(self.df, self.name, self.target, self.features, self.algo)
        self.finished.emit(success, msg)

class MLTab(QWidget):
    def __init__(self, data_manager):
        super().__init__()
        self.data_manager = data_manager
        self.ml_engine = MLEngine()
        self.select_all_state = False 
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        self.sub_tabs = QTabWidget()
        
        self.tab_train = QWidget()
        self.init_train_ui(self.tab_train)
        
        self.tab_predict = QWidget()
        self.init_predict_ui(self.tab_predict)
        
        self.sub_tabs.addTab(self.tab_train, "1. Train Model")
        self.sub_tabs.addTab(self.tab_predict, "2. Predict (Use Model)")
        main_layout.addWidget(self.sub_tabs)

    # --- TRAIN UI ---
    def init_train_ui(self, tab):
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(5, 5, 5, 5)
        config_layout = QHBoxLayout()
        
        grp_data = QGroupBox("1. Data Setup")
        form = QFormLayout()
        self.cb_dataset = QComboBox()
        self.cb_dataset.currentIndexChanged.connect(self.load_columns)
        self.cb_target = QComboBox()
        btn_refresh = QPushButton("🔄 Refresh Data")
        btn_refresh.clicked.connect(self.refresh_datasets)
        form.addRow("Dataset:", self.cb_dataset)
        form.addRow("Target (Y):", self.cb_target)
        form.addRow(btn_refresh)
        grp_data.setLayout(form)
        
        grp_feat = QGroupBox("2. Features (X)")
        feat_layout = QVBoxLayout()
        self.list_features = QListWidget()
        self.btn_toggle = QPushButton("Select All")
        self.btn_toggle.clicked.connect(self.toggle_features)
        feat_layout.addWidget(self.list_features)
        feat_layout.addWidget(self.btn_toggle)
        grp_feat.setLayout(feat_layout)
        
        grp_mod = QGroupBox("3. Model Config")
        mod_form = QFormLayout()
        self.inp_name = QLineEdit()
        self.inp_name.setPlaceholderText("Model Name")
        self.cb_algo = QComboBox()
        self.cb_algo.addItems(["Random Forest (Auto)", "Linear Model", "Decision Tree", "Gradient Boosting", "SVM", "KNN"])
        self.btn_train = QPushButton("🚀 Train Model")
        self.btn_train.setFixedHeight(40)
        self.btn_train.setStyleSheet("background-color: #27ae60; font-weight: bold;")
        self.btn_train.clicked.connect(self.start_training)
        mod_form.addRow("Name:", self.inp_name)
        mod_form.addRow("Algo:", self.cb_algo)
        mod_form.addRow(self.btn_train)
        grp_mod.setLayout(mod_form)
        
        config_layout.addWidget(grp_data, stretch=1)
        config_layout.addWidget(grp_feat, stretch=1)
        config_layout.addWidget(grp_mod, stretch=1)
        
        grp_res = QGroupBox("Training Results")
        res_layout = QVBoxLayout()
        self.txt_output = QTextEdit()
        self.txt_output.setReadOnly(True)
        self.txt_output.setStyleSheet("background-color: #1e1e1e; color: #0f0; font-family: Consolas;")
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setRange(0,0)
        res_layout.addWidget(self.txt_output)
        res_layout.addWidget(self.progress)
        grp_res.setLayout(res_layout)
        
        splitter = QSplitter(Qt.Vertical)
        top = QWidget(); top.setLayout(config_layout)
        splitter.addWidget(top)
        splitter.addWidget(grp_res)
        splitter.setSizes([350, 450])
        layout.addWidget(splitter)

    # --- PREDICT UI ---
    def init_predict_ui(self, tab):
        layout = QHBoxLayout(tab)
        
        left = QGroupBox("Select Model (Right-click to Manage)")
        l_layout = QVBoxLayout()
        
        self.list_models = QListWidget()
        self.list_models.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list_models.customContextMenuRequested.connect(self.show_model_context_menu)
        self.list_models.itemClicked.connect(self.load_prediction_form)
        
        btn_ref_mod = QPushButton("🔄 Refresh Models")
        btn_ref_mod.clicked.connect(self.refresh_models_list)
        
        l_layout.addWidget(self.list_models)
        l_layout.addWidget(btn_ref_mod)
        l_layout.addWidget(QLabel("<b>Input Values:</b>"))
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.form_container = QWidget()
        self.form_layout = QFormLayout(self.form_container)
        scroll.setWidget(self.form_container)
        l_layout.addWidget(scroll)
        
        btn_predict = QPushButton("✨ Predict Result")
        btn_predict.setFixedHeight(45)
        btn_predict.setStyleSheet("background-color: #3498db; font-weight: bold; font-size: 14px;")
        btn_predict.clicked.connect(self.run_prediction)
        l_layout.addWidget(btn_predict)
        left.setLayout(l_layout)
        
        right = QGroupBox("Prediction Result")
        r_layout = QVBoxLayout()
        self.lbl_result = QLabel("")
        self.lbl_result.setAlignment(Qt.AlignCenter)
        self.lbl_result.setStyleSheet("font-size: 24px; color: #2ecc71; font-weight: bold;")
        self.lbl_result.setWordWrap(True)
        r_layout.addWidget(self.lbl_result)
        right.setLayout(r_layout)
        
        layout.addWidget(left, stretch=2)
        layout.addWidget(right, stretch=1)
        self.input_widgets = {}

    # --- LOGIC ---
    def showEvent(self, event):
        self.refresh_models_list()
        if self.cb_dataset.count() == 0: self.refresh_datasets()
        super().showEvent(event)

    def refresh_datasets(self):
        cur = self.cb_dataset.currentText()
        self.cb_dataset.blockSignals(True)
        self.cb_dataset.clear()
        self.cb_dataset.addItems(self.data_manager.get_all_tables())
        self.cb_dataset.blockSignals(False)
        if cur: self.cb_dataset.setCurrentText(cur)
        self.load_columns()

    def load_columns(self):
        name = self.cb_dataset.currentText()
        df = self.data_manager.get_dataset(name)
        self.cb_target.clear()
        self.list_features.clear()
        self.select_all_state = False
        self.btn_toggle.setText("Select All")
        if df is not None:
            cols = list(df.columns)
            self.cb_target.addItems(cols)
            for c in cols:
                item = QListWidgetItem(c)
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Unchecked)
                self.list_features.addItem(item)

    def toggle_features(self):
        self.select_all_state = not self.select_all_state
        state = Qt.Checked if self.select_all_state else Qt.Unchecked
        self.btn_toggle.setText("Deselect All" if self.select_all_state else "Select All")
        for i in range(self.list_features.count()):
            self.list_features.item(i).setCheckState(state)

    def start_training(self):
        name = self.cb_dataset.currentText()
        df = self.data_manager.get_dataset(name)
        target = self.cb_target.currentText()
        model_name = self.inp_name.text()
        if not model_name: self.txt_output.setText("Error: Enter Model Name"); return
        
        feats = []
        for i in range(self.list_features.count()):
            it = self.list_features.item(i)
            if it.checkState() == Qt.Checked: feats.append(it.text())
        if target in feats: feats.remove(target)
        if not feats: self.txt_output.setText("Error: Select Features"); return

        self.btn_train.setEnabled(False)
        self.progress.setVisible(True)
        self.txt_output.setText(f"Training '{model_name}' on {len(df)} rows...")
        self.worker = TrainingWorker(self.ml_engine, df, model_name, target, feats, self.cb_algo.currentText())
        self.worker.finished.connect(self.on_finish)
        self.worker.start()

    def on_finish(self, s, m):
        self.btn_train.setEnabled(True)
        self.progress.setVisible(False)
        self.txt_output.setText(m if s else f"Error:\n{m}")
        if s: self.refresh_models_list()

    # --- PERSISTENCE & MANAGEMENT ---
    def refresh_models_list(self):
        """Smart refresh that persists selection and inputs."""
        current_selection = self.list_models.currentItem().text() if self.list_models.currentItem() else None
        new_models = list(self.ml_engine.models.keys())
        
        # Check if list actually changed
        existing_models = [self.list_models.item(i).text() for i in range(self.list_models.count())]
        if set(existing_models) == set(new_models) and len(existing_models) == len(new_models):
            return # No change, keep everything exactly as is
            
        self.list_models.clear()
        self.list_models.addItems(new_models)
        
        if current_selection and current_selection in new_models:
            # Restore selection
            items = self.list_models.findItems(current_selection, Qt.MatchExactly)
            if items:
                self.list_models.setCurrentItem(items[0])
                # Selection restored -> Inputs preserved, do NOT clear form
                return

        # If selection lost or changed, clear inputs
        for i in reversed(range(self.form_layout.count())): 
            self.form_layout.itemAt(i).widget().setParent(None)
        self.input_widgets = {}

    def show_model_context_menu(self, pos):
        item = self.list_models.itemAt(pos)
        if not item: return
        menu = QMenu()
        action_rename = menu.addAction("Rename")
        action_delete = menu.addAction("Delete")
        action = menu.exec(self.list_models.mapToGlobal(pos))
        model_name = item.text()
        
        if action == action_rename:
            new_name, ok = QInputDialog.getText(self, "Rename", "New Name:", text=model_name)
            if ok and new_name and new_name != model_name:
                self.ml_engine.models[new_name] = self.ml_engine.models.pop(model_name)
                self.ml_engine.label_encoders[new_name] = self.ml_engine.label_encoders.pop(model_name)
                self.refresh_models_list()
        
        elif action == action_delete:
            if QMessageBox.question(self, "Delete", f"Delete '{model_name}'?", QMessageBox.Yes|QMessageBox.No) == QMessageBox.Yes:
                del self.ml_engine.models[model_name]
                del self.ml_engine.label_encoders[model_name]
                self.refresh_models_list()

    def load_prediction_form(self, item):
        if not item: return
        model_name = item.text()
        # Reset inputs on new model selection
        for i in reversed(range(self.form_layout.count())): 
            self.form_layout.itemAt(i).widget().setParent(None)
        self.input_widgets = {}
        self.lbl_result.setText("")
        
        feats = self.ml_engine.models[model_name]['features']
        for f in feats:
            inp = QLineEdit()
            inp.setPlaceholderText(f"Value for {f}")
            self.form_layout.addRow(f"{f}:", inp)
            self.input_widgets[f] = inp

    def run_prediction(self):
        curr_item = self.list_models.currentItem()
        if not curr_item: return
        mn = curr_item.text()
        data = {}
        for f, w in self.input_widgets.items():
            if not w.text(): self.lbl_result.setText("Missing Inputs"); return
            data[f] = w.text()
        res, err = self.ml_engine.predict(mn, data)
        target_name = self.ml_engine.models[mn]['target']
        if err: 
            self.lbl_result.setText(err)
            self.lbl_result.setStyleSheet("color: #e74c3c; font-size: 18px;")
        else: 
            self.lbl_result.setText(f"Predicted {target_name}:\n{res}")
            self.lbl_result.setStyleSheet("color: #2ecc71; font-size: 28px; font-weight: bold;")