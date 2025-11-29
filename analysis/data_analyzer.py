import pandas as pd
import numpy as np
from scipy import stats
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class DataAnalyzer:
    def __init__(self):
        pass
    
    def load_data(self, file_path):
        try:
            print(f"Загрузка файла: {file_path}")
            
            df_test = pd.read_csv(file_path, nrows=10)
            print(f"Столбцы в файле: {list(df_test.columns)}")
            
            column_analysis = {}
            for col in df_test.columns:
                col_lower = col.lower()
                unique_count = df_test[col].nunique()
                na_count = df_test[col].isna().sum()
                dtype = df_test[col].dtype
                
                column_analysis[col] = {
                    'dtype': dtype,
                    'unique_count': unique_count,
                    'na_count': na_count,
                    'sample_values': df_test[col].head(3).tolist()
                }
                
                print(f"  {col}: {dtype}, уникальных: {unique_count}, пропусков: {na_count}")
            
            dtype_strategy = {}
            date_columns = []
            
            for col, analysis in column_analysis.items():
                col_lower = col.lower()
                
                if any(time_word in col_lower for time_word in ['time', 'dttm', 'date']):
                    date_columns.append(col)
                    continue
                
                elif any(flg_word in col_lower for flg_word in ['flg', 'flag', 'is_', '_flg']):
                    dtype_strategy[col] = 'object'
                
                elif col.startswith('job_done_'):
                    dtype_strategy[col] = 'object'
                
                elif analysis['dtype'] == 'object' and analysis['unique_count'] < 100:
                    dtype_strategy[col] = 'category'
                
                elif analysis['dtype'] in ['int64', 'float64']:
                    if 'price' in col_lower or 'income' in col_lower:
                        dtype_strategy[col] = 'float32'
                    elif 'frequency' in col_lower or 'quantity' in col_lower:
                        dtype_strategy[col] = 'float32'
                    elif 'duration' in col_lower:
                        dtype_strategy[col] = 'float32'
            
            print(f"Колонки с датами: {date_columns}")
            
            df = pd.read_csv(
                file_path,
                dtype=dtype_strategy,
                parse_dates=date_columns,
                infer_datetime_format=True,
                low_memory=False,
                na_values=['', 'NULL', 'null', 'NaN', 'N/A', 'NA', 'none', 'None'],
                keep_default_na=True
            )
            
            print(f"Успешно загружено: {df.shape[0]} строк, {df.shape[1]} столбцов")
            
            df = self._postprocess_data(df)
            
            required_cols = ['shift_booked_time_1']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                print(f"ВНИМАНИЕ: Отсутствуют ключевые колонки: {missing_cols}")
            
            self._analyze_missing_values(df)
            
            print(f"Финальный объем памяти: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
            
            return df
            
        except Exception as e:
            print(f"Ошибка при загрузке данных: {str(e)}")
            import traceback
            print(f"Детали ошибки: {traceback.format_exc()}")
            raise
    
    def _postprocess_data(self, df):
        print("Постобработка данных...")
        
        for col in df.columns:
            col_lower = col.lower()
            original_dtype = df[col].dtype
            na_count = df[col].isna().sum()
            
            if any(flg_word in col_lower for flg_word in ['flg', 'flag', 'is_', '_flg']) or col.startswith('job_done_'):
                print(f"Обработка булевой колонки {col} (пропусков: {na_count})")
                df[col] = self._safe_convert_to_bool(df[col])
            
            elif df[col].dtype in ['float32', 'float64', 'int64', 'int32']:
                if na_count > 0:
                    print(f"Заполнение пропусков в числовой колонке {col}: {na_count} пропусков")
                    if df[col].notna().sum() > 0:
                        median_val = df[col].median()
                        df[col] = df[col].fillna(median_val)
                    else:
                        df[col] = df[col].fillna(0)
            
            elif df[col].dtype.name == 'category':
                if na_count > 0:
                    print(f"Заполнение пропусков в категориальной колонке {col}: {na_count} пропусков")
                    if 'Unknown' not in df[col].cat.categories:
                        df[col] = df[col].cat.add_categories(['Unknown'])
                    df[col] = df[col].fillna('Unknown')
            
            elif df[col].dtype == 'object':
                if na_count > 0:
                    print(f"Заполнение пропусков в строковой колонке {col}: {na_count} пропусков")
                    df[col] = df[col].fillna('Unknown')
                
                if df[col].nunique() / len(df) < 0.3:
                    df[col] = df[col].astype('category')
        
        return df
    
    def _safe_convert_to_bool(self, series):
        str_series = series.astype(str)
        
        true_values = ['true', '1', '1.0', 'yes', 'y', 't', 'да', 'д']
        false_values = ['false', '0', '0.0', 'no', 'n', 'f', 'нет', 'н']
        
        mapping = {}
        for val in true_values:
            mapping[val] = True
            mapping[val.upper()] = True
        for val in false_values:
            mapping[val] = False
            mapping[val.upper()] = False
        
        result = []
        for val in str_series:
            if pd.isna(val) or val == 'nan' or val == 'None' or val == 'unknown':
                result.append(False)
            else:
                result.append(mapping.get(val.lower(), False))
        
        return pd.Series(result, index=series.index, dtype=bool)
    
    def _analyze_missing_values(self, df):
        print("\nАнализ пропущенных значений после обработки:")
        total_rows = len(df)
        
        missing_analysis = []
        for col in df.columns:
            na_count = df[col].isna().sum()
            if na_count > 0:
                missing_analysis.append((col, na_count, na_count/total_rows))
        
        if missing_analysis:
            print("Колонки с пропусками после обработки:")
            for col, count, ratio in sorted(missing_analysis, key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {col}: {count} пропусков ({ratio:.2%})")
        else:
            print("  Все пропуски обработаны")
    
    def analyze_fill_rate(self, df):
        results = {}
        
        try:
            total_completed = 0
            total_booked = 0
            
            for i in range(1, 4):
                shift_col = f'job_done_{i}'
                booked_col = f'shift_booked_time_{i}'
                
                if shift_col not in df.columns or booked_col not in df.columns:
                    print(f"Предупреждение: отсутствуют колонки для смены {i}")
                    results[f'shift_{i}_stats'] = {
                        'total': 0,
                        'completed': 0,
                        'fill_rate': 0
                    }
                    continue
                
                booked_mask = df[booked_col].notna()
                booked_shifts = df[booked_mask]
                
                if len(booked_shifts) == 0:
                    fill_rate = 0
                    total_booked_shift = 0
                    total_completed_shift = 0
                else:
                    completed_shifts = booked_shifts[booked_shifts[shift_col] == True]
                    
                    total_booked_shift = len(booked_shifts)
                    total_completed_shift = len(completed_shifts)
                    
                    fill_rate = total_completed_shift / total_booked_shift if total_booked_shift > 0 else 0
                
                results[f'shift_{i}_stats'] = {
                    'total': total_booked_shift,
                    'completed': total_completed_shift,
                    'fill_rate': fill_rate
                }
                
                total_completed += total_completed_shift
                total_booked += total_booked_shift
            
            results['total_fill_rate'] = total_completed / total_booked if total_booked > 0 else 0
            results['shift_fill_rates'] = [results.get(f'shift_{i}_stats', {}).get('fill_rate', 0) for i in range(1, 4)]
            
            results['general_formulas'] = {
                'total_fill_rate': 'Общий Fill Rate = Σ(Завершенные смены) / Σ(Забронированные смены)',
                'shift_fill_rate': 'Fill Rate смены = Завершенные смены / Забронированные смены',
                'statistical_test': 'χ²-тест для таблицы сопряженности завершенных/незавершенных смен по сменам'
            }
            
            results['specific_calculations'] = {
                'total_fill_rate': f'Общий Fill Rate = {total_completed:,} / {total_booked:,} = {results["total_fill_rate"]:.2%}'
            }
            
            for i in range(1, 4):
                stats = results.get(f'shift_{i}_stats', {})
                completed = stats.get('completed', 0)
                total = stats.get('total', 0)
                fill_rate = stats.get('fill_rate', 0)
                results[f'shift_{i}_calculation'] = f'Fill Rate смены {i} = {completed:,} / {total:,} = {fill_rate:.2%}'
            
            self._calculate_statistical_significance(results)
                
        except Exception as e:
            print(f"Ошибка в analyze_fill_rate: {str(e)}")
            results['error'] = f"Ошибка анализа: {str(e)}"
            
        return results
    
    def _calculate_statistical_significance(self, results):
        shift_stats = [results.get(f'shift_{i}_stats', {}) for i in range(1, 4)]
        valid_stats = [stats for stats in shift_stats if stats.get('total', 0) >= 10]
        
        if len(valid_stats) >= 2:
            try:
                contingency_table = [
                    [stats.get('completed', 0), stats.get('total', 0) - stats.get('completed', 0)]
                    for stats in valid_stats
                ]
                
                if any(cell > 0 for row in contingency_table for cell in row):
                    chi2, p_value, dof, expected = stats.chi2_contingency(contingency_table)
                    results['statistical_test'] = f"χ²={chi2:.3f}, p-value={p_value:.3f}"
                    results['is_significant'] = p_value < 0.05
                else:
                    results['statistical_test'] = "Недостаточно данных для теста (нулевая таблица)"
                    results['is_significant'] = False
                    
            except Exception as e:
                results['statistical_test'] = f"Ошибка теста: {str(e)}"
                results['is_significant'] = False
        else:
            results['statistical_test'] = "Недостаточно данных для статистического теста"
            results['is_significant'] = False
    
    def analyze_shift_characteristics(self, df):
        results = {}
        
        try:
            all_shifts = []
            
            for i in range(1, 4):
                booked_col = f'shift_booked_time_{i}'
                job_col = f'job_done_{i}'
                
                if booked_col not in df.columns or job_col not in df.columns:
                    continue
                    
                shift_mask = df[booked_col].notna()
                shift_data = df[shift_mask].copy()
                
                if len(shift_data) == 0:
                    continue
                    
                shift_columns = {}
                columns_to_get = [
                    (f'job_done_{i}', 'job_done'),
                    (f'task_type_{i}', 'task_type'),
                    (f'task_group_{i}', 'task_group'),
                    (f'shift_price_per_hour_{i}', 'price_per_hour'),
                    (f'shift_duration_{i}', 'duration'),
                    (f'shift_region_{i}', 'region')
                ]
                
                for old_col, new_col in columns_to_get:
                    if old_col in shift_data.columns:
                        shift_columns[old_col] = new_col
                
                if shift_columns:
                    shift_data = shift_data[list(shift_columns.keys())].rename(columns=shift_columns)
                    
                    required_cols = ['job_done']
                    shift_data = shift_data.dropna(subset=required_cols)
                    
                    if len(shift_data) > 0:
                        all_shifts.append(shift_data)
            
            if not all_shifts:
                results['info'] = "Нет данных о завершенных сменах для анализа"
                return results
                
            combined_shifts = pd.concat(all_shifts, ignore_index=True)
            
            if 'task_type' in combined_shifts.columns:
                task_data = combined_shifts[combined_shifts['task_type'].notna()]
                if len(task_data) > 0:
                    task_success = task_data.groupby('task_type')['job_done'].agg(['mean', 'count'])
                    task_success = task_success[task_success['count'] >= 5]
                    if len(task_success) > 0:
                        results['task_type_impact'] = task_success['mean'].to_dict()
            
            if 'price_per_hour' in combined_shifts.columns:
                price_data = combined_shifts[combined_shifts['price_per_hour'].notna()]
                if len(price_data) > 0:
                    successful_shifts = price_data[price_data['job_done'] == True]
                    failed_shifts = price_data[price_data['job_done'] == False]
                    
                    results['price_analysis'] = {
                        'successful_mean': successful_shifts['price_per_hour'].mean() if len(successful_shifts) > 0 else 0,
                        'failed_mean': failed_shifts['price_per_hour'].mean() if len(failed_shifts) > 0 else 0,
                        'successful_std': successful_shifts['price_per_hour'].std() if len(successful_shifts) > 0 else 0,
                        'failed_std': failed_shifts['price_per_hour'].std() if len(failed_shifts) > 0 else 0,
                        'successful_count': len(successful_shifts),
                        'failed_count': len(failed_shifts)
                    }
            
            if 'duration' in combined_shifts.columns:
                duration_data = combined_shifts[combined_shifts['duration'].notna()]
                if len(duration_data) > 0:
                    successful_shifts = duration_data[duration_data['job_done'] == True]
                    failed_shifts = duration_data[duration_data['job_done'] == False]
                    
                    results['duration_analysis'] = {
                        'successful_mean': successful_shifts['duration'].mean() if len(successful_shifts) > 0 else 0,
                        'failed_mean': failed_shifts['duration'].mean() if len(failed_shifts) > 0 else 0,
                        'successful_std': successful_shifts['duration'].std() if len(successful_shifts) > 0 else 0,
                        'failed_std': failed_shifts['duration'].std() if len(failed_shifts) > 0 else 0,
                        'successful_count': len(successful_shifts),
                        'failed_count': len(failed_shifts)
                    }
            
            results['general_formulas'] = {
                'task_type_success': 'Успешность типа задания = Σ(Успешные смены типа) / Σ(Все смены типа)',
                'price_mean': 'Средняя ставка = Σ(Ставки) / n',
                'price_std': 'Стандартное отклонение = √[Σ(Ставка - Средняя)² / (n-1)]',
                'duration_mean': 'Средняя длительность = Σ(Длительности) / n'
            }
            
            results['specific_calculations'] = {}
            
            if 'task_type_impact' in results and results['task_type_impact']:
                for task_type, fill_rate in list(results['task_type_impact'].items())[:3]:
                    results['specific_calculations'][f'task_type_{task_type}'] = f'Успешность "{task_type}" = {fill_rate:.2%}'
            
            if 'price_analysis' in results:
                price_data = results['price_analysis']
                results['specific_calculations']['price_successful'] = f'Средняя ставка успешных = {price_data["successful_mean"]:.2f} ± {price_data["successful_std"]:.2f} руб.'
                results['specific_calculations']['price_failed'] = f'Средняя ставка неуспешных = {price_data["failed_mean"]:.2f} ± {price_data["failed_std"]:.2f} руб.'
            
            if 'duration_analysis' in results:
                duration_data = results['duration_analysis']
                results['specific_calculations']['duration_successful'] = f'Средняя длительность успешных = {duration_data["successful_mean"]:.2f} ± {duration_data["successful_std"]:.2f} часов'
                results['specific_calculations']['duration_failed'] = f'Средняя длительность неуспешных = {duration_data["failed_mean"]:.2f} ± {duration_data["failed_std"]:.2f} часов'
                
        except Exception as e:
            print(f"Ошибка в analyze_shift_characteristics: {str(e)}")
            results['error'] = f"Ошибка анализа: {str(e)}"
            
        return results
    
    def analyze_worker_profile(self, df):
        results = {}
        
        try:
            demo_columns = ['age', 'income', 'gender', 'region']
            available_demo_cols = [col for col in demo_columns if col in df.columns]
            
            results['demography_impact'] = {}
            
            for demo_col in available_demo_cols:
                if 'shift_booked_time_1' in df.columns and 'job_done_1' in df.columns:
                    demo_mask = df['shift_booked_time_1'].notna()
                    demo_data = df[demo_mask]
                    
                    if len(demo_data) > 0:
                        demo_data = demo_data[demo_data[demo_col].notna()]
                        
                        if len(demo_data) > 0:
                            demo_success = demo_data.groupby(demo_col)['job_done_1'].agg(['mean', 'count'])
                            demo_success = demo_success[demo_success['count'] >= 5]
                            if len(demo_success) > 0:
                                results['demography_impact'][demo_col] = demo_success['mean'].to_dict()
            
            if all(col in df.columns for col in ['job_done_1', 'job_done_2', 'shift_booked_time_1', 'shift_booked_time_2']):
                second_shift_mask = df['shift_booked_time_2'].notna()
                second_shift_users = df[second_shift_mask]
                
                if len(second_shift_users) > 0:
                    experience_data = second_shift_users[
                        second_shift_users['job_done_1'].notna() & 
                        second_shift_users['job_done_2'].notna()
                    ]
                    
                    if len(experience_data) > 0:
                        experience_impact = experience_data.groupby('job_done_1')['job_done_2'].agg(['mean', 'count'])
                        results['experience_impact'] = experience_impact.to_dict()
            
            activity_columns = ['serp_frequency', 'item_view_frequency']
            available_activity_cols = [col for col in activity_columns if col in df.columns]
            
            results['activity_impact'] = {}
            
            for activity_col in available_activity_cols:
                if 'shift_booked_time_1' in df.columns and 'job_done_1' in df.columns:
                    active_mask = df['shift_booked_time_1'].notna()
                    active_users = df[active_mask]
                    
                    if len(active_users) > 0:
                        activity_data = active_users[active_users[activity_col].notna()]
                        
                        if len(activity_data) > 0:
                            job_done_numeric = activity_data['job_done_1'].astype(float)
                            correlation = activity_data[activity_col].corr(job_done_numeric)
                            if not pd.isna(correlation):
                                results['activity_impact'][activity_col] = {
                                    'correlation': correlation,
                                    'count': len(activity_data)
                                }
            
            results['general_formulas'] = {
                'demography_success': 'Успешность демо-группы = Σ(Успешные смены группы) / Σ(Все смены группы)',
                'experience_impact': 'Влияние опыта = P(Успех 2-й смены | Результат 1-й смены)',
                'correlation': 'Корреляция Пирсона = cov(X,Y) / (σ_X * σ_Y)'
            }
            
            results['specific_calculations'] = {}
            
            if 'demography_impact' in results and results['demography_impact']:
                for demo_type, impacts in results['demography_impact'].items():
                    if impacts:
                        avg_success = sum(impacts.values()) / len(impacts)
                        results['specific_calculations'][f'demography_{demo_type}'] = f'Средний успех {demo_type} = {avg_success:.2%}'
            
            if 'experience_impact' in results:
                exp_data = results['experience_impact']
                if 'mean' in exp_data:
                    success_after_success = exp_data['mean'].get(True, 0)
                    success_after_fail = exp_data['mean'].get(False, 0)
                    results['specific_calculations']['experience_success'] = f'После успешной 1-й смены: {success_after_success:.2%}'
                    results['specific_calculations']['experience_fail'] = f'После неуспешной 1-й смены: {success_after_fail:.2%}'
            
            if 'activity_impact' in results and results['activity_impact']:
                for activity, impact in results['activity_impact'].items():
                    if isinstance(impact, dict) and 'correlation' in impact:
                        results['specific_calculations'][f'activity_{activity}'] = f'Корреляция {activity} = {impact["correlation"]:.3f}'
                
        except Exception as e:
            print(f"Ошибка в analyze_worker_profile: {str(e)}")
            results['error'] = f"Ошибка анализа: {str(e)}"
            
        return results
    
    def analyze_cohort_retention(self, df):
        results = {}
        
        try:
            if 'shift_booked_time_1' not in df.columns:
                results['info'] = "Нет данных о первой смене для когортного анализа"
                return results
                
            first_shift_mask = df['shift_booked_time_1'].notna()
            first_shift_users = df[first_shift_mask].copy()
            
            if len(first_shift_users) == 0:
                results['info'] = "Нет пользователей с первой бронировкой"
                return results
            
            first_shift_users['cohort'] = first_shift_users['shift_booked_time_1'].dt.to_period('M')
            first_shift_users['cohort_index'] = first_shift_users['shift_booked_time_1'].dt.to_period('M').astype(str)
            
            first_shift_users['has_second_shift'] = first_shift_users['shift_booked_time_2'].notna()
            
            cohort_retention = first_shift_users.groupby('cohort')['has_second_shift'].agg(['mean', 'count'])
            cohort_retention = cohort_retention[cohort_retention['count'] >= 10]
            
            if len(cohort_retention) > 0:
                results['cohort_retention'] = cohort_retention['mean'].to_dict()
                results['avg_retention'] = cohort_retention['mean'].mean()
                
                results['cohort_details'] = {
                    'total_cohorts': len(cohort_retention),
                    'min_users': cohort_retention['count'].min(),
                    'max_users': cohort_retention['count'].max()
                }
            
            users_with_second_shift = first_shift_users[first_shift_users['has_second_shift'] == True]
            if len(users_with_second_shift) > 0:
                users_with_second_shift['days_to_second_shift'] = (
                    users_with_second_shift['shift_booked_time_2'] - users_with_second_shift['shift_booked_time_1']
                ).dt.days
                
                time_data = users_with_second_shift[users_with_second_shift['days_to_second_shift'] <= 365]
                
                if len(time_data) > 0:
                    results['time_to_second_shift'] = {
                        'mean': time_data['days_to_second_shift'].mean(),
                        'median': time_data['days_to_second_shift'].median(),
                        'std': time_data['days_to_second_shift'].std(),
                        'count': len(time_data)
                    }
            
            retention_curve = self._calculate_retention_curve(first_shift_users)
            if retention_curve:
                results['retention_curve'] = retention_curve
            
            results['general_formulas'] = {
                'cohort_retention': 'Удержание когорты = Пользователи со 2-й сменой / Все пользователи когорты',
                'avg_retention': 'Среднее удержание = Σ(Удержание когорт) / n',
                'time_to_second_shift': 'Время до 2-й смены = Дата 2-й смены - Дата 1-й смены',
                'retention_curve': 'Кривая удержания = f(t) = Пользователи с 2-й сменой до дня t / Все пользователи'
            }
            
            results['specific_calculations'] = {}
            
            if 'avg_retention' in results:
                results['specific_calculations']['avg_retention'] = f'Среднее удержание = {results["avg_retention"]:.2%}'
            
            if 'cohort_retention' in results and results['cohort_retention']:
                for cohort, retention in list(results['cohort_retention'].items())[:3]:
                    results['specific_calculations'][f'cohort_{cohort}'] = f'Удержание {cohort} = {retention:.2%}'
            
            if 'time_to_second_shift' in results:
                time_data = results['time_to_second_shift']
                results['specific_calculations']['time_to_second'] = f'Время до 2-й смены: среднее = {time_data["mean"]:.1f} дней, медиана = {time_data["median"]:.1f} дней'
            
            if 'retention_curve' in results and results['retention_curve']:
                retention_curve = results['retention_curve']
                if len(retention_curve) > 0:
                    week_1 = next((r for r in retention_curve if r['days_since_first_shift'] == 7), None)
                    if week_1:
                        results['specific_calculations']['retention_week1'] = f'Удержание через 1 неделю: {week_1["retention_rate"]:.2%}'
                
        except Exception as e:
            print(f"Ошибка в analyze_cohort_retention: {str(e)}")
            results['error'] = f"Ошибка анализа: {str(e)}"
            
        return results

    def _calculate_retention_curve(self, first_shift_users):
        """Рассчитывает классическую кривую удержания по дням/неделям"""
        try:
            if 'shift_booked_time_2' not in first_shift_users.columns:
                return None
                
            users_with_second = first_shift_users[first_shift_users['shift_booked_time_2'].notna()].copy()
            
            if len(users_with_second) == 0:
                return None
            
            users_with_second['days_to_second'] = (
                users_with_second['shift_booked_time_2'] - users_with_second['shift_booked_time_1']
            ).dt.days
            
            max_days = min(users_with_second['days_to_second'].max(), 365)
            time_intervals = list(range(1, int(max_days) + 1, 7))  # По неделям для лучшей читаемости
            
            retention_data = []
            total_users = len(first_shift_users)
            
            for days in time_intervals:
                users_retained = len(users_with_second[users_with_second['days_to_second'] <= days])
                retention_rate = users_retained / total_users if total_users > 0 else 0
                
                retention_data.append({
                    'days_since_first_shift': days,
                    'retention_rate': retention_rate,
                    'users_retained': users_retained
                })
            
            return retention_data
            
        except Exception as e:
            print(f"Ошибка при расчете кривой удержания: {e}")
            return None

    def generate_comprehensive_report(self, fill_rate_results, shift_results, worker_results, cohort_results, all_plots=None):
        report = []
        
        report.append("=" * 80)
        report.append("КОМПЛЕКСНЫЙ АНАЛИЗ ДАННЫХ ПОДРАБОТОК")
        report.append("=" * 80)
        report.append("")
        
        report.append("1. АНАЛИЗ FILL RATE ПЛАТФОРМЫ")
        report.append("-" * 50)
        
        if 'error' in fill_rate_results:
            report.append(f"Ошибка: {fill_rate_results['error']}")
        else:
            report.append(f"📊 Общий Fill Rate платформы: {fill_rate_results.get('total_fill_rate', 0):.2%}")
            
            if 'general_formulas' in fill_rate_results and 'total_fill_rate' in fill_rate_results['general_formulas']:
                report.append(f"   📐 Формула: {fill_rate_results['general_formulas']['total_fill_rate']}")
            
            if 'specific_calculations' in fill_rate_results and 'total_fill_rate' in fill_rate_results['specific_calculations']:
                report.append(f"   🧮 Расчет: {fill_rate_results['specific_calculations']['total_fill_rate']}")
            
            report.append("")
            
            report.append("Fill Rate по сменам:")
            for i in range(1, 4):
                stats = fill_rate_results.get(f'shift_{i}_stats', {})
                report.append(f"  • Смена {i}: {stats.get('fill_rate', 0):.2%} ({stats.get('completed', 0)} завершено из {stats.get('total', 0)})")
                
                if i == 1 and 'general_formulas' in fill_rate_results and 'shift_fill_rate' in fill_rate_results['general_formulas']:
                    report.append(f"    📐 Формула: {fill_rate_results['general_formulas']['shift_fill_rate']}")
                
                if f'shift_{i}_calculation' in fill_rate_results:
                    report.append(f"    🧮 Расчет: {fill_rate_results[f'shift_{i}_calculation']}")
                
            report.append("")
            report.append(f"📈 Статистический тест различий между сменами: {fill_rate_results.get('statistical_test', 'Н/Д')}")
            if 'general_formulas' in fill_rate_results and 'statistical_test' in fill_rate_results['general_formulas']:
                report.append(f"   📐 Метод: {fill_rate_results['general_formulas']['statistical_test']}")
            report.append(f"📊 Статистически значимые различия: {'ДА' if fill_rate_results.get('is_significant', False) else 'НЕТ'}")
            
            if all_plots and 'fill_rate' in all_plots and all_plots['fill_rate']:
                report.append("📎 График: 'Fill Rate по сменам'")
        
        report.append("")
        
        report.append("2. ВЛИЯНИЕ ХАРАКТЕРИСТИК СМЕНЫ НА УСПЕШНОСТЬ")
        report.append("-" * 50)
        
        if 'error' in shift_results:
            report.append(f"Ошибка: {shift_results['error']}")
        elif 'info' in shift_results:
            report.append(f"Информация: {shift_results['info']}")
        else:
            if 'task_type_impact' in shift_results and shift_results['task_type_impact']:
                report.append("📋 Влияние типа задания на успешность (топ-5):")
                
                if 'general_formulas' in shift_results and 'task_type_success' in shift_results['general_formulas']:
                    report.append(f"   📐 Формула: {shift_results['general_formulas']['task_type_success']}")
                
                for task_type, fill_rate in list(shift_results['task_type_impact'].items())[:5]:
                    report.append(f"  • {task_type}: {fill_rate:.2%}")
                
                if 'specific_calculations' in shift_results:
                    for key, calculation in shift_results['specific_calculations'].items():
                        if key.startswith('task_type_'):
                            report.append(f"    🧮 Расчет: {calculation}")
                            break
                
                if all_plots and 'shifts' in all_plots and all_plots['shifts']:
                    report.append("  📎 График: 'Fill Rate по типам заданий'")
            else:
                report.append("📋 Нет данных по типам заданий для анализа")
                
            if 'price_analysis' in shift_results:
                report.append("")
                report.append("💰 Влияние ставки за час:")
                
                if 'general_formulas' in shift_results:
                    if 'price_mean' in shift_results['general_formulas']:
                        report.append(f"   📐 Формула средней ставки: {shift_results['general_formulas']['price_mean']}")
                    if 'price_std' in shift_results['general_formulas']:
                        report.append(f"   📐 Формула стандартного отклонения: {shift_results['general_formulas']['price_std']}")
                
                price_data = shift_results['price_analysis']
                report.append(f"  • Успешные смены: {price_data['successful_mean']:.2f} ± {price_data['successful_std']:.2f} руб. (n={price_data.get('successful_count', 'N/A')})")
                report.append(f"  • Неуспешные смены: {price_data['failed_mean']:.2f} ± {price_data['failed_std']:.2f} руб. (n={price_data.get('failed_count', 'N/A')})")
                report.append(f"  • Разница: {price_data['successful_mean'] - price_data['failed_mean']:.2f} руб.")
                
                if 'specific_calculations' in shift_results:
                    if 'price_successful' in shift_results['specific_calculations']:
                        report.append(f"    🧮 Расчет успешных: {shift_results['specific_calculations']['price_successful']}")
                    if 'price_failed' in shift_results['specific_calculations']:
                        report.append(f"    🧮 Расчет неуспешных: {shift_results['specific_calculations']['price_failed']}")
            
            if 'duration_analysis' in shift_results:
                report.append("")
                report.append("⏱️ Влияние длительности смены:")
                
                if 'general_formulas' in shift_results and 'duration_mean' in shift_results['general_formulas']:
                    report.append(f"   📐 Формула: {shift_results['general_formulas']['duration_mean']}")
                
                duration_data = shift_results['duration_analysis']
                report.append(f"  • Успешные смены: {duration_data['successful_mean']:.2f} ± {duration_data['successful_std']:.2f} часов")
                report.append(f"  • Неуспешные смены: {duration_data['failed_mean']:.2f} ± {duration_data['failed_std']:.2f} часов")
                report.append(f"  • Разница: {duration_data['successful_mean'] - duration_data['failed_mean']:.2f} часов")
                
                if 'specific_calculations' in shift_results:
                    if 'duration_successful' in shift_results['specific_calculations']:
                        report.append(f"    🧮 Расчет успешных: {shift_results['specific_calculations']['duration_successful']}")
                    if 'duration_failed' in shift_results['specific_calculations']:
                        report.append(f"    🧮 Расчет неуспешных: {shift_results['specific_calculations']['duration_failed']}")
        
        report.append("")
        
        report.append("3. ВЛИЯНИЕ ПРОФИЛЯ РАБОТНИКА НА УСПЕШНОСТЬ")
        report.append("-" * 50)
        
        if 'error' in worker_results:
            report.append(f"Ошибка: {worker_results['error']}")
        else:
            if 'demography_impact' in worker_results and worker_results['demography_impact']:
                report.append("👥 Влияние демографии на успешность первой смены:")
                
                if 'general_formulas' in worker_results and 'demography_success' in worker_results['general_formulas']:
                    report.append(f"   📐 Формула: {worker_results['general_formulas']['demography_success']}")
                
                for demo, impacts in worker_results['demography_impact'].items():
                    if impacts:
                        avg_success = sum(impacts.values()) / len(impacts)
                        min_success = min(impacts.values())
                        max_success = max(impacts.values())
                        report.append(f"  • {demo}: средний успех {avg_success:.2%} (диапазон: {min_success:.2%}-{max_success:.2%})")
                
                if 'specific_calculations' in worker_results:
                    for key, calculation in worker_results['specific_calculations'].items():
                        if key.startswith('demography_'):
                            report.append(f"    🧮 Расчет: {calculation}")
                            break
                
                if all_plots and 'workers' in all_plots and all_plots['workers']:
                    report.append("  📎 График: 'Успешность по демографическим группам'")
            else:
                report.append("👥 Нет данных по демографии для анализа")
                
            if 'experience_impact' in worker_results:
                report.append("")
                report.append("📊 Влияние опыта на вторую смену:")
                
                if 'general_formulas' in worker_results and 'experience_impact' in worker_results['general_formulas']:
                    report.append(f"   📐 Формула: {worker_results['general_formulas']['experience_impact']}")
                
                exp_data = worker_results['experience_impact']
                if 'mean' in exp_data:
                    success_after_success = exp_data['mean'].get(True, 0)
                    success_after_fail = exp_data['mean'].get(False, 0)
                    report.append(f"  • После успешной 1-й смены: {success_after_success:.2%}")
                    report.append(f"  • После неуспешной 1-й смены: {success_after_fail:.2%}")
                    report.append(f"  • Разница: {success_after_success - success_after_fail:.2%}")
                    
                    if 'specific_calculations' in worker_results:
                        if 'experience_success' in worker_results['specific_calculations']:
                            report.append(f"    🧮 Расчет успешных: {worker_results['specific_calculations']['experience_success']}")
                        if 'experience_fail' in worker_results['specific_calculations']:
                            report.append(f"    🧮 Расчет неуспешных: {worker_results['specific_calculations']['experience_fail']}")
            
            if 'activity_impact' in worker_results and worker_results['activity_impact']:
                report.append("")
                report.append("📱 Влияние активности в приложении:")
                
                if 'general_formulas' in worker_results and 'correlation' in worker_results['general_formulas']:
                    report.append(f"   📐 Формула: {worker_results['general_formulas']['correlation']}")
                
                for activity, impact in worker_results['activity_impact'].items():
                    if isinstance(impact, dict) and 'correlation' in impact:
                        report.append(f"  • {activity}: корреляция {impact['correlation']:.3f}")
                        
                        # Конкретные расчеты
                        if 'specific_calculations' in worker_results and f'activity_{activity}' in worker_results['specific_calculations']:
                            report.append(f"    🧮 Расчет: {worker_results['specific_calculations'][f'activity_{activity}']}")
        
        report.append("")
        
        report.append("4. АНАЛИЗ АКТИВНОСТИ ПОЛЬЗОВАТЕЛЕЙ ПО ВРЕМЕНИ")
        report.append("-" * 50)
        
        if 'error' in cohort_results:
            report.append(f"Ошибка: {cohort_results['error']}")
        elif 'info' in cohort_results:
            report.append(f"Информация: {cohort_results['info']}")
        else:
            report.append(f"📈 Среднее удержание пользователей: {cohort_results.get('avg_retention', 0):.2%}")
            
            if 'general_formulas' in cohort_results and 'avg_retention' in cohort_results['general_formulas']:
                report.append(f"   📐 Формула: {cohort_results['general_formulas']['avg_retention']}")
            
            if 'specific_calculations' in cohort_results and 'avg_retention' in cohort_results['specific_calculations']:
                report.append(f"   🧮 Расчет: {cohort_results['specific_calculations']['avg_retention']}")
            
            if 'cohort_retention' in cohort_results:
                report.append("")
                report.append("Удержание по когортам (топ-5):")
                
                if 'general_formulas' in cohort_results and 'cohort_retention' in cohort_results['general_formulas']:
                    report.append(f"   📐 Формула: {cohort_results['general_formulas']['cohort_retention']}")
                
                for cohort, retention in list(cohort_results['cohort_retention'].items())[:5]:
                    report.append(f"  • {cohort}: {retention:.2%}")
                    
                    if 'specific_calculations' in cohort_results and f'cohort_{cohort}' in cohort_results['specific_calculations']:
                        report.append(f"    🧮 Расчет: {cohort_results['specific_calculations'][f'cohort_{cohort}']}")
                
                if all_plots and 'cohorts' in all_plots and all_plots['cohorts']:
                    report.append("  📎 График: 'Удержание пользователей по когортам'")
            
            if 'time_to_second_shift' in cohort_results:
                time_data = cohort_results['time_to_second_shift']
                report.append("")
                report.append("⏰ Время до следующей смены:")
                
                if 'general_formulas' in cohort_results and 'time_to_second_shift' in cohort_results['general_formulas']:
                    report.append(f"   📐 Формула: {cohort_results['general_formulas']['time_to_second_shift']}")
                
                report.append(f"  • Среднее: {time_data['mean']:.1f} дней")
                report.append(f"  • Медиана: {time_data['median']:.1f} дней")
                report.append(f"  • Стандартное отклонение: {time_data['std']:.1f} дней")
                
                if 'specific_calculations' in cohort_results and 'time_to_second' in cohort_results['specific_calculations']:
                    report.append(f"    🧮 Расчет: {cohort_results['specific_calculations']['time_to_second']}")
            
            if 'retention_curve' in cohort_results:
                report.append("")
                report.append("📊 Классическая кривая удержания:")
                
                if 'general_formulas' in cohort_results and 'retention_curve' in cohort_results['general_formulas']:
                    report.append(f"   📐 Формула: {cohort_results['general_formulas']['retention_curve']}")
                
                retention_curve = cohort_results['retention_curve']
                if len(retention_curve) > 0:
                    week_1 = next((r for r in retention_curve if r['days_since_first_shift'] == 7), None)
                    week_4 = next((r for r in retention_curve if r['days_since_first_shift'] == 28), None)
                    week_12 = next((r for r in retention_curve if r['days_since_first_shift'] == 84), None)
                    
                    if week_1:
                        report.append(f"  • Через 1 неделю: {week_1['retention_rate']:.2%}")
                    if week_4:
                        report.append(f"  • Через 4 недели: {week_4['retention_rate']:.2%}")
                    if week_12:
                        report.append(f"  • Через 12 недель: {week_12['retention_rate']:.2%}")
                    
                    if 'specific_calculations' in cohort_results and 'retention_week1' in cohort_results['specific_calculations']:
                        report.append(f"    🧮 Расчет: {cohort_results['specific_calculations']['retention_week1']}")
                
                if all_plots and 'cohorts' in all_plots and any('retention_curve' in plot for plot in all_plots['cohorts']):
                    report.append("  📎 График: 'Классическая кривая удержания'")
        
        report.append("")
        report.append("=" * 80)
        report.append("ВЫВОДЫ И РЕКОМЕНДАЦИИ")
        report.append("=" * 80)
        
        conclusions = self.generate_conclusions(fill_rate_results, shift_results, worker_results, cohort_results)
        for i, conclusion in enumerate(conclusions, 1):
            report.append(f"{i}. {conclusion}")
            
        report.append("")
        report.append("Графики доступны на вкладке '📊 Дашборд'")
        report.append("Для детального анализа используйте соответствующие вкладки")
            
        return "\n".join(report)

    def generate_conclusions(self, fill_rate_results, shift_results, worker_results, cohort_results):
        conclusions = []
        
        try:
            total_fill_rate = fill_rate_results.get('total_fill_rate', 0)
            if total_fill_rate < 0.3:
                conclusions.append("КРИТИЧЕСКИ НИЗКИЙ Fill Rate - требуется срочное вмешательство в процессы найма и мотивации")
            elif total_fill_rate < 0.5:
                conclusions.append("Низкий Fill Rate - необходимо улучшить процессы отбора работников и систему мотивации")
            elif total_fill_rate < 0.7:
                conclusions.append("Удовлетворительный Fill Rate - есть потенциал для оптимизации процессов")
            elif total_fill_rate < 0.85:
                conclusions.append("Хороший Fill Rate - система работает стабильно")
            else:
                conclusions.append("Отличный Fill Rate - высокое качество платформы и процессов")
            
            if fill_rate_results.get('is_significant', False):
                shift_rates = fill_rate_results.get('shift_fill_rates', [0, 0, 0])
                if len(shift_rates) == 3:
                    if shift_rates[0] < shift_rates[1] and shift_rates[1] < shift_rates[2]:
                        conclusions.append("Наблюдается положительная динамика Fill Rate от смены к смене - работники становятся надежнее")
                    elif shift_rates[0] > shift_rates[1] and shift_rates[1] > shift_rates[2]:
                        conclusions.append("Отрицательная динамика Fill Rate - возможно выгорание или недостаточная мотивация для повторных смен")
            
            if 'price_analysis' in shift_results:
                price_data = shift_results['price_analysis']
                if price_data.get('successful_count', 0) > 10 and price_data.get('failed_count', 0) > 10:
                    price_diff = price_data['successful_mean'] - price_data['failed_mean']
                    if price_diff > 20:
                        conclusions.append("Высокая оплата значительно повышает надежность работников")
                    elif price_diff > 5:
                        conclusions.append("Более высокая оплата положительно влияет на успешность смен")
                    elif price_diff < -5:
                        conclusions.append("Более высокая оплата не гарантирует успешность смен - возможны другие факторы влияния")
            
            if 'duration_analysis' in shift_results:
                duration_data = shift_results['duration_analysis']
                if duration_data.get('successful_count', 0) > 10 and duration_data.get('failed_count', 0) > 10:
                    duration_diff = duration_data['successful_mean'] - duration_data['failed_mean']
                    if abs(duration_diff) > 2:
                        if duration_diff > 0:
                            conclusions.append("Более длинные смены имеют лучший Fill Rate - работники готовы к продолжительной работе")
                        else:
                            conclusions.append("Более короткие смены имеют лучший Fill Rate - возможно, работники предпочитают краткосрочные задания")
            
            if 'task_type_impact' in shift_results and shift_results['task_type_impact']:
                task_rates = list(shift_results['task_type_impact'].values())
                if task_rates:
                    max_rate = max(task_rates)
                    min_rate = min(task_rates)
                    if max_rate - min_rate > 0.3:
                        conclusions.append("Значительная разница в Fill Rate между типами заданий - рекомендуется анализ наиболее проблемных категорий")
            
            if 'demography_impact' in worker_results and worker_results['demography_impact']:
                demo_variations = []
                for demo_type, impacts in worker_results['demography_impact'].items():
                    if impacts and len(impacts) > 1:
                        rates = list(impacts.values())
                        variation = max(rates) - min(rates)
                        if variation > 0.2:
                            demo_variations.append(demo_type)
                
                if demo_variations:
                    conclusions.append(f"Заметные различия в надежности по демографии: {', '.join(demo_variations)}")
            
            if 'experience_impact' in worker_results:
                exp_data = worker_results['experience_impact']
                if 'mean' in exp_data:
                    success_after_success = exp_data['mean'].get(True, 0)
                    success_after_fail = exp_data['mean'].get(False, 0)
                    
                    if success_after_success - success_after_fail > 0.2:
                        conclusions.append("Успешное выполнение первой смены значительно повышает надежность работника на второй смене")
                    elif success_after_success - success_after_fail > 0.1:
                        conclusions.append("Положительный опыт на первой смене улучшает результаты на второй смене")
            
            avg_retention = cohort_results.get('avg_retention', 0)
            if avg_retention < 0.2:
                conclusions.append("КРИТИЧЕСКИ НИЗКОЕ удержание - требуется пересмотр пользовательского опыта и системы мотивации")
            elif avg_retention < 0.4:
                conclusions.append("Низкое удержание - необходимо улучшить взаимодействие с пользователями после первой смены")
            elif avg_retention < 0.6:
                conclusions.append("Удовлетворительное удержание - есть возможности для улучшения лояльности пользователей")
            elif avg_retention < 0.8:
                conclusions.append("Хорошее удержание - пользователи возвращаются на платформу")
            else:
                conclusions.append("Отличное удержание - высокий уровень лояльности пользователей")
            
            if 'time_to_second_shift' in cohort_results:
                time_data = cohort_results['time_to_second_shift']
                if time_data.get('mean', 0) > 30:
                    conclusions.append("Длительный период между сменами - пользователи не возвращаются оперативно")
                elif time_data.get('mean', 0) < 7:
                    conclusions.append("Быстрое возвращение пользователей - хороший признак вовлеченности")
            
            if 'retention_curve' in cohort_results:
                retention_curve = cohort_results['retention_curve']
                if len(retention_curve) > 0:
                    first_week = next((r for r in retention_curve if r['days_since_first_shift'] == 7), None)
                    if first_week and first_week['retention_rate'] < 0.1:
                        conclusions.append("Крутая кривая спада удержания в первую неделю - требуется улучшение onboarding процесса")
            
            if total_fill_rate < 0.6 and avg_retention < 0.4:
                conclusions.append("РЕКОМЕНДАЦИЯ ПРИОРИТЕТ: Требуется комплексное улучшение как Fill Rate, так и удержания пользователей")
            elif total_fill_rate < 0.6:
                conclusions.append("РЕКОМЕНДАЦИЯ: Сфокусироваться на улучшении Fill Rate через better selection и мотивацию")
            elif avg_retention < 0.4:
                conclusions.append("РЕКОМЕНДАЦИЯ: Улучшать удержание через better UX и коммуникацию")
                
        except Exception as e:
            conclusions.append(f"Ошибка при генерации выводов: {str(e)}")
            
        if len(conclusions) == 0:
            conclusions.append("Данные требуют более глубокого анализа для формирования конкретных рекомендаций")
            conclusions.append("Рекомендуется проверить качество данных и выполнить дополнительный анализ")
            
        return conclusions

    def export_all_results(self, df, file_path, fill_rate_results, shift_results, worker_results, cohort_results):
        try:
            if file_path.endswith('.xlsx'):
                with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                    df.to_excel(writer, sheet_name='Data', index=False)
                    
                    fill_rate_data = []
                    for i in range(1, 4):
                        stats = fill_rate_results.get(f'shift_{i}_stats', {})
                        fill_rate_data.append({
                            'Shift': i,
                            'Booked': stats.get('total', 0),
                            'Completed': stats.get('completed', 0), 
                            'Fill_Rate': stats.get('fill_rate', 0)
                        })
                    
                    if fill_rate_data:
                        pd.DataFrame(fill_rate_data).to_excel(writer, sheet_name='FillRate', index=False)
                    
                    shift_data = []
                    if 'task_type_impact' in shift_results and shift_results['task_type_impact']:
                        for task_type, fill_rate in shift_results['task_type_impact'].items():
                            task_name = str(task_type)[:50]  # Максимум 50 символов
                            shift_data.append({
                                'Task_Type': task_name,
                                'Fill_Rate': fill_rate
                            })
                    
                    if shift_data:
                        pd.DataFrame(shift_data).to_excel(writer, sheet_name='ShiftAnalysis', index=False)
                    
                    demo_data = []
                    if 'demography_impact' in worker_results and worker_results['demography_impact']:
                        for demo_type, impacts in worker_results['demography_impact'].items():
                            for group, success_rate in impacts.items():
                                demo_type_short = str(demo_type)[:30]
                                group_short = str(group)[:30]
                                demo_data.append({
                                    'Demography': demo_type_short,
                                    'Group': group_short,
                                    'Success_Rate': success_rate
                                })
                    
                    if demo_data:
                        pd.DataFrame(demo_data).to_excel(writer, sheet_name='Demography', index=False)
                    
                    # Когорты
                    cohort_data = []
                    if 'cohort_retention' in cohort_results and cohort_results['cohort_retention']:
                        for cohort, retention in cohort_results['cohort_retention'].items():
                            cohort_str = str(cohort)[:20]  # Ограничиваем длину
                            cohort_data.append({
                                'Cohort': cohort_str,
                                'Retention': retention
                            })
                    
                    if cohort_data:
                        pd.DataFrame(cohort_data).to_excel(writer, sheet_name='Cohorts', index=False)
                    
                    if 'retention_curve' in cohort_results:
                        retention_data = []
                        for point in cohort_results['retention_curve']:
                            retention_data.append({
                                'Days_Since_First_Shift': point['days_since_first_shift'],
                                'Retention_Rate': point['retention_rate'],
                                'Users_Retained': point['users_retained']
                            })
                        if retention_data:
                            pd.DataFrame(retention_data).to_excel(writer, sheet_name='RetentionCurve', index=False)
                    
                    summary_data = [
                        {'Metric': 'Total_Fill_Rate', 'Value': fill_rate_results.get('total_fill_rate', 0)},
                        {'Metric': 'Average_Retention', 'Value': cohort_results.get('avg_retention', 0)},
                        {'Metric': 'Statistical_Significance', 'Value': str(fill_rate_results.get('is_significant', False))},
                        {'Metric': 'Total_Records', 'Value': len(df)},
                        {'Metric': 'Analysis_Date', 'Value': datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                    ]
                    
                    for i in range(1, 4):
                        stats = fill_rate_results.get(f'shift_{i}_stats', {})
                        summary_data.append({
                            'Metric': f'Shift_{i}_Fill_Rate',
                            'Value': stats.get('fill_rate', 0)
                        })
                    
                    pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
                    
                    report = self.generate_comprehensive_report(
                        fill_rate_results, shift_results, worker_results, cohort_results, {}
                    )
                    
                    report_lines = report.split('\n')
                    max_lines_per_sheet = 1000 
                    
                    for sheet_num, i in enumerate(range(0, len(report_lines), max_lines_per_sheet), 1):
                        chunk = report_lines[i:i + max_lines_per_sheet]
                        report_data = [{'Line_Number': j+1, 'Content': line} for j, line in enumerate(chunk)]
                        sheet_name = f'FullReport_P{sheet_num}' if sheet_num > 1 else 'FullReport'
                        pd.DataFrame(report_data).to_excel(writer, sheet_name=sheet_name, index=False)
                        
            elif file_path.endswith('.csv'):
                summary_data = []
                
                summary_data.append({
                    'Metric': 'Total_Fill_Rate',
                    'Value': fill_rate_results.get('total_fill_rate', 0)
                })
                
                summary_data.append({
                    'Metric': 'Average_Retention', 
                    'Value': cohort_results.get('avg_retention', 0)
                })
                
                summary_data.append({
                    'Metric': 'Total_Records',
                    'Value': len(df)
                })
                
                for i in range(1, 4):
                    stats = fill_rate_results.get(f'shift_{i}_stats', {})
                    summary_data.append({
                        'Metric': f'Shift_{i}_Fill_Rate',
                        'Value': stats.get('fill_rate', 0)
                    })
                
                pd.DataFrame(summary_data).to_csv(file_path, index=False, encoding='utf-8')
                
            else:
                report = self.generate_comprehensive_report(
                    fill_rate_results, shift_results, worker_results, cohort_results, {}
                )
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(report)
                    
            print(f"Результаты успешно экспортированы в: {file_path}")
            print(f"Всего записей в экспорте: {len(df)}")
            
        except Exception as e:
            print(f"Ошибка при экспорте: {str(e)}")
            import traceback
            print(f"Детали ошибки: {traceback.format_exc()}")
            raise