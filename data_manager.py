import pandas as pd
import io
import os
import re
import sqlite3
import numpy as np
import ast
import contextlib

class DataManager:
    def __init__(self):
        self.datasets = {}
        # check_same_thread=False allows GUI threads to access DB without hanging
        self.db_conn = sqlite3.connect(':memory:', check_same_thread=False)

    def load_data(self, file_path):
        try:
            filename = os.path.basename(file_path)
            table_name = os.path.splitext(filename)[0]
            table_name = re.sub(r'\W+', '_', table_name).lower()
            
            original_name = table_name
            counter = 1
            while table_name in self.datasets:
                table_name = f"{original_name}_{counter}"
                counter += 1

            if file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            elif file_path.endswith(('.xls', '.xlsx')):
                df = pd.read_excel(file_path)
            else:
                return False, "Unsupported format"
            
            # Clean columns for SQL safety
            df.columns = df.columns.str.replace(r'\W', '_', regex=True)
            
            self.datasets[table_name] = df
            self._update_sql_db(table_name, df)
            
            return True, table_name
        except Exception as e:
            return False, str(e)

    def get_dataset(self, table_name):
        return self.datasets.get(table_name)

    def get_all_tables(self):
        return list(self.datasets.keys())

    def update_dataset(self, table_name, new_df):
        self.datasets[table_name] = new_df
        self._update_sql_db(table_name, new_df)

    def clean_specific_dataset(self, table_name, drop_duplicates, fill_na_method):
        df = self.datasets.get(table_name)
        if df is None: return

        if drop_duplicates:
            df.drop_duplicates(inplace=True)

        if fill_na_method == 'drop':
            df.dropna(inplace=True)
        elif fill_na_method == 'mean':
            numeric_cols = df.select_dtypes(include=['number']).columns
            df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].mean())
        elif fill_na_method == 'median':
            numeric_cols = df.select_dtypes(include=['number']).columns
            df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].median())
        
        self.update_dataset(table_name, df)

    def execute_custom_code(self, table_name, user_code):
        """
        Executes code block line-by-line (cell mode).
        Captures output for EVERY expression, not just the last one.
        """
        df = self.datasets.get(table_name)
        if df is None: return False, "Table not found", ""

        output_buffer = io.StringIO()
        local_env = {'df': df.copy(), 'pd': pd, 'np': np}
        results = [] # Stores HTML/Text outputs
        
        try:
            # Parse the entire script into nodes
            module = ast.parse(user_code)
            
            with contextlib.redirect_stdout(output_buffer):
                for node in module.body:
                    # 1. Compile this specific node
                    wrapper = ast.Module(body=[node], type_ignores=[])
                    
                    # 2. Check if it's an expression (something that returns a value)
                    if isinstance(node, ast.Expr):
                        # Compile as 'eval' to get the value back
                        # We must extract the value node from the Expr wrapper
                        code_obj = compile(ast.Expression(node.value), '<string>', 'eval')
                        result = eval(code_obj, {}, local_env)
                        
                        # Process Result
                        if result is not None:
                            if isinstance(result, pd.DataFrame):
                                results.append(result.to_html(border=0, classes='dataframe'))
                            else:
                                results.append(f"<pre style='color: #0f0;'>{str(result)}</pre>")
                    else:
                        # It's a statement (assignment, import, etc.) - just Execute
                        code_obj = compile(wrapper, '<string>', 'exec')
                        exec(code_obj, {}, local_env)

            # Capture any print() statements made during execution
            printed_txt = output_buffer.getvalue()
            if printed_txt:
                results.insert(0, f"<pre style='color: #ddd;'>{printed_txt}</pre>")

            # Update dataset if modified
            new_df = local_env['df']
            if isinstance(new_df, pd.DataFrame):
                self.update_dataset(table_name, new_df)
            
            return True, "Executed", results

        except Exception as e:
            return False, str(e), [f"<pre style='color: #ff5555;'>Error: {str(e)}</pre>"]

    def get_detailed_stats(self, table_name):
        df = self.datasets.get(table_name)
        if df is None: return None
        
        # Force convert to numeric to capture numbers stored as text
        numeric_df = df.apply(pd.to_numeric, errors='coerce')
        numeric_df = numeric_df.dropna(axis=1, how='all') # Drop cols that became all NaN
        
        if numeric_df.empty: return None

        stats = numeric_df.describe().transpose()
        stats['median'] = numeric_df.median()
        return stats

    def run_sql_query(self, query):
        try:
            # Ensure query is clean string
            clean_query = str(query).strip()
            result = pd.read_sql_query(clean_query, self.db_conn)
            return result, None
        except Exception as e:
            return None, str(e)

    def _update_sql_db(self, table_name, df):
        try:
            df.to_sql(table_name, self.db_conn, index=False, if_exists='replace')
        except Exception as e:
            print(f"SQL Sync Error: {e}")

    def get_all_data_state(self):
        return self.datasets
    
    def set_all_data_state(self, datasets):
        self.datasets = datasets
        self.clear_all(keep_datasets=True)
        for name, df in self.datasets.items():
            self._update_sql_db(name, df)
            
    def clear_all(self, keep_datasets=False):
        if not keep_datasets:
            self.datasets = {}
        self.db_conn.close()
        self.db_conn = sqlite3.connect(':memory:', check_same_thread=False)