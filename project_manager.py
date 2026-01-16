import os
import json
import shutil
import pandas as pd
import pickle # For saving ML models

PROJECTS_DIR = "projects"

class ProjectManager:
    def __init__(self):
        if not os.path.exists(PROJECTS_DIR):
            os.makedirs(PROJECTS_DIR)

    def list_projects(self):
        if not os.path.exists(PROJECTS_DIR): return []
        return [d for d in os.listdir(PROJECTS_DIR) if os.path.isdir(os.path.join(PROJECTS_DIR, d))]

    def create_project(self, name):
        path = os.path.join(PROJECTS_DIR, name)
        if os.path.exists(path): return False, "Exists"
        try:
            os.makedirs(path)
            with open(os.path.join(path, "metadata.json"), 'w') as f: json.dump({}, f)
            return True, path
        except Exception as e: return False, str(e)

    def save_project(self, name, datasets, sql_text, charts, models=None, encoders=None):
        path = os.path.join(PROJECTS_DIR, name)
        if not os.path.exists(path): return False, "Project not found"
        
        try:
            # 1. Save Dataframes
            if datasets:
                pd.to_pickle(datasets, os.path.join(path, "data.pkl"))
            
            # 2. Save Metadata
            meta = {"sql_query": sql_text, "charts": charts}
            with open(os.path.join(path, "metadata.json"), 'w') as f:
                json.dump(meta, f, indent=4)

            # 3. Save ML Models (NEW)
            if models is not None and encoders is not None:
                ml_state = {"models": models, "encoders": encoders}
                with open(os.path.join(path, "models.pkl"), 'wb') as f:
                    pickle.dump(ml_state, f)
                
            return True, "Saved"
        except Exception as e: return False, str(e)

    def load_project(self, name):
        path = os.path.join(PROJECTS_DIR, name)
        df_dict = None
        meta = {}
        ml_state = {}

        # Load Data
        if os.path.exists(os.path.join(path, "data.pkl")):
            df_dict = pd.read_pickle(os.path.join(path, "data.pkl"))
            
        # Load Metadata
        if os.path.exists(os.path.join(path, "metadata.json")):
            with open(os.path.join(path, "metadata.json"), 'r') as f:
                meta = json.load(f)

        # Load ML Models (NEW)
        if os.path.exists(os.path.join(path, "models.pkl")):
            with open(os.path.join(path, "models.pkl"), 'rb') as f:
                ml_state = pickle.load(f)
                
        return df_dict, meta, ml_state

    def delete_project(self, name):
        try:
            shutil.rmtree(os.path.join(PROJECTS_DIR, name))
            return True
        except: return False

    def rename_project(self, old, new):
        try:
            os.rename(os.path.join(PROJECTS_DIR, old), os.path.join(PROJECTS_DIR, new))
            return True
        except: return False