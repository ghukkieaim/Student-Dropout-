import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from sklearn.pipeline import Pipeline
import joblib
import matplotlib.pyplot as plt
import seaborn as sns

# Load data
print("Loading data...")
df = pd.read_csv('data/sample_data.csv')

# Data Exploration
print("\nDataset Info:")
print(df.info())
print("\nClass Distribution:")
print(df['Class'].value_counts())

# Create dropout target (L=Low performance = dropout risk)
df['dropout'] = (df['Class'] == 'L').astype(int)

# Feature Engineering
print("\nFeature Engineering...")

# Encode categorical variables
categorical_features = ['gender', 'Nationality', 'PlaceofBirth', 'StageID', 'GradeID', 
                       'SectionID', 'Topic', 'Semester', 'Relation', 'ParentAnsweringSurvey',
                       'ParentschoolSatisfaction', 'StudentAbsenceDays']

numerical_features = ['raisedhands', 'VisITedResources', 'AnnouncementsView', 'Discussion']

# Create preprocessing pipeline
preprocessor = Pipeline([
    ('scaler', StandardScaler())
])

# Encode categorical variables
label_encoders = {}
for col in categorical_features:
    le = LabelEncoder()
    df[col + '_encoded'] = le.fit_transform(df[col])
    label_encoders[col] = le

# Prepare features
features = numerical_features + [col + '_encoded' for col in categorical_features]
X = df[features]
y = df['dropout']

print(f"Features: {len(features)}")
print(f"Target distribution: {y.value_counts()}")

# Split data
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

# Train Random Forest model
print("\nTraining Random Forest model...")
rf_model = RandomForestClassifier(
    n_estimators=100,
    max_depth=10,
    min_samples_split=5,
    min_samples_leaf=2,
    random_state=42,
    class_weight='balanced'
)

# Create full pipeline
pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('classifier', rf_model)
])

# Train model
pipeline.fit(X_train, y_train)

# Evaluate model
print("\nModel Evaluation:")
y_pred = pipeline.predict(X_test)
y_pred_proba = pipeline.predict_proba(X_test)[:, 1]

print(f"ROC AUC Score: {roc_auc_score(y_test, y_pred_proba):.3f}")
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# Cross-validation
cv_scores = cross_val_score(pipeline, X, y, cv=5, scoring='roc_auc')
print(f"Cross-validation ROC AUC: {cv_scores.mean():.3f} (+/- {cv_scores.std() * 2:.3f})")

# Feature importance
feature_importance = rf_model.feature_importances_
feature_names = features
importance_df = pd.DataFrame({
    'feature': feature_names,
    'importance': feature_importance
}).sort_values('importance', ascending=False)

print("\nTop 10 Important Features:")
print(importance_df.head(10))

# Save model and preprocessing
print("\nSaving model and preprocessing...")
joblib.dump(pipeline, 'dropout_model.pkl')
joblib.dump(label_encoders, 'label_encoders.pkl')
joblib.dump(features, 'feature_list.pkl')

# Generate predictions for all students
print("\nGenerating predictions...")
df['risk_score'] = pipeline.predict_proba(X)[:, 1]
df['risk_label'] = pd.cut(df['risk_score'], 
                         bins=[0, 0.3, 0.7, 1.0], 
                         labels=['Low', 'Medium', 'High'])

# Create predictions file
predictions_df = df[['gender', 'Nationality', 'PlaceofBirth', 'risk_score', 'risk_label', 'dropout']].copy()
predictions_df['student_id'] = range(1, len(predictions_df) + 1)
predictions_df['predicted_dropout'] = (df['risk_score'] > 0.5).astype(int)

# Reorder columns
predictions_df = predictions_df[['student_id', 'risk_score', 'risk_label', 'predicted_dropout']]

predictions_df.to_csv('predictions.csv', index=False)
print(f"Predictions saved to predictions.csv")

# Create visualization
plt.figure(figsize=(12, 8))

# Feature importance plot
plt.subplot(2, 2, 1)
top_features = importance_df.head(10)
plt.barh(range(len(top_features)), top_features['importance'])
plt.yticks(range(len(top_features)), top_features['feature'])
plt.title('Top 10 Feature Importance')
plt.xlabel('Importance')

# Risk distribution
plt.subplot(2, 2, 2)
df['risk_label'].value_counts().plot(kind='bar')
plt.title('Risk Level Distribution')
plt.ylabel('Number of Students')

# ROC Curve (simplified)
plt.subplot(2, 2, 3)
from sklearn.metrics import roc_curve
fpr, tpr, _ = roc_curve(y_test, y_pred_proba)
plt.plot(fpr, tpr, label=f'ROC AUC = {roc_auc_score(y_test, y_pred_proba):.3f}')
plt.plot([0, 1], [0, 1], 'k--')
plt.xlabel('False Positive Rate')
plt.ylabel('True Positive Rate')
plt.title('ROC Curve')
plt.legend()

# Confusion Matrix
plt.subplot(2, 2, 4)
cm = confusion_matrix(y_test, y_pred)
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues')
plt.title('Confusion Matrix')
plt.ylabel('Actual')
plt.xlabel('Predicted')

plt.tight_layout()
plt.savefig('model_evaluation.png', dpi=300, bbox_inches='tight')
print("Evaluation plots saved to model_evaluation.png")

print("\n=== Summary ===")
print(f"Total students: {len(df)}")
print(f"High risk students: {len(df[df['risk_label'] == 'High'])}")
print(f"Medium risk students: {len(df[df['risk_label'] == 'Medium'])}")
print(f"Low risk students: {len(df[df['risk_label'] == 'Low'])}")
print(f"Model ROC AUC: {roc_auc_score(y_test, y_pred_proba):.3f}")
