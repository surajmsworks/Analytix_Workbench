from PySide6.QtWidgets import (QFrame, QVBoxLayout, QHBoxLayout, QLabel, 
                               QPushButton, QSizePolicy, QColorDialog, QWidget, QToolBar)
from PySide6.QtCore import Qt, Signal
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
# Import standard toolbar
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, FixedLocator
import pandas as pd
import numpy as np

# Professional Dark Theme for Matplotlib Plot Area
plt.style.use('dark_background')

class ChartCard(QFrame):
    sig_deleted = Signal()

    def __init__(self, parent=None, title="New Chart"):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame { background-color: #2b2b2b; border: 1px solid #444; border-radius: 4px; }
            QLabel { font-weight: bold; color: #ddd; border: none; font-size: 11px; }
            QPushButton { background-color: #444; color: #fff; border: 1px solid #555; padding: 2px 5px; }
            QPushButton:hover { background-color: #555; }
        """)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)
        
        # --- HEADER FRAME ---
        header_frame = QFrame()
        header_frame.setFixedHeight(40)
        # Give header a slightly lighter bg so toolbar icons are visible
        header_frame.setStyleSheet("background-color: #3a3a3a; border-bottom: 1px solid #444;")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(2, 0, 2, 0)
        header_layout.setSpacing(5)
        
        # Title (Left)
        self.lbl_title = QLabel(title)
        header_layout.addWidget(self.lbl_title)
        
        # --- PLOT CANVAS (Created early for toolbar) ---
        self.figure = Figure(dpi=100)
        self.figure.patch.set_facecolor('#2b2b2b')
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet("background-color: transparent;")
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # --- STANDARD MATPLOTLIB TOOLBAR (IN HEADER) ---
        # We pass the canvas and this frame as parent
        self.toolbar = NavigationToolbar(self.canvas, header_frame)
        # Style toolbar to blend in but keep icons visible (icons are black bitmaps)
        self.toolbar.setStyleSheet("""
            QToolBar { background: transparent; border: none; spacing: 2px; }
            QToolButton { background: #ccc; padding: 2px; border-radius: 2px; }
            QToolButton:hover { background: #fff; }
            QToolButton:checked { background: #aaa; }
        """)
        header_layout.addWidget(self.toolbar)

        # Spacer
        header_layout.addStretch()
        
        # Color & Delete Buttons (Right)
        btn_color = QPushButton("🎨")
        btn_color.setToolTip("Change Color")
        btn_color.setFixedSize(25, 25)
        btn_color.clicked.connect(self.change_color)

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(25, 25)
        btn_close.setToolTip("Delete Chart")
        btn_close.setStyleSheet("background-color: #c0392b; color: white; font-weight: bold;")
        btn_close.clicked.connect(self.delete_chart)
        
        header_layout.addWidget(btn_color)
        header_layout.addWidget(btn_close)
        
        # Add elements to main layout
        self.layout.addWidget(header_frame)
        self.layout.addWidget(self.canvas)
        
        # Internal State
        self.df = None
        self.x_col = ""; self.y_col = ""; self.plot_type = ""; self.current_color = "#3498db"
        self.config = {}
        self.annot = None

        # Connect Events
        self.canvas.mpl_connect("motion_notify_event", self.on_hover)
        self.canvas.mpl_connect("axes_leave_event", self.on_leave)

    def on_leave(self, event):
        if self.annot and self.annot.get_visible():
            self.annot.set_visible(False)
            self.canvas.draw_idle()

    def on_hover(self, event):
        """Checks if mouse is over data and shows tooltip."""
        if event.inaxes != self.figure.axes[0]:
            if self.annot and self.annot.get_visible():
                self.annot.set_visible(False)
                self.canvas.draw_idle()
            return

        found = False
        if self.annot:
            ax = self.figure.axes[0]
            # 1. Bar Chart Hover
            if self.plot_type == 'Bar':
                for bar in ax.containers[0]:
                    if bar.contains(event)[0]:
                        x_pos = bar.get_x() + bar.get_width() / 2
                        y_pos = bar.get_height()
                        try:
                            # Map back to original dataframe index depending on how it was plotted
                            if self.use_range_index_for_bar:
                                idx = int(round(bar.get_x() + bar.get_width()/2))
                                if 0 <= idx < len(self.df):
                                    label = str(self.df.iloc[idx][self.x_col])
                                    val = bar.get_height()
                                    self.annot.xy = (x_pos, y_pos)
                                    self.annot.set_text(f"{label}\n{val:,.2f}")
                                    self.annot.set_visible(True); self.canvas.draw_idle(); found = True
                            else:
                                # Determine label from tick position if not using range index
                                # This is complex for categorical bars, simplified approach:
                                self.annot.xy = (x_pos, y_pos)
                                self.annot.set_text(f"{y_pos:,.2f}")
                                self.annot.set_visible(True); self.canvas.draw_idle(); found = True

                        except: pass
                        break

            # 2. Scatter/Line/Area Hover
            elif self.plot_type in ['Scatter', 'Line', 'Area']:
                try:
                    if self.df[self.x_col].dtype.kind in 'iuf': # Numeric X needed for simple distance calc
                        idx = (np.abs(self.df[self.x_col] - event.xdata)).argmin()
                        row = self.df.iloc[idx]
                        # Check proximity in X axis units
                        data_range = ax.get_xlim()[1] - ax.get_xlim()[0]
                        if abs(row[self.x_col] - event.xdata) < data_range * 0.02: # 2% tolerance
                            self.annot.xy = (row[self.x_col], row[self.y_col])
                            self.annot.set_text(f"{self.x_col}: {row[self.x_col]}\n{self.y_col}: {row[self.y_col]:.2f}")
                            self.annot.set_visible(True); self.canvas.draw_idle(); found = True
                except: pass

            # 3. Pie Hover
            elif self.plot_type == 'Pie':
                for i, wedge in enumerate(ax.patches):
                    if wedge.contains(event)[0]:
                        row = self.df.iloc[i]
                        self.annot.xy = (event.xdata, event.ydata)
                        self.annot.set_text(f"{row[self.x_col]}: {row[self.y_col]:.2f}")
                        self.annot.set_visible(True); self.canvas.draw_idle(); found = True; break

        if not found and self.annot and self.annot.get_visible():
            self.annot.set_visible(False)
            self.canvas.draw_idle()

    def delete_chart(self):
        self.sig_deleted.emit()
        self.parent().close()

    def change_color(self):
        c = QColorDialog.getColor()
        if c.isValid():
            self.current_color = c.name()
            if self.df is not None:
                self.render_plot(self.df, self.x_col, self.y_col, self.plot_type, self.current_color)

    def render_plot(self, df, x_col, y_col, plot_type, color_hex):
        self.df = df; self.x_col = x_col; self.y_col = y_col
        self.plot_type = plot_type; self.current_color = color_hex
        
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_facecolor('#2b2b2b')
        
        # Annotation for tooltip
        self.annot = ax.annotate("", xy=(0,0), xytext=(10,10), textcoords="offset points",
                            bbox=dict(boxstyle="round", fc="black", ec="white", alpha=0.9),
                            color="white", fontsize=9)
        self.annot.set_visible(False)

        if len(df) > 10000: df = df.sample(n=10000, random_state=42)
        
        # --- CRITICAL LABEL SIZING & ROTATION LOGIC ---
        num_x = df[x_col].nunique()
        rotation = 0
        font_size = 9
        self.use_range_index_for_bar = False

        if num_x > 20:
            rotation = 90
            font_size = 7
        elif num_x > 10:
            rotation = 45
            font_size = 8

        try:
            if plot_type == 'Bar':
                # If many bars, aggregate top 50 and rotate
                if num_x > 50 or df[x_col].dtype == 'object':
                     viz_df = df.groupby(x_col)[y_col].sum().reset_index().sort_values(y_col, ascending=False).head(50)
                     self.df = viz_df
                     # Use range index for correct spacing of string labels
                     ax.bar(range(len(viz_df)), viz_df[y_col], color=color_hex, width=0.8)
                     ax.set_xticks(range(len(viz_df)))
                     ax.set_xticklabels(viz_df[x_col].astype(str))
                     rotation = 90
                     font_size = 7
                     self.use_range_index_for_bar = True
                else:
                    ax.bar(df[x_col].astype(str), df[y_col], color=color_hex)
            
            elif plot_type == 'Line':
                viz_df = df.sort_values(by=x_col)
                ax.plot(viz_df[x_col], viz_df[y_col], color=color_hex, linewidth=1.5)
            
            elif plot_type == 'Scatter':
                ax.scatter(df[x_col], df[y_col], color=color_hex, alpha=0.7, s=25)
            
            elif plot_type == 'Histogram':
                ax.hist(df[x_col], bins=30, color=color_hex, edgecolor='#222')
            
            elif plot_type == 'Pie':
                viz_df = df.groupby(x_col)[y_col].sum().reset_index().sort_values(y_col, ascending=False).head(10)
                viz_df = viz_df[viz_df[y_col] > 0]
                self.df = viz_df
                if not viz_df.empty:
                    ax.pie(viz_df[y_col], labels=viz_df[x_col], autopct='%1.1f%%', textprops={'color':"w", 'fontsize':8})
                rotation = 0

            elif plot_type == 'Box Plot':
                data = [df[y_col].dropna()]
                ax.boxplot(data, patch_artist=True, boxprops=dict(facecolor=color_hex), medianprops=dict(color='yellow'))
                ax.set_xticklabels([y_col])
                rotation = 0

            elif plot_type == 'Area':
                viz_df = df.sort_values(by=x_col)
                ax.fill_between(viz_df[x_col], viz_df[y_col], color=color_hex, alpha=0.5)
                ax.plot(viz_df[x_col], viz_df[y_col], color=color_hex)

            elif plot_type == 'Heatmap (Density)':
                h = ax.hist2d(df[x_col], df[y_col], bins=40, cmap='inferno')
                self.figure.colorbar(h[3], ax=ax)

            # --- ACCURATE AXIS LABELING ---
            ax.set_xlabel(x_col, color='#aaa', fontsize=9)
            ax.set_ylabel(y_col if y_col else "Count", color='#aaa', fontsize=9)
            
            # Apply rotation and font size. 
            # CRITICAL: ha='right' anchors rotated labels correctly so they don't overlap center-to-center.
            ax.tick_params(axis='x', colors='#ccc', labelsize=font_size, rotation=rotation)
            if rotation > 0:
                 for label in ax.get_xticklabels():
                     label.set_ha('right')

            ax.tick_params(axis='y', colors='#ccc', labelsize=font_size)
            
            # Force tick reduction if data is dense (except Pie/Heatmap)
            if plot_type not in ['Pie', 'Heatmap (Density)'] and num_x > 20:
                 # MaxNLocator automatically hides ticks to prevent overlap
                 ax.xaxis.set_major_locator(MaxNLocator(nbins='auto'))

            # Styling
            ax.spines['bottom'].set_color('#555'); ax.spines['left'].set_color('#555')
            ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
            ax.grid(color='#444', linestyle=':', linewidth=0.5)
            
            self.figure.tight_layout()
            self.canvas.draw()
            
        except Exception as e:
            ax.clear(); ax.text(0.5, 0.5, f"Error:\n{str(e)}", ha='center', va='center', color='red', fontsize=9)
            self.canvas.draw()