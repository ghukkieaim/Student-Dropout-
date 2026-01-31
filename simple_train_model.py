import csv
import json
from collections import Counter, defaultdict
import math

# Simple data loading
def load_data(filename):
    data = []
    with open(filename, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append(row)
    return data

# Simple encoding
def encode_categorical(data, columns):
    encodings = {}
    for col in columns:
        unique_values = set(row[col] for row in data)
        encodings[col] = {val: i for i, val in enumerate(unique_values)}
        for row in data:
            row[col + '_encoded'] = encodings[col][row[col]]
    return encodings

# Simple distance-based classifier (k-NN inspired)
def simple_classifier(train_data, test_row, k=3):
    # Calculate simple similarity score based on key features
    features = ['raisedhands', 'VisITedResources', 'AnnouncementsView', 'Discussion']
    
    scores = []
    for train_row in train_data:
        score = 0
        for feat in features:
            try:
                diff = abs(int(test_row[feat]) - int(train_row[feat]))
                score += diff
            except:
                score += 10  # penalty for missing data
        
        # Add categorical similarity
        cat_features = ['gender_encoded', 'ParentAnsweringSurvey_encoded', 'ParentschoolSatisfaction_encoded']
        for feat in cat_features:
            if test_row.get(feat) == train_row.get(feat):
                score -= 5  # reward for matching categories
        
        scores.append((score, train_row['dropout']))
    
    # Get k nearest (lowest scores)
    scores.sort()
    nearest = scores[:k]
    
    # Vote
    dropout_votes = sum(1 for _, label in nearest if label == '1')
    return dropout_votes / k

# Main training script
def main():
    print("Loading data...")
    data = load_data('data/sample_data.csv')
    
    # Create target variable
    for row in data:
        row['dropout'] = '1' if row['Class'] == 'L' else '0'
    
    print(f"Loaded {len(data)} records")
    print("Class distribution:", Counter(row['Class'] for row in data))
    
    # Encode categorical variables
    categorical_cols = ['gender', 'Nationality', 'PlaceofBirth', 'StageID', 'GradeID', 
                       'SectionID', 'Topic', 'Semester', 'Relation', 'ParentAnsweringSurvey',
                       'ParentschoolSatisfaction', 'StudentAbsenceDays']
    
    encodings = encode_categorical(data, categorical_cols)
    
    # Split data (simple 80/20 split)
    split_idx = int(len(data) * 0.8)
    train_data = data[:split_idx]
    test_data = data[split_idx:]
    
    print(f"Training set: {len(train_data)}, Test set: {len(test_data)}")
    
    # Make predictions
    print("Making predictions...")
    predictions = []
    for row in test_data:
        risk_score = simple_classifier(train_data, row)
        predictions.append({
            'actual': row['dropout'],
            'predicted_score': risk_score,
            'predicted_label': '1' if risk_score > 0.5 else '0'
        })
    
    # Calculate accuracy
    correct = sum(1 for p in predictions if p['actual'] == p['predicted_label'])
    accuracy = correct / len(predictions)
    print(f"Accuracy: {accuracy:.3f}")
    
    # Generate risk scores for all students
    print("Generating risk scores for all students...")
    all_predictions = []
    
    for i, row in enumerate(data):
        risk_score = simple_classifier(train_data, row)
        
        # Determine risk level
        if risk_score > 0.7:
            risk_label = 'High'
        elif risk_score > 0.3:
            risk_label = 'Medium'
        else:
            risk_label = 'Low'
        
        all_predictions.append({
            'student_id': i + 1,
            'risk_score': round(risk_score, 3),
            'risk_label': risk_label,
            'predicted_dropout': 1 if risk_score > 0.5 else 0
        })
    
    # Save predictions
    with open('predictions.csv', 'w', newline='') as f:
        fieldnames = ['student_id', 'risk_score', 'risk_label', 'predicted_dropout']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_predictions)
    
    # Save model (simple approach)
    model_data = {
        'encodings': encodings,
        'train_data': train_data,
        'feature_columns': ['raisedhands', 'VisITedResources', 'AnnouncementsView', 'Discussion',
                           'gender_encoded', 'ParentAnsweringSurvey_encoded', 'ParentschoolSatisfaction_encoded']
    }
    
    with open('simple_model.json', 'w') as f:
        json.dump(model_data, f, indent=2)
    
    # Summary statistics
    risk_counts = Counter(p['risk_label'] for p in all_predictions)
    print("\n=== Risk Distribution ===")
    for risk_level, count in risk_counts.items():
        print(f"{risk_level}: {count} students")
    
    print(f"\nTotal students: {len(all_predictions)}")
    print(f"High risk students: {risk_counts['High']}")
    print(f"Model accuracy: {accuracy:.3f}")
    
    # Feature importance analysis (simple)
    print("\n=== Key Risk Factors ===")
    high_risk_students = [row for row in data if all_predictions[data.index(row)]['risk_label'] == 'High']
    low_risk_students = [row for row in data if all_predictions[data.index(row)]['risk_label'] == 'Low']
    
    if high_risk_students and low_risk_students:
        features = ['raisedhands', 'VisITedResources', 'AnnouncementsView', 'Discussion']
        print("Average values for High vs Low risk students:")
        for feat in features:
            high_avg = sum(int(r[feat]) for r in high_risk_students) / len(high_risk_students)
            low_avg = sum(int(r[feat]) for r in low_risk_students) / len(low_risk_students)
            print(f"{feat}: High={high_avg:.1f}, Low={low_avg:.1f}")
    
    print("\nModel and predictions saved successfully!")

if __name__ == "__main__":
    main()
