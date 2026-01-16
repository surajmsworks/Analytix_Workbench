from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView
from PySide6.QtCore import Qt

class DataTable(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        
        # --- KEY FIX FOR SQL OUTPUT ---
        header = self.horizontalHeader()
        # Allow user to resize, do NOT auto-stretch the last column into infinity
        header.setSectionResizeMode(QHeaderView.Interactive) 
        header.setStretchLastSection(False) 
        
        self.verticalHeader().setVisible(False)
        self.setStyleSheet("""
            QTableWidget {
                background-color: #2b2b2b; color: #ddd;
                gridline-color: #444; border: 1px solid #3d3d3d;
            }
            QHeaderView::section {
                background-color: #333; color: white; padding: 4px;
                border: 1px solid #444; font-weight: bold;
            }
            QTableWidget::item:selected { background-color: #3498db; color: white; }
        """)

    def update_data(self, df):
        self.clear()
        if df is None or df.empty:
            self.setRowCount(0); self.setColumnCount(0)
            return

        display_rows = min(df.shape[0], 1000)
        n_cols = df.shape[1]
        
        self.setRowCount(display_rows)
        self.setColumnCount(n_cols)
        self.setHorizontalHeaderLabels(list(df.columns))

        for i in range(display_rows):
            for j in range(n_cols):
                val = str(df.iat[i, j])
                self.setItem(i, j, QTableWidgetItem(val))
        
        # Resize to content initially, but allow manual resizing after
        self.resizeColumnsToContents()
        for j in range(n_cols):
            if self.columnWidth(j) > 300: self.setColumnWidth(j, 300)