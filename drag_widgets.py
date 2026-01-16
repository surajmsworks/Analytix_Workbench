from PySide6.QtWidgets import QTreeWidget, QLineEdit, QTreeWidgetItem
from PySide6.QtCore import Qt, QMimeData
from PySide6.QtGui import QDrag

class DraggableTree(QTreeWidget):
    """Tree widget that allows dragging column names."""
    def __init__(self):
        super().__init__()
        self.setDragEnabled(True)
        self.setHeaderHidden(True)
        
    def startDrag(self, supportedActions):
        item = self.currentItem()
        # Only allow dragging if it's a child item (Column), not a parent (Table)
        if item.parent() is None:
            return
            
        # Format: "TableName.ColumnName"
        table_name = item.parent().text(0)
        col_name = item.text(0)
        mime_text = f"{table_name}.{col_name}"
        
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(mime_text)
        drag.setMimeData(mime)
        drag.exec(Qt.CopyAction)

class DroppableInput(QLineEdit):
    """Text input that accepts dropped column names."""
    def __init__(self, placeholder="Drop Column Here"):
        super().__init__()
        self.setPlaceholderText(placeholder)
        self.setAcceptDrops(True)
        self.setReadOnly(True) # Force drag-drop usage
        self.setStyleSheet("""
            QLineEdit { 
                border: 2px dashed #555; 
                padding: 5px; 
                border-radius: 4px;
                background-color: #2b2b2b;
                color: #ddd;
            }
            QLineEdit:hover { border-color: #3498db; }
        """)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        text = event.mimeData().text()
        self.setText(text)
        event.acceptProposedAction()