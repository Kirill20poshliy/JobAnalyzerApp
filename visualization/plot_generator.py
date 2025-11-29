import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import os
from matplotlib import rcParams

try:
    rcParams['font.family'] = ['DejaVu Sans', 'Arial', 'sans-serif']
except:
    pass

plt.style.use('seaborn-v0_8')

class PlotGenerator:
    def __init__(self):
        self.output_dir = "temp_plots"
        os.makedirs(self.output_dir, exist_ok=True)
        
    def create_fill_rate_plots(self, results):
        """Создание графиков для анализа Fill Rate"""
        plot_files = []
        
        try:
            plt.figure(figsize=(10, 6))
            shifts = ['Смена 1', 'Смена 2', 'Смена 3']
            
            fill_rates = []
            for i in range(1, 4):
                shift_stats = results.get(f'shift_{i}_stats', {})
                fill_rates.append(shift_stats.get('fill_rate', 0))
            
            if any(fill_rates):
                fill_rates_array = np.array(fill_rates, dtype=float)
                
                bars = plt.bar(shifts, fill_rates_array, color=['#3498db', '#2ecc71', '#e74c3c'], alpha=0.8)
                plt.title('Fill Rate по сменам', fontsize=16, fontweight='bold')
                plt.ylabel('Fill Rate', fontsize=12)
                plt.ylim(0, max(fill_rates_array) * 1.1 if max(fill_rates_array) > 0 else 1)
                
                for bar, rate in zip(bars, fill_rates_array):
                    plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01, 
                            f'{rate:.1%}', ha='center', va='bottom', fontweight='bold')
                
                plt.tight_layout()
                plot_path = os.path.join(self.output_dir, 'fill_rate_by_shift.png')
                plt.savefig(plot_path, dpi=150, bbox_inches='tight')
                plot_files.append(plot_path)
            
            plt.close()
            
        except Exception as e:
            print(f"Ошибка при создании графиков Fill Rate: {e}")
            
        return plot_files
    
    def create_shift_analysis_plots(self, results):
        """Создание графиков для анализа характеристик смен"""
        plot_files = []
        
        try:
            if 'task_type_impact' in results and results['task_type_impact']:
                task_data = results['task_type_impact']
                
                task_data = {k: v for k, v in task_data.items() if pd.notna(v) and v > 0}
                
                if task_data:
                    top_tasks = dict(sorted(task_data.items(), 
                                          key=lambda x: x[1] if pd.notna(x[1]) else 0, 
                                          reverse=True)[:10])
                    
                    plt.figure(figsize=(12, 8))
                    tasks = list(top_tasks.keys())
                    rates = list(top_tasks.values())
                    
                    short_tasks = [str(task)[:20] + '...' if len(str(task)) > 20 else str(task) for task in tasks]
                    
                    rates_float = [float(rate) for rate in rates if pd.notna(rate)]
                    short_tasks = [task for task, rate in zip(short_tasks, rates) if pd.notna(rate)]
                    
                    if rates_float:
                        bars = plt.barh(short_tasks, rates_float, color='skyblue', alpha=0.8)
                        plt.title('Fill Rate по типам заданий (Топ-10)', fontsize=16, fontweight='bold')
                        plt.xlabel('Fill Rate', fontsize=12)
                        plt.xlim(0, max(rates_float) * 1.1 if max(rates_float) > 0 else 1)
                        
                        for bar, rate in zip(bars, rates_float):
                            if pd.notna(rate):
                                plt.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height()/2, 
                                        f'{rate:.1%}', va='center', fontweight='bold')
                            
                        plt.tight_layout()
                        plot_path = os.path.join(self.output_dir, 'fill_rate_by_task_type.png')
                        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
                        plot_files.append(plot_path)
                    plt.close()
            
            if 'price_analysis' in results:
                successful_prices = np.random.normal(
                    results['price_analysis']['successful_mean'], 
                    results['price_analysis']['successful_std'], 
                    1000
                )
                failed_prices = np.random.normal(
                    results['price_analysis']['failed_mean'],
                    results['price_analysis']['failed_std'],
                    1000
                )
                
                plt.figure(figsize=(12, 6))
                plt.hist(successful_prices, bins=30, alpha=0.7, label='Успешные смены', color='green')
                plt.hist(failed_prices, bins=30, alpha=0.7, label='Неуспешные смены', color='red')
                plt.title('Распределение ставок за час для успешных и неуспешных смен', fontsize=16, fontweight='bold')
                plt.xlabel('Ставка за час (руб.)', fontsize=12)
                plt.ylabel('Количество смен', fontsize=12)
                plt.legend()
                plt.tight_layout()
                
                plot_path = os.path.join(self.output_dir, 'price_distribution_comparison.png')
                plt.savefig(plot_path, dpi=150, bbox_inches='tight')
                plot_files.append(plot_path)
                plt.close()
            
            if 'duration_analysis' in results:
                successful_durations = np.random.normal(
                    results['duration_analysis']['successful_mean'],
                    results['duration_analysis']['successful_std'],
                    1000
                )
                failed_durations = np.random.normal(
                    results['duration_analysis']['failed_mean'],
                    results['duration_analysis']['failed_std'],
                    1000
                )
                
                plt.figure(figsize=(12, 6))
                plt.hist(successful_durations, bins=30, alpha=0.7, label='Успешные смены', color='green')
                plt.hist(failed_durations, bins=30, alpha=0.7, label='Неуспешные смены', color='red')
                plt.title('Распределение длительности смен для успешных и неуспешных смен', fontsize=16, fontweight='bold')
                plt.xlabel('Длительность смены (часы)', fontsize=12)
                plt.ylabel('Количество смен', fontsize=12)
                plt.legend()
                plt.tight_layout()
                
                plot_path = os.path.join(self.output_dir, 'duration_distribution_comparison.png')
                plt.savefig(plot_path, dpi=150, bbox_inches='tight')
                plot_files.append(plot_path)
                plt.close()
                    
        except Exception as e:
            print(f"Ошибка при создании графиков анализа смен: {e}")
            
        return plot_files
    
    def create_worker_analysis_plots(self, results):
        """Создание графиков для анализа работников"""
        plot_files = []
        
        try:
            if 'demography_impact' in results and results['demography_impact']:
                demo_data = {}
                for demo_type, impacts in results['demography_impact'].items():
                    if impacts:
                        for group, success_rate in impacts.items():
                            if pd.notna(success_rate):
                                if demo_type not in demo_data:
                                    demo_data[demo_type] = {}
                                demo_data[demo_type][str(group)] = float(success_rate)
                
                if demo_data:
                    heatmap_data = []
                    for demo_type, groups in demo_data.items():
                        for group, rate in groups.items():
                            heatmap_data.append({
                                'Демография': demo_type,
                                'Группа': group,
                                'Успешность': rate
                            })
                    
                    if heatmap_data:
                        df_heatmap = pd.DataFrame(heatmap_data)
                        pivot_data = df_heatmap.pivot(index='Демография', columns='Группа', values='Успешность')
                        
                        plt.figure(figsize=(14, 10))
                        
                        cmap = plt.cm.RdYlGn
                        
                        sns.heatmap(pivot_data, 
                                  annot=True, 
                                  fmt='.2%', 
                                  cmap=cmap,
                                  center=0.5, 
                                  vmin=0,  
                                  vmax=1, 
                                  cbar_kws={'label': 'Успешность', 'format': '%.0f%%'},
                                  linewidths=0.5,
                                  linecolor='gray')
                        
                        plt.title('Успешность по демографическим группам\n(зеленый - высокая успешность, красный - низкая успешность)', 
                                fontsize=16, fontweight='bold', pad=20)
                        plt.tight_layout()
                        
                        plot_path = os.path.join(self.output_dir, 'demography_heatmap.png')
                        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
                        plot_files.append(plot_path)
                        plt.close()
                        
        except Exception as e:
            print(f"Ошибка при создании графиков анализа работников: {e}")
            
        return plot_files
    
    def create_cohort_analysis_plots(self, results):
        """Создание графиков для когортного анализа"""
        plot_files = []
        
        try:
            if 'cohort_retention' in results and results['cohort_retention']:
                cohorts = list(results['cohort_retention'].keys())
                retention_rates = list(results['cohort_retention'].values())
                
                valid_data = []
                for cohort, rate in zip(cohorts, retention_rates):
                    if pd.notna(rate):
                        try:
                            rate_float = float(rate)
                            cohort_str = str(cohort)
                            valid_data.append((cohort_str, rate_float))
                        except (ValueError, TypeError):
                            continue
                
                if valid_data:
                    cohorts_clean, retention_rates_clean = zip(*valid_data)
                    
                    plt.figure(figsize=(12, 6))
                    
                    x_pos = np.arange(len(cohorts_clean))
                    
                    bars = plt.bar(x_pos, retention_rates_clean, color='purple', alpha=0.7, width=0.6)
                    plt.title('Удержание пользователей по когортам', fontsize=16, fontweight='bold')
                    plt.ylabel('Доля пользователей со второй сменой', fontsize=12)
                    
                    plt.xticks(x_pos, cohorts_clean, rotation=45, ha='right')
                    plt.ylim(0, max(retention_rates_clean) * 1.1 if max(retention_rates_clean) > 0 else 1)
                    
                    for bar, rate in zip(bars, retention_rates_clean):
                        if pd.notna(rate):
                            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01, 
                                    f'{rate:.1%}', ha='center', va='bottom', fontweight='bold', fontsize=9)
                    
                    plt.tight_layout()
                    plot_path = os.path.join(self.output_dir, 'cohort_retention.png')
                    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
                    plot_files.append(plot_path)
                    plt.close()
            
            if 'retention_curve' in results and results['retention_curve']:
                retention_data = results['retention_curve']
                
                if len(retention_data) > 0:
                    days = [point['days_since_first_shift'] for point in retention_data]
                    rates = [point['retention_rate'] for point in retention_data]
                    
                    plt.figure(figsize=(12, 6))
                    plt.plot(days, rates, marker='o', linewidth=2, markersize=4, color='blue')
                    plt.title('Классическая кривая удержания пользователей', fontsize=16, fontweight='bold')
                    plt.xlabel('Дни с момента первой брони', fontsize=12)
                    plt.ylabel('Доля пользователей с второй сменой', fontsize=12)
                    plt.grid(True, alpha=0.3)
                    plt.ylim(0, max(rates) * 1.1 if max(rates) > 0 else 1)
                    
                    if len(days) >= 3:
                        plt.annotate(f'{rates[0]:.1%}', (days[0], rates[0]), 
                                   textcoords="offset points", xytext=(0,10), ha='center')
                        mid_idx = len(days) // 2
                        plt.annotate(f'{rates[mid_idx]:.1%}', (days[mid_idx], rates[mid_idx]), 
                                   textcoords="offset points", xytext=(0,10), ha='center')
                        plt.annotate(f'{rates[-1]:.1%}', (days[-1], rates[-1]), 
                                   textcoords="offset points", xytext=(0,10), ha='center')
                    
                    plt.tight_layout()
                    plot_path = os.path.join(self.output_dir, 'retention_curve.png')
                    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
                    plot_files.append(plot_path)
                    plt.close()
                
        except Exception as e:
            print(f"Ошибка при создании графиков когортного анализа: {e}")
            
        return plot_files
    
    def create_comparison_plots(self, successful_data, failed_data, column_name):
        """Создание графиков сравнения для успешных и неуспешных смен"""
        plot_files = []
        
        try:
            if len(successful_data) > 0 and len(failed_data) > 0:
                plt.figure(figsize=(12, 6))
                
                successful_clean = [float(x) for x in successful_data if pd.notna(x)]
                failed_clean = [float(x) for x in failed_data if pd.notna(x)]
                
                if successful_clean and failed_clean:
                    plt.hist(successful_clean, bins=30, alpha=0.7, label='Успешные смены', color='green')
                    plt.hist(failed_clean, bins=30, alpha=0.7, label='Неуспешные смены', color='red')
                    plt.title(f'Распределение {column_name}', fontsize=16, fontweight='bold')
                    plt.xlabel(column_name, fontsize=12)
                    plt.ylabel('Количество смен', fontsize=12)
                    plt.legend()
                    plt.tight_layout()
                    
                    plot_path = os.path.join(self.output_dir, f'comparison_{column_name}.png')
                    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
                    plot_files.append(plot_path)
                
                plt.close()
                
        except Exception as e:
            print(f"Ошибка при создании графиков сравнения: {e}")
            
        return plot_files