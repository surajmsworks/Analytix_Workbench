from PySide6.QtWidgets import (QDialog, QVBoxLayout, QListWidget, QPushButton, 
                               QHBoxLayout, QInputDialog, QMessageBox, QLabel)
from core.project_manager import ProjectManager

class ProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Project Manager")
        self.resize(400, 500)
        self.selected_project = None
        self.pm = ProjectManager()
        
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("<b>Select a Project to Continue:</b>"))
        
        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self.open_project)
        layout.addWidget(self.list_widget)
        
        # Buttons
        btn_box = QVBoxLayout()
        
        btn_open = QPushButton("📂 Open Selected")
        btn_open.clicked.connect(self.open_project)
        
        btn_new = QPushButton("✨ Create New Project")
        btn_new.clicked.connect(self.create_new)
        
        btn_rename = QPushButton("✏️ Rename")
        btn_rename.clicked.connect(self.rename_project)
        
        btn_delete = QPushButton("🗑 Delete")
        btn_delete.setStyleSheet("color: red;")
        btn_delete.clicked.connect(self.delete_project)
        
        btn_box.addWidget(btn_open)
        btn_box.addWidget(btn_new)
        btn_box.addWidget(btn_rename)
        btn_box.addWidget(btn_delete)
        
        layout.addLayout(btn_box)
        
        self.refresh_list()

    def refresh_list(self):
        self.list_widget.clear()
        projects = self.pm.list_projects()
        self.list_widget.addItems(projects)

    def create_new(self):
        name, ok = QInputDialog.getText(self, "New Project", "Project Name:")
        if ok and name:
            success, msg = self.pm.create_project(name)
            if success:
                self.selected_project = name
                self.accept() # Close dialog and start app
            else:
                QMessageBox.warning(self, "Error", msg)

    def open_project(self):
        item = self.list_widget.currentItem()
        if item:
            self.selected_project = item.text()
            self.accept()

    def rename_project(self):
        item = self.list_widget.currentItem()
        if not item: return
        old_name = item.text()
        new_name, ok = QInputDialog.getText(self, "Rename", "New Name:", text=old_name)
        if ok and new_name:
            success, msg = self.pm.rename_project(old_name, new_name)
            if success:
                self.refresh_list()
            else:
                QMessageBox.warning(self, "Error", msg)

    def delete_project(self):
        item = self.list_widget.currentItem()
        if not item: return
        name = item.text()
        confirm = QMessageBox.question(self, "Confirm Delete", 
                                       f"Are you sure you want to delete '{name}'?\nThis cannot be undone.")
        if confirm == QMessageBox.Yes:
            self.pm.delete_project(name)
            self.refresh_list()