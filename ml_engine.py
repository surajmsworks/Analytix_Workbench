import pandas as pd
import numpy as np
import io
import traceback
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler

# Algorithms
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.svm import SVC, SVR
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor

# Metrics
from sklearn.metrics import accuracy_score, mean_squared_error, r2_score, classification_report

class MLEngine:
    def __init__(self):
        self.models = {} 
        self.label_encoders = {} 

    def analyze_target(self, df, target_col):
        # Heuristic: If < 20 unique values or object type, treat as Classification
        if df[target_col].nunique() < 20 or df[target_col].dtype == 'object':
            return "Classification"
        return "Regression"

    def prepare_data(self, df, target_col, feature_cols, model_name, test_size=0.2):
        data = df[feature_cols + [target_col]].copy()
        
        # 1. Handle Missing Values
        for col in data.select_dtypes(include=np.number).columns:
            data[col] = data[col].fillna(data[col].mean())
        for col in data.select_dtypes(include=['object', 'category']).columns:
            mode_val = data[col].mode()[0] if not data[col].mode().empty else "Unknown"
            data[col] = data[col].fillna(mode_val)

        X = data[feature_cols]
        y = data[target_col]
        
        # 2. Encode Features & Scale Numbers (ACCURACY BOOST)
        encoders = {}
        scaler = StandardScaler()
        num_cols = []
        
        for col in feature_cols:
            if X[col].dtype == 'object' or X[col].dtype.name == 'category':
                le = LabelEncoder()
                X.loc[:, col] = le.fit_transform(X[col].astype(str))
                encoders[col] = le
            else:
                num_cols.append(col)
        
        # Apply Scaling to numeric columns
        if num_cols:
            X.loc[:, num_cols] = scaler.fit_transform(X[num_cols])
            
        # 3. Encode Target
        problem_type = self.analyze_target(data, target_col)
        target_encoder = None
        if problem_type == "Classification" and (y.dtype == 'object' or y.dtype.name == 'category'):
            target_encoder = LabelEncoder()
            y = target_encoder.fit_transform(y.astype(str))

        # Store metadata for prediction
        self.label_encoders[model_name] = {
            "features": encoders,
            "scaler": scaler,
            "num_cols": num_cols,
            "target": target_encoder,
            "feature_cols": feature_cols
        }

        # Return split data + problem type
        return train_test_split(X, y, test_size=test_size, random_state=42) + [problem_type]

    def train_model(self, df, model_name, target_col, feature_cols, algo_type):
        try:
            X_train, X_test, y_train, y_test, problem_type = self.prepare_data(df, target_col, feature_cols, model_name)
            
            model = None
            # --- ALGORITHM SELECTION ---
            if problem_type == "Regression":
                if "Linear" in algo_type: model = LinearRegression()
                elif "Decision Tree" in algo_type: model = DecisionTreeRegressor(random_state=42)
                elif "Gradient Boosting" in algo_type: model = GradientBoostingRegressor(random_state=42)
                elif "SVM" in algo_type: model = SVR()
                elif "KNN" in algo_type: model = KNeighborsRegressor()
                else: model = RandomForestRegressor(n_estimators=200, random_state=42) # Increased trees
            else:
                if "Linear" in algo_type: model = LogisticRegression(max_iter=1000)
                elif "Decision Tree" in algo_type: model = DecisionTreeClassifier(random_state=42)
                elif "Gradient Boosting" in algo_type: model = GradientBoostingClassifier(random_state=42)
                elif "SVM" in algo_type: model = SVC()
                elif "KNN" in algo_type: model = KNeighborsClassifier()
                else: model = RandomForestClassifier(n_estimators=200, random_state=42) # Increased trees

            model.fit(X_train, y_train)
            predictions = model.predict(X_test)
            
            self.models[model_name] = {
                "model": model, 
                "type": problem_type, 
                "features": feature_cols, 
                "target": target_col
            }

            # Report
            output = io.StringIO()
            output.write(f"=== Model: {model_name} ===\n")
            output.write(f"Type: {problem_type} | Algo: {algo_type}\n")
            output.write(f"Features: {len(feature_cols)} | Rows: {len(df)}\n\n")
            
            if problem_type == "Regression":
                mse = mean_squared_error(y_test, predictions)
                r2 = r2_score(y_test, predictions)
                output.write(f"RMSE: {np.sqrt(mse):.4f}\n")
                output.write(f"R2 Score: {r2:.4f}\n")
            else:
                acc = accuracy_score(y_test, predictions)
                output.write(f"Accuracy: {acc:.2%}\n")
                output.write("\nClassification Report:\n")
                output.write(classification_report(y_test, predictions))

            return True, output.getvalue()

        except Exception as e:
            return False, f"Training Error: {str(e)}\n{traceback.format_exc()}"

    def predict(self, model_name, input_data):
        if model_name not in self.models:
            return None, "Model not found."
            
        # Retrieve metadata
        meta = self.label_encoders[model_name]
        model = self.models[model_name]['model']
        feature_cols = meta['feature_cols']
        encoders = meta['features']
        scaler = meta['scaler']
        num_cols = meta['num_cols']
        target_encoder = meta['target']
        
        try:
            # 1. Prepare raw row
            row_dict = {}
            for col in feature_cols:
                val = input_data.get(col)
                if col in encoders:
                    le = encoders[col]
                    try:
                        # Encode category
                        row_dict[col] = le.transform([str(val)])[0]
                    except ValueError:
                        # Handle unseen labels
                        row_dict[col] = le.transform([le.classes_[0]])[0]
                else:
                    # Convert number
                    row_dict[col] = float(val)
            
            # 2. Create DataFrame for processing
            X_pred = pd.DataFrame([row_dict], columns=feature_cols)
            
            # 3. Scale numeric columns
            if num_cols:
                X_pred[num_cols] = scaler.transform(X_pred[num_cols])
            
            # 4. Predict
            prediction = model.predict(X_pred)[0]
            
            # 5. Decode target
            if target_encoder:
                pred_label = target_encoder.inverse_transform([int(prediction)])[0]
                return f"{pred_label} (Class {int(prediction)})", None
            else:
                return f"{prediction:.4f}", None
                
        except Exception as e:
            return None, f"Prediction Error: {str(e)}"