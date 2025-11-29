Создание окружения: python -m venv venv

Активация окружения: venv/Scripts/activate

Установка библиотек: pip install -r requirements.txt

Компиляция в EXE: pyinstaller JobDataAnalyzer.spec

Альтернатива: pyinstaller main.py --onefile --windowed --name "JobDataAnalyzer" --hidden-import=pandas --hidden-import=customtkinter --hidden-import=scipy --hidden-import=scipy.stats --hidden-import=scipy.stats._stats --hidden-import=scipy.special --hidden-import=scipy.integrate --hidden-import=numpy --hidden-import=matplotlib --hidden-import=matplotlib.backends.backend_tkagg --hidden-import=matplotlib.backends.backend_agg --hidden-import=matplotlib.figure --hidden-import=matplotlib.pyplot --hidden-import=seaborn --hidden-import=PIL --hidden-import=PIL._tkinter_finder --hidden-import=PIL.Image --hidden-import=PIL.ImageTk --hidden-import=openpyxl --hidden-import=openpyxl.chart --hidden-import=tkinter --hidden-import=tkinter.filedialog --hidden-import=threading --hidden-import=datetime --add-data "venv/Lib/site-packages/customtkinter;customtkinter" --add-data "venv/Lib/site-packages/matplotlib;matplotlib" --clean --noconfirm