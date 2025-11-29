import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, ttk
import threading
import pandas as pd
from analysis.data_analyzer import DataAnalyzer
from visualization.plot_generator import PlotGenerator
import os
import traceback
from datetime import datetime
from PIL import Image, ImageTk

class AnalysisApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Анализатор данных Подработок")
        self.geometry("1200x800")
        self._center_window()
        
        self.analyzer = DataAnalyzer()
        self.plot_generator = PlotGenerator()
        
        self.analysis_buttons = {}
        self.all_plots = {
            'fill_rate': [],
            'shifts': [],
            'workers': [], 
            'cohorts': []
        }
        
        self.setup_ui()
        self.current_data = None
        
    def _center_window(self):
        """Центрирует окно на экране"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
        
    def setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        self.setup_sidebar()
        self.setup_main_area()
        
    def setup_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(8, weight=1)
        
        title_label = ctk.CTkLabel(self.sidebar, text="Анализ Подработок", 
                                  font=ctk.CTkFont(size=16, weight="bold"))
        title_label.pack(pady=20, padx=10)
        
        self.fullscreen_btn = ctk.CTkButton(
            self.sidebar,
            text="⛶ Полноэкранный режим",
            command=self.toggle_fullscreen,
            height=30,
            fg_color="gray",
            hover_color="dark gray"
        )
        self.fullscreen_btn.pack(pady=5, padx=10, fill="x")
        
        self.load_btn = ctk.CTkButton(
            self.sidebar, 
            text="📁 Загрузить CSV", 
            command=self.load_csv,
            height=40
        )
        self.load_btn.pack(pady=10, padx=10, fill="x")
        
        separator = ctk.CTkFrame(self.sidebar, height=2, fg_color="gray30")
        separator.pack(pady=10, padx=10, fill="x")
        
        analysis_configs = [
            ("fill_rate", "📊 Fill Rate анализ", self.analyze_fill_rate),
            ("shifts", "🎯 Анализ смен", self.analyze_shifts),
            ("workers", "👤 Анализ работников", self.analyze_workers),
            ("cohorts", "📈 Когортный анализ", self.analyze_cohorts),
            ("full", "📋 Полный отчет", self.generate_full_report)
        ]
        
        for key, text, command in analysis_configs:
            btn = ctk.CTkButton(
                self.sidebar, 
                text=text, 
                command=command,
                state="disabled",
                height=35
            )
            btn.pack(pady=5, padx=10, fill="x")
            self.analysis_buttons[key] = btn
        
        self.progress = ctk.CTkProgressBar(self.sidebar)
        self.progress.pack(pady=10, padx=10, fill="x")
        self.progress.set(0)
        
        self.status_label = ctk.CTkLabel(self.sidebar, text="Готов к работе")
        self.status_label.pack(pady=10, padx=10)
        
        self.export_btn = ctk.CTkButton(
            self.sidebar, 
            text="💾 Экспорт результатов", 
            command=self.export_results,
            state="disabled",
            fg_color="green",
            hover_color="dark green"
        )
        self.export_btn.pack(pady=10, padx=10, fill="x")
        
    def toggle_fullscreen(self):
        if self.attributes('-fullscreen'):
            self.attributes('-fullscreen', False)
            self.fullscreen_btn.configure(text="⛶ Полноэкранный режим")
        else:
            self.attributes('-fullscreen', True)
            self.fullscreen_btn.configure(text="⛶ Выйти из полноэкранного режима")
        
    def setup_main_area(self):
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        
        self.tab_data = self.tabview.add("📄 Данные")
        self.tab_fill_rate = self.tabview.add("📊 Fill Rate")
        self.tab_shifts = self.tabview.add("🎯 Смены")
        self.tab_workers = self.tabview.add("👤 Работники")
        self.tab_cohorts = self.tabview.add("📈 Когорты")
        self.tab_results = self.tabview.add("📋 Результаты")
        self.tab_dashboard = self.tabview.add("📊 Дашборд")
        
        for tab_name in [self.tab_data, self.tab_results]:
            tab_name.grid_rowconfigure(0, weight=1)
            tab_name.grid_columnconfigure(0, weight=1)
        
        self.setup_data_tab()
        self.setup_fill_rate_tab()
        self.setup_shifts_tab()
        self.setup_workers_tab()
        self.setup_cohorts_tab()
        self.setup_results_tab()
        self.setup_dashboard_tab()
        
    def setup_data_tab(self):
        self.data_text = ctk.CTkTextbox(self.tab_data, wrap="none", font=("Consolas", 10))
        self.data_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        self.data_message = ctk.CTkLabel(
            self.tab_data,
            text="📁 Данные еще не загружены\n\nНажмите кнопку '📁 Загрузить CSV' для начала работы",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.data_message.place(relx=0.5, rely=0.5, anchor="center")
        
    def setup_fill_rate_tab(self):
        self.fill_rate_main_frame = ctk.CTkScrollableFrame(self.tab_fill_rate, orientation="vertical")
        self.fill_rate_main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.fill_rate_message = ctk.CTkLabel(
            self.fill_rate_main_frame,
            text="📊 Анализ Fill Rate еще не проведен\n\nНажмите кнопку '📊 Fill Rate анализ' для запуска",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.fill_rate_message.pack(pady=50)
        
    def setup_shifts_tab(self):
        self.shifts_main_frame = ctk.CTkScrollableFrame(self.tab_shifts, orientation="vertical")
        self.shifts_main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.shifts_message = ctk.CTkLabel(
            self.shifts_main_frame,
            text="🎯 Анализ характеристик смен еще не проведен\n\nНажмите кнопку '🎯 Анализ смен' для запуска",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.shifts_message.pack(pady=50)
        
    def setup_workers_tab(self):
        self.workers_main_frame = ctk.CTkScrollableFrame(self.tab_workers, orientation="vertical")
        self.workers_main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.workers_message = ctk.CTkLabel(
            self.workers_main_frame,
            text="👤 Анализ профиля работников еще не проведен\n\nНажмите кнопку '👤 Анализ работников' для запуска",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.workers_message.pack(pady=50)
        
    def setup_cohorts_tab(self):
        self.cohorts_main_frame = ctk.CTkScrollableFrame(self.tab_cohorts, orientation="vertical")
        self.cohorts_main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.cohorts_message = ctk.CTkLabel(
            self.cohorts_main_frame,
            text="📈 Когортный анализ еще не проведен\n\nНажмите кнопку '📈 Когортный анализ' для запуска",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.cohorts_message.pack(pady=50)
        
    def setup_results_tab(self):
        self.results_text = ctk.CTkTextbox(self.tab_results, wrap="word", font=("Arial", 14))
        self.results_text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        self.results_message = ctk.CTkLabel(
            self.tab_results,
            text="📋 Полный отчет еще не сгенерирован\n\nНажмите кнопку '📋 Полный отчет' для запуска",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.results_message.place(relx=0.5, rely=0.5, anchor="center")
        
    def setup_dashboard_tab(self):
        self.dashboard_main_frame = ctk.CTkFrame(self.tab_dashboard)
        self.dashboard_main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.dashboard_main_frame.grid_rowconfigure(1, weight=1)
        self.dashboard_main_frame.grid_columnconfigure(0, weight=1)
        
        self.dashboard_controls = ctk.CTkFrame(self.dashboard_main_frame)
        self.dashboard_controls.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        
        self.export_plots_btn = ctk.CTkButton(
            self.dashboard_controls,
            text="💾 Экспорт графиков в PNG",
            command=self.export_plots,
            state="disabled"
        )
        self.export_plots_btn.pack(side="left", padx=5)
        
        self.refresh_dashboard_btn = ctk.CTkButton(
            self.dashboard_controls,
            text="🔄 Обновить дашборд",
            command=self.update_dashboard,
            state="disabled"
        )
        self.refresh_dashboard_btn.pack(side="left", padx=5)
        
        self.dashboard_scrollable_frame = ctk.CTkScrollableFrame(self.dashboard_main_frame, orientation="vertical")
        self.dashboard_scrollable_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        
        self.dashboard_grid_frame = ctk.CTkFrame(self.dashboard_scrollable_frame)
        self.dashboard_grid_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.dashboard_grid_frame.columnconfigure(0, weight=1)
        self.dashboard_grid_frame.columnconfigure(1, weight=1)
        
        self.dashboard_message = ctk.CTkLabel(
            self.dashboard_grid_frame,
            text="📊 Дашборд будет заполнен после проведения анализов\n\nПроведите анализы на соответствующих вкладках",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.dashboard_message.grid(row=0, column=0, columnspan=2, pady=50)
    
    def disable_buttons(self):
        self.load_btn.configure(state="disabled")
        for btn in self.analysis_buttons.values():
            btn.configure(state="disabled")
        self.export_btn.configure(state="disabled")
        if hasattr(self, 'export_plots_btn'):
            self.export_plots_btn.configure(state="disabled")
        if hasattr(self, 'refresh_dashboard_btn'):
            self.refresh_dashboard_btn.configure(state="disabled")
    
    def enable_buttons(self):
        if hasattr(self, 'current_data') and self.current_data is not None:
            self.load_btn.configure(state="normal")
            for btn in self.analysis_buttons.values():
                btn.configure(state="normal")
            self.export_btn.configure(state="normal")
            if hasattr(self, 'export_plots_btn') and any(plots for plots in self.all_plots.values()):
                self.export_plots_btn.configure(state="normal")
            if hasattr(self, 'refresh_dashboard_btn'):
                self.refresh_dashboard_btn.configure(state="normal")
    
    def load_csv(self):
        self.disable_buttons()
        self.status_label.configure(text="Загрузка данных...")
        self.progress.set(0.2)
        
        file_path = filedialog.askopenfilename(
            title="Выберите CSV файл с данными о подработках",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if file_path:
            thread = threading.Thread(target=self.load_data_thread, args=(file_path,))
            thread.daemon = True
            thread.start()
        else:
            self.enable_buttons()
            self.progress.set(0)
            
    def load_data_thread(self, file_path):
        try:
            self.current_data = self.analyzer.load_data(file_path)
            self.after(0, self.on_data_loaded)
            
        except Exception as e:
            error_message = f"Ошибка загрузки: {str(e)}\n\nДетали:\n{traceback.format_exc()}"
            self.after(0, lambda msg=error_message: self.show_error(msg))
            self.after(0, self.enable_buttons)
            
    def on_data_loaded(self):
        self.progress.set(0.5)
        self.status_label.configure(text=f"Загружено {len(self.current_data):,} строк")
        
        if hasattr(self, 'data_message'):
            self.data_message.destroy()
        
        preview = self.current_data.head(50).to_string()
        self.data_text.delete("1.0", "end")
        self.data_text.insert("1.0", f"Превью данных ({len(self.current_data)} строк):\n\n{preview}")
        
        self.enable_buttons()
        self.progress.set(1.0)
        
    def analyze_fill_rate(self):
        self.disable_buttons()
        self.status_label.configure(text="Анализ Fill Rate...")
        self.progress.set(0.3)
        
        if hasattr(self, 'fill_rate_message'):
            self.fill_rate_message.destroy()
        
        thread = threading.Thread(target=self.analyze_fill_rate_thread)
        thread.daemon = True
        thread.start()
        
    def analyze_fill_rate_thread(self):
        try:
            results = self.analyzer.analyze_fill_rate(self.current_data)
            plots = self.plot_generator.create_fill_rate_plots(results)
            self.all_plots['fill_rate'] = plots
            
            self.after(0, lambda: self.display_fill_rate_results(results, plots))
            self.after(0, self.update_dashboard)
            
        except Exception as e:
            error_message = f"Ошибка анализа Fill Rate: {str(e)}"
            self.after(0, lambda msg=error_message: self.show_error(msg))
            self.after(0, self.enable_buttons)
    
    def display_fill_rate_results(self, results, plot_files):
        for widget in self.fill_rate_main_frame.winfo_children():
            widget.destroy()
            
        row = 0
        
        total_label = ctk.CTkLabel(
            self.fill_rate_main_frame, 
            text=f"📊 ОБЩИЙ FILL RATE: {results['total_fill_rate']:.2%}",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        total_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
        row += 1
        
        shifts_label = ctk.CTkLabel(
            self.fill_rate_main_frame,
            text="Fill Rate по сменам:",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        shifts_label.grid(row=row, column=0, sticky="w", pady=5, padx=10)
        row += 1
        
        for i, fill_rate in enumerate(results['shift_fill_rates'], 1):
            shift_label = ctk.CTkLabel(
                self.fill_rate_main_frame,
                text=f"Смена {i}: {fill_rate:.2%} ({results[f'shift_{i}_stats']['completed']} завершено из {results[f'shift_{i}_stats']['total']})",
                font=ctk.CTkFont(size=14)
            )
            shift_label.grid(row=row, column=0, sticky="w", pady=2, padx=20)
            row += 1
        
        if 'statistical_test' in results:
            stat_label = ctk.CTkLabel(
                self.fill_rate_main_frame,
                text=f"Статистический тест: {results['statistical_test']}",
                font=ctk.CTkFont(size=14)
            )
            stat_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
        for plot_file in plot_files:
            if os.path.exists(plot_file):
                try:
                    plot_frame = ctk.CTkFrame(self.fill_rate_main_frame)
                    plot_frame.grid(row=row, column=0, pady=20, padx=10, sticky="w")
                    
                    image = Image.open(plot_file)
                    width, height = image.size
                    if width > 800:
                        ratio = 800 / width
                        new_width = 800
                        new_height = int(height * ratio)
                        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    photo = ImageTk.PhotoImage(image)
                    
                    image_label = ctk.CTkLabel(plot_frame, image=photo, text="")
                    image_label.image = photo
                    image_label.pack(padx=10, pady=10)
                    
                    plot_name = os.path.basename(plot_file).replace('.png', '').replace('_', ' ').title()
                    name_label = ctk.CTkLabel(
                        plot_frame, 
                        text=plot_name,
                        font=ctk.CTkFont(size=14, weight="bold")
                    )
                    name_label.pack(pady=5)
                    
                    row += 1
                    
                except Exception as e:
                    error_label = ctk.CTkLabel(
                        self.fill_rate_main_frame,
                        text=f"Ошибка загрузки графика: {str(e)}",
                        text_color="red",
                        font=ctk.CTkFont(size=14)
                    )
                    error_label.grid(row=row, column=0, pady=5, padx=10)
                    row += 1
                    print(f"Ошибка при загрузке графика {plot_file}: {e}")
                
        self.status_label.configure(text="Fill Rate анализ завершен")
        self.progress.set(1.0)
        self.enable_buttons()
        
    def analyze_shifts(self):
        self.disable_buttons()
        self.status_label.configure(text="Анализ характеристик смен...")
        self.progress.set(0.3)
        
        if hasattr(self, 'shifts_message'):
            self.shifts_message.destroy()
        
        thread = threading.Thread(target=self.analyze_shifts_thread)
        thread.daemon = True
        thread.start()
        
    def analyze_shifts_thread(self):
        try:
            results = self.analyzer.analyze_shift_characteristics(self.current_data)
            plots = self.plot_generator.create_shift_analysis_plots(results)
            self.all_plots['shifts'] = plots
            
            self.after(0, lambda: self.display_shift_results(results, plots))
            self.after(0, self.update_dashboard)
            
        except Exception as e:
            error_message = f"Ошибка анализа смен: {str(e)}"
            self.after(0, lambda msg=error_message: self.show_error(msg))
            self.after(0, self.enable_buttons)
    
    def display_shift_results(self, results, plot_files):
        for widget in self.shifts_main_frame.winfo_children():
            widget.destroy()
            
        row = 0
        
        if 'error' in results:
            error_label = ctk.CTkLabel(
                self.shifts_main_frame,
                text=f"Ошибка анализа: {results['error']}",
                text_color="red",
                font=ctk.CTkFont(size=14)
            )
            error_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            self.enable_buttons()
            return
            
        if 'info' in results:
            info_label = ctk.CTkLabel(
                self.shifts_main_frame,
                text=f"Информация: {results['info']}",
                text_color="orange",
                font=ctk.CTkFont(size=14)
            )
            info_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            self.enable_buttons()
            return
        
        if 'task_type_impact' in results and results['task_type_impact']:
            task_label = ctk.CTkLabel(
                self.shifts_main_frame,
                text="📋 Влияние типа задания на успешность:",
                font=ctk.CTkFont(size=16, weight="bold")
            )
            task_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
            for task_type, fill_rate in list(results['task_type_impact'].items())[:10]:
                task_info = ctk.CTkLabel(
                    self.shifts_main_frame,
                    text=f"{task_type}: {fill_rate:.2%}",
                    font=ctk.CTkFont(size=14)
                )
                task_info.grid(row=row, column=0, sticky="w", pady=2, padx=20)
                row += 1
        else:
            no_data_label = ctk.CTkLabel(
                self.shifts_main_frame,
                text="Нет данных по типам заданий (недостаточно наблюдений)",
                font=ctk.CTkFont(size=14)
            )
            no_data_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
        if 'price_analysis' in results:
            price_label = ctk.CTkLabel(
                self.shifts_main_frame,
                text="💰 Анализ ставок за час:",
                font=ctk.CTkFont(size=16, weight="bold")
            )
            price_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
            price_data = results['price_analysis']
            successful_info = ctk.CTkLabel(
                self.shifts_main_frame,
                text=f"Успешные смены: {price_data['successful_mean']:.2f} ± {price_data['successful_std']:.2f} (n={price_data.get('successful_count', 'N/A')})",
                font=ctk.CTkFont(size=14)
            )
            successful_info.grid(row=row, column=0, sticky="w", pady=2, padx=20)
            row += 1
            
            failed_info = ctk.CTkLabel(
                self.shifts_main_frame,
                text=f"Неуспешные смены: {price_data['failed_mean']:.2f} ± {price_data['failed_std']:.2f} (n={price_data.get('failed_count', 'N/A')})",
                font=ctk.CTkFont(size=14)
            )
            failed_info.grid(row=row, column=0, sticky="w", pady=2, padx=20)
            row += 1
            
        if 'duration_analysis' in results:
            duration_label = ctk.CTkLabel(
                self.shifts_main_frame,
                text="⏱️ Анализ длительности смен:",
                font=ctk.CTkFont(size=16, weight="bold")
            )
            duration_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
            duration_data = results['duration_analysis']
            successful_duration = ctk.CTkLabel(
                self.shifts_main_frame,
                text=f"Успешные смены: {duration_data['successful_mean']:.2f} ± {duration_data['successful_std']:.2f} часов",
                font=ctk.CTkFont(size=14)
            )
            successful_duration.grid(row=row, column=0, sticky="w", pady=2, padx=20)
            row += 1
            
            failed_duration = ctk.CTkLabel(
                self.shifts_main_frame,
                text=f"Неуспешные смены: {duration_data['failed_mean']:.2f} ± {duration_data['failed_std']:.2f} часов",
                font=ctk.CTkFont(size=14)
            )
            failed_duration.grid(row=row, column=0, sticky="w", pady=2, padx=20)
            row += 1
            
        for plot_file in plot_files:
            if os.path.exists(plot_file):
                try:
                    plot_frame = ctk.CTkFrame(self.shifts_main_frame)
                    plot_frame.grid(row=row, column=0, pady=20, padx=10, sticky="w")
                    
                    image = Image.open(plot_file)
                    width, height = image.size
                    if width > 800:
                        ratio = 800 / width
                        new_width = 800
                        new_height = int(height * ratio)
                        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    photo = ImageTk.PhotoImage(image)
                    
                    image_label = ctk.CTkLabel(plot_frame, image=photo, text="")
                    image_label.image = photo
                    image_label.pack(padx=10, pady=10)
                    
                    plot_name = os.path.basename(plot_file).replace('.png', '').replace('_', ' ').title()
                    name_label = ctk.CTkLabel(
                        plot_frame, 
                        text=plot_name,
                        font=ctk.CTkFont(size=14, weight="bold")
                    )
                    name_label.pack(pady=5)
                    
                    row += 1
                    
                except Exception as e:
                    error_label = ctk.CTkLabel(
                        self.shifts_main_frame,
                        text=f"Ошибка загрузки графика: {str(e)}",
                        text_color="red",
                        font=ctk.CTkFont(size=14)
                    )
                    error_label.grid(row=row, column=0, pady=5, padx=10)
                    row += 1
                    print(f"Ошибка при загрузке графика {plot_file}: {e}")
                
        self.status_label.configure(text="Анализ смен завершен")
        self.progress.set(1.0)
        self.enable_buttons()
    
    def analyze_workers(self):
        self.disable_buttons()
        self.status_label.configure(text="Анализ профиля работников...")
        self.progress.set(0.3)
        
        if hasattr(self, 'workers_message'):
            self.workers_message.destroy()
        
        thread = threading.Thread(target=self.analyze_workers_thread)
        thread.daemon = True
        thread.start()
        
    def analyze_workers_thread(self):
        try:
            results = self.analyzer.analyze_worker_profile(self.current_data)
            plots = self.plot_generator.create_worker_analysis_plots(results)
            self.all_plots['workers'] = plots
            
            self.after(0, lambda: self.display_worker_results(results, plots))
            self.after(0, self.update_dashboard)
            
        except Exception as e:
            error_message = f"Ошибка анализа работников: {str(e)}"
            self.after(0, lambda msg=error_message: self.show_error(msg))
            self.after(0, self.enable_buttons)
    
    def display_worker_results(self, results, plot_files):
        for widget in self.workers_main_frame.winfo_children():
            widget.destroy()
            
        row = 0
        
        if 'error' in results:
            error_label = ctk.CTkLabel(
                self.workers_main_frame,
                text=f"Ошибка анализа: {results['error']}",
                text_color="red",
                font=ctk.CTkFont(size=14)
            )
            error_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            self.enable_buttons()
            return
        
        if 'demography_impact' in results and results['demography_impact']:
            demo_label = ctk.CTkLabel(
                self.workers_main_frame,
                text="👥 Влияние демографии:",
                font=ctk.CTkFont(size=16, weight="bold")
            )
            demo_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
            for demo_type, impacts in results['demography_impact'].items():
                if impacts:
                    avg_success = sum(impacts.values()) / len(impacts)
                    demo_info = ctk.CTkLabel(
                        self.workers_main_frame,
                        text=f"{demo_type}: средний успех {avg_success:.2%}",
                        font=ctk.CTkFont(size=14)
                    )
                    demo_info.grid(row=row, column=0, sticky="w", pady=2, padx=20)
                    row += 1
        else:
            no_data_label = ctk.CTkLabel(
                self.workers_main_frame,
                text="Нет данных по демографии",
                font=ctk.CTkFont(size=14)
            )
            no_data_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
        if 'experience_impact' in results:
            exp_label = ctk.CTkLabel(
                self.workers_main_frame,
                text="📊 Влияние опыта:",
                font=ctk.CTkFont(size=16, weight="bold")
            )
            exp_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
            exp_data = results['experience_impact']
            if 'mean' in exp_data:
                success_1 = exp_data['mean'].get(True, 0)
                success_2 = exp_data['mean'].get(False, 0)
                
                exp_success = ctk.CTkLabel(
                    self.workers_main_frame,
                    text=f"После успешной 1-й смены: {success_1:.2%}",
                    font=ctk.CTkFont(size=14)
                )
                exp_success.grid(row=row, column=0, sticky="w", pady=2, padx=20)
                row += 1
                
                exp_fail = ctk.CTkLabel(
                    self.workers_main_frame,
                    text=f"После неуспешной 1-й смены: {success_2:.2%}",
                    font=ctk.CTkFont(size=14)
                )
                exp_fail.grid(row=row, column=0, sticky="w", pady=2, padx=20)
                row += 1
            
        for plot_file in plot_files:
            if os.path.exists(plot_file):
                try:
                    plot_frame = ctk.CTkFrame(self.workers_main_frame)
                    plot_frame.grid(row=row, column=0, pady=20, padx=10, sticky="w")
                    
                    image = Image.open(plot_file)
                    width, height = image.size
                    if width > 800:
                        ratio = 800 / width
                        new_width = 800
                        new_height = int(height * ratio)
                        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    photo = ImageTk.PhotoImage(image)
                    
                    image_label = ctk.CTkLabel(plot_frame, image=photo, text="")
                    image_label.image = photo
                    image_label.pack(padx=10, pady=10)
                    
                    plot_name = os.path.basename(plot_file).replace('.png', '').replace('_', ' ').title()
                    name_label = ctk.CTkLabel(
                        plot_frame, 
                        text=plot_name,
                        font=ctk.CTkFont(size=14, weight="bold")
                    )
                    name_label.pack(pady=5)
                    
                    row += 1
                    
                except Exception as e:
                    error_label = ctk.CTkLabel(
                        self.workers_main_frame,
                        text=f"Ошибка загрузки графика: {str(e)}",
                        text_color="red",
                        font=ctk.CTkFont(size=14)
                    )
                    error_label.grid(row=row, column=0, pady=5, padx=10)
                    row += 1
                    print(f"Ошибка при загрузке графика {plot_file}: {e}")
                
        self.status_label.configure(text="Анализ работников завершен")
        self.progress.set(1.0)
        self.enable_buttons()
    
    def analyze_cohorts(self):
        self.disable_buttons()
        self.status_label.configure(text="Когортный анализ...")
        self.progress.set(0.3)
        
        if hasattr(self, 'cohorts_message'):
            self.cohorts_message.destroy()
        
        thread = threading.Thread(target=self.analyze_cohorts_thread)
        thread.daemon = True
        thread.start()
        
    def analyze_cohorts_thread(self):
        try:
            results = self.analyzer.analyze_cohort_retention(self.current_data)
            plots = self.plot_generator.create_cohort_analysis_plots(results)
            self.all_plots['cohorts'] = plots
            
            self.after(0, lambda: self.display_cohort_results(results, plots))
            self.after(0, self.update_dashboard)
            
        except Exception as e:
            error_message = f"Ошибка когортного анализа: {str(e)}"
            self.after(0, lambda msg=error_message: self.show_error(msg))
            self.after(0, self.enable_buttons)
    
    def display_cohort_results(self, results, plot_files):
        for widget in self.cohorts_main_frame.winfo_children():
            widget.destroy()
            
        row = 0
        
        if 'error' in results:
            error_label = ctk.CTkLabel(
                self.cohorts_main_frame,
                text=f"Ошибка анализа: {results['error']}",
                text_color="red",
                font=ctk.CTkFont(size=14)
            )
            error_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            self.enable_buttons()
            return
            
        if 'info' in results:
            info_label = ctk.CTkLabel(
                self.cohorts_main_frame,
                text=f"Информация: {results['info']}",
                text_color="orange",
                font=ctk.CTkFont(size=14)
            )
            info_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            self.enable_buttons()
            return
        
        retention_label = ctk.CTkLabel(
            self.cohorts_main_frame,
            text="📈 Анализ удержания:",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        retention_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
        row += 1
        
        if 'avg_retention' in results:
            retention_info = ctk.CTkLabel(
                self.cohorts_main_frame,
                text=f"Среднее удержание: {results['avg_retention']:.2%}",
                font=ctk.CTkFont(size=14)
            )
            retention_info.grid(row=row, column=0, sticky="w", pady=5, padx=20)
            row += 1
            
            if 'cohort_details' in results:
                details = results['cohort_details']
                details_info = ctk.CTkLabel(
                    self.cohorts_main_frame,
                    text=f"Проанализировано когорт: {details['total_cohorts']} (пользователей: {details['min_users']}-{details['max_users']})",
                    font=ctk.CTkFont(size=14)
                )
                details_info.grid(row=row, column=0, sticky="w", pady=2, padx=20)
                row += 1
        else:
            no_retention_label = ctk.CTkLabel(
                self.cohorts_main_frame,
                text="Нет данных по удержанию",
                font=ctk.CTkFont(size=14)
            )
            no_retention_label.grid(row=row, column=0, sticky="w", pady=5, padx=20)
            row += 1
        
        if 'time_to_second_shift' in results:
            time_label = ctk.CTkLabel(
                self.cohorts_main_frame,
                text="⏰ Время до следующей смены:",
                font=ctk.CTkFont(size=16, weight="bold")
            )
            time_label.grid(row=row, column=0, sticky="w", pady=10, padx=10)
            row += 1
            
            time_data = results['time_to_second_shift']
            time_info = ctk.CTkLabel(
                self.cohorts_main_frame,
                text=f"Среднее: {time_data['mean']:.1f} дней, Медиана: {time_data['median']:.1f} дней",
                font=ctk.CTkFont(size=14)
            )
            time_info.grid(row=row, column=0, sticky="w", pady=2, padx=20)
            row += 1
        
        for plot_file in plot_files:
            if os.path.exists(plot_file):
                try:
                    plot_frame = ctk.CTkFrame(self.cohorts_main_frame)
                    plot_frame.grid(row=row, column=0, pady=20, padx=10, sticky="w")
                    
                    image = Image.open(plot_file)
                    width, height = image.size
                    if width > 800:
                        ratio = 800 / width
                        new_width = 800
                        new_height = int(height * ratio)
                        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    photo = ImageTk.PhotoImage(image)
                    
                    image_label = ctk.CTkLabel(plot_frame, image=photo, text="")
                    image_label.image = photo
                    image_label.pack(padx=10, pady=10)
                    
                    plot_name = os.path.basename(plot_file).replace('.png', '').replace('_', ' ').title()
                    name_label = ctk.CTkLabel(
                        plot_frame, 
                        text=plot_name,
                        font=ctk.CTkFont(size=14, weight="bold")
                    )
                    name_label.pack(pady=5)
                    
                    row += 1
                    
                except Exception as e:
                    error_label = ctk.CTkLabel(
                        self.cohorts_main_frame,
                        text=f"Ошибка загрузки графика: {str(e)}",
                        text_color="red",
                        font=ctk.CTkFont(size=14)
                    )
                    error_label.grid(row=row, column=0, pady=5, padx=10)
                    row += 1
                    print(f"Ошибка при загрузке графика {plot_file}: {e}")
                
        self.status_label.configure(text="Когортный анализ завершен")
        self.progress.set(1.0)
        self.enable_buttons()
    
    def generate_full_report(self):
        self.disable_buttons()
        self.status_label.configure(text="Генерация полного отчета...")
        self.progress.set(0.2)
        
        thread = threading.Thread(target=self.generate_full_report_thread)
        thread.daemon = True
        thread.start()
        
    def generate_full_report_thread(self):
        try:
            fill_rate_results = self.analyzer.analyze_fill_rate(self.current_data)
            shift_results = self.analyzer.analyze_shift_characteristics(self.current_data)
            worker_results = self.analyzer.analyze_worker_profile(self.current_data)
            cohort_results = self.analyzer.analyze_cohort_retention(self.current_data)
            
            full_report = self.analyzer.generate_comprehensive_report(
                fill_rate_results, shift_results, worker_results, cohort_results, self.all_plots
            )
            
            self.after(0, lambda: self.display_full_report(full_report))
            
        except Exception as e:
            error_message = f"Ошибка генерации отчета: {str(e)}"
            self.after(0, lambda msg=error_message: self.show_error(msg))
            self.after(0, self.enable_buttons)
    
    def display_full_report(self, report):
        if hasattr(self, 'results_message'):
            self.results_message.destroy()
            
        self.results_text.delete("1.0", "end")
        self.results_text.insert("1.0", report)
        self.tabview.set("📋 Результаты")
        
        self.status_label.configure(text="Полный отчет сгенерирован")
        self.progress.set(1.0)
        self.enable_buttons()
    
    def update_dashboard(self):
        if hasattr(self, 'dashboard_message'):
            self.dashboard_message.destroy()
        
        for widget in self.dashboard_grid_frame.winfo_children():
            widget.destroy()
        
        all_plot_files = []
        for plot_files in self.all_plots.values():
            all_plot_files.extend(plot_files)
        
        if not all_plot_files:
            no_plots_label = ctk.CTkLabel(
                self.dashboard_grid_frame,
                text="📊 Графики еще не созданы\n\nПроведите анализы на соответствующих вкладках",
                font=ctk.CTkFont(size=14),
                text_color="gray"
            )
            no_plots_label.grid(row=0, column=0, columnspan=2, pady=50)
            return
        
        row, col = 0, 0
        max_cols = 2
        
        for plot_file in all_plot_files:
            if os.path.exists(plot_file):
                try:
                    plot_frame = ctk.CTkFrame(self.dashboard_grid_frame)
                    plot_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
                    
                    image = Image.open(plot_file)
                    width, height = image.size
                    if width > 500:
                        ratio = 500 / width
                        new_width = 500
                        new_height = int(height * ratio)
                        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    photo = ImageTk.PhotoImage(image)
                    
                    image_label = ctk.CTkLabel(plot_frame, image=photo, text="")
                    image_label.image = photo
                    image_label.pack(padx=10, pady=10)
                    
                    filename = os.path.basename(plot_file)
                    name_label = ctk.CTkLabel(
                        plot_frame, 
                        text=filename.replace('.png', '').replace('_', ' ').title(),
                        font=ctk.CTkFont(size=12, weight="bold")
                    )
                    name_label.pack(pady=5)
                    
                    col += 1
                    if col >= max_cols:
                        col = 0
                        row += 1
                        
                except Exception as e:
                    print(f"Ошибка загрузки графика на дашборд: {e}")
        
        if all_plot_files:
            self.export_plots_btn.configure(state="normal")
            self.refresh_dashboard_btn.configure(state="normal")
    
    def export_plots(self):
        if not any(plots for plots in self.all_plots.values()):
            self.show_error("Нет графиков для экспорта")
            return
            
        folder_path = filedialog.askdirectory(title="Выберите папку для сохранения графиков")
        if folder_path:
            self.status_label.configure(text="Экспорт графиков...")
            self.progress.set(0.5)
            
            thread = threading.Thread(target=self.export_plots_thread, args=(folder_path,))
            thread.daemon = True
            thread.start()
    
    def export_plots_thread(self, folder_path):
        try:
            exported_count = 0
            for analysis_type, plot_files in self.all_plots.items():
                for plot_file in plot_files:
                    if os.path.exists(plot_file):
                        filename = os.path.basename(plot_file)
                        new_path = os.path.join(folder_path, f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}")
                        
                        import shutil
                        shutil.copy2(plot_file, new_path)
                        exported_count += 1
            
            self.after(0, lambda: self.status_label.configure(text=f"Экспортировано {exported_count} графиков"))
            self.after(0, lambda: self.progress.set(1.0))
            
        except Exception as e:
            error_message = f"Ошибка экспорта графиков: {str(e)}"
            self.after(0, lambda msg=error_message: self.show_error(msg))
    
    def export_results(self):
        if not hasattr(self, 'current_data') or self.current_data is None:
            self.show_error("Сначала загрузите данные")
            return
            
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv"), ("Text files", "*.txt")]
        )
        
        if file_path:
            self.disable_buttons()
            self.status_label.configure(text="Экспорт результатов...")
            self.progress.set(0.5)
            
            thread = threading.Thread(target=self.export_results_thread, args=(file_path,))
            thread.daemon = True
            thread.start()
    
    def export_results_thread(self, file_path):
        try:
            fill_rate_results = self.analyzer.analyze_fill_rate(self.current_data)
            shift_results = self.analyzer.analyze_shift_characteristics(self.current_data)
            worker_results = self.analyzer.analyze_worker_profile(self.current_data)
            cohort_results = self.analyzer.analyze_cohort_retention(self.current_data)
            
            self.analyzer.export_all_results(
                self.current_data, 
                file_path,
                fill_rate_results,
                shift_results,
                worker_results, 
                cohort_results
            )
            
            self.after(0, lambda: self.status_label.configure(text="Результаты экспортированы"))
            self.after(0, lambda: self.progress.set(1.0))
            self.after(0, self.enable_buttons)
            
        except Exception as e:
            error_message = f"Ошибка экспорта: {str(e)}"
            self.after(0, lambda msg=error_message: self.show_error(msg))
            self.after(0, self.enable_buttons)
    
    def show_error(self, message):
        error_window = ctk.CTkToplevel(self)
        error_window.title("Ошибка")
        error_window.geometry("600x400")
        error_window.transient(self)
        error_window.grab_set()
        
        title_label = ctk.CTkLabel(error_window, text="Произошла ошибка", 
                                  font=ctk.CTkFont(size=16, weight="bold"))
        title_label.pack(pady=10, padx=20)
        
        error_text = ctk.CTkTextbox(error_window, wrap="word", height=300)
        error_text.pack(fill="both", expand=True, padx=20, pady=10)
        error_text.insert("1.0", message)
        error_text.configure(state="disabled")
        
        close_btn = ctk.CTkButton(error_window, text="Закрыть", 
                                 command=error_window.destroy)
        close_btn.pack(pady=10)
        
        self.status_label.configure(text="Ошибка")
        self.progress.set(0)
        self.enable_buttons()