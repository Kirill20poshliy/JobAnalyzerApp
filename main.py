import customtkinter as ctk
from gui.main_window import AnalysisApp
import warnings
warnings.filterwarnings('ignore')

if __name__ == "__main__":
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("blue")
    
    app = AnalysisApp()
    
    app.update()
    app.after(100, lambda: app.state('zoomed'))
    
    app.mainloop()