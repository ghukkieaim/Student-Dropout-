import json
import csv
from collections import Counter
import webbrowser
import http.server
import socketserver
import urllib.parse
import os

# Load data
def load_model():
    try:
        with open('simple_model.json', 'r') as f:
            return json.load(f)
    except:
        return None

def load_predictions():
    try:
        predictions = []
        with open('predictions.csv', 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                predictions.append(row)
        return predictions
    except:
        return None

def load_sample_data():
    try:
        data = []
        with open('data/sample_data.csv', 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        return data
    except:
        return None

# HTML Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Student Dropout Early Warning System</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .stat-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
        }
        .stat-number {
            font-size: 2em;
            font-weight: bold;
        }
        .stat-label {
            font-size: 0.9em;
            opacity: 0.9;
        }
        .risk-high { background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%); }
        .risk-medium { background: linear-gradient(135deg, #feca57 0%, #ff9ff3 100%); }
        .risk-low { background: linear-gradient(135deg, #48dbfb 0%, #0abde3 100%); }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #f8f9fa;
            font-weight: bold;
        }
        .risk-badge {
            padding: 4px 8px;
            border-radius: 4px;
            color: white;
            font-size: 0.8em;
        }
        .risk-high-badge { background-color: #dc3545; }
        .risk-medium-badge { background-color: #ffc107; color: #000; }
        .risk-low-badge { background-color: #28a745; }
        
        .tabs {
            display: flex;
            border-bottom: 2px solid #ddd;
            margin-bottom: 20px;
        }
        .tab {
            padding: 10px 20px;
            cursor: pointer;
            border: none;
            background: none;
            font-size: 16px;
        }
        .tab.active {
            border-bottom: 2px solid #007bff;
            color: #007bff;
        }
        .tab-content {
            display: none;
        }
        .tab-content.active {
            display: block;
        }
        
        .student-card {
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
        }
        .risk-score {
            font-size: 2em;
            font-weight: bold;
            text-align: center;
            padding: 20px;
            border-radius: 10px;
            margin: 10px 0;
        }
        .risk-score.high { background-color: #ffebee; color: #c62828; }
        .risk-score.medium { background-color: #fff3e0; color: #ef6c00; }
        .risk-score.low { background-color: #e8f5e8; color: #2e7d32; }
        
        .engagement-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 10px;
            margin: 20px 0;
        }
        .engagement-item {
            text-align: center;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 5px;
        }
        .engagement-value {
            font-size: 1.5em;
            font-weight: bold;
            color: #007bff;
        }
        
        .alert {
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
        }
        .alert-danger {
            background-color: #f8d7da;
            border: 1px solid #f5c6cb;
            color: #721c24;
        }
        .alert-warning {
            background-color: #fff3cd;
            border: 1px solid #ffeaa7;
            color: #856404;
        }
        .alert-success {
            background-color: #d4edda;
            border: 1px solid #c3e6cb;
            color: #155724;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎓 Student Dropout Early Warning System</h1>
        
        <div class="tabs">
            <button class="tab active" onclick="showTab('dashboard')">📊 Dashboard</button>
            <button class="tab" onclick="showTab('students')">👥 Student Analysis</button>
        </div>
        
        <div id="dashboard" class="tab-content active">
            <h2>📊 Risk Dashboard</h2>
            
            <div class="stats">
                <div class="stat-card">
                    <div class="stat-number">{total_students}</div>
                    <div class="stat-label">Total Students</div>
                </div>
                <div class="stat-card risk-high">
                    <div class="stat-number">{high_risk_count}</div>
                    <div class="stat-label">High Risk Students</div>
                </div>
                <div class="stat-card risk-medium">
                    <div class="stat-number">{medium_risk_count}</div>
                    <div class="stat-label">Medium Risk Students</div>
                </div>
                <div class="stat-card risk-low">
                    <div class="stat-number">{low_risk_count}</div>
                    <div class="stat-label">Low Risk Students</div>
                </div>
            </div>
            
            <h3>🚨 Top High-Risk Students</h3>
            <table>
                <thead>
                    <tr>
                        <th>Student ID</th>
                        <th>Risk Score</th>
                        <th>Risk Level</th>
                        <th>Predicted Dropout</th>
                    </tr>
                </thead>
                <tbody>
                    {high_risk_table}
                </tbody>
            </table>
            
            <h3>📋 All Students</h3>
            <table>
                <thead>
                    <tr>
                        <th>Student ID</th>
                        <th>Risk Score</th>
                        <th>Risk Level</th>
                        <th>Predicted Dropout</th>
                    </tr>
                </thead>
                <tbody>
                    {all_students_table}
                </tbody>
            </table>
        </div>
        
        <div id="students" class="tab-content">
            <h2>👥 Individual Student Analysis</h2>
            
            <div style="margin-bottom: 20px;">
                <label for="studentSelect">Select a student:</label>
                <select id="studentSelect" onchange="showStudentDetails()">
                    {student_options}
                </select>
            </div>
            
            <div id="studentDetails">
                {student_details_html}
            </div>
        </div>
    </div>
    
    <script>
        function showTab(tabName) {
            // Hide all tabs
            const tabs = document.querySelectorAll('.tab-content');
            tabs.forEach(tab => tab.classList.remove('active'));
            
            // Remove active class from all tab buttons
            const tabButtons = document.querySelectorAll('.tab');
            tabButtons.forEach(button => button.classList.remove('active'));
            
            // Show selected tab
            document.getElementById(tabName).classList.add('active');
            event.target.classList.add('active');
        }
        
        function showStudentDetails() {
            const select = document.getElementById('studentSelect');
            const studentId = select.value;
            
            // This would typically load student details via AJAX
            // For now, we'll just show a message
            const detailsDiv = document.getElementById('studentDetails');
            detailsDiv.innerHTML = '<p>Loading student details...</p>';
            
            // In a real implementation, this would fetch data from the server
            setTimeout(() => {
                // Reload the page to show updated student details
                window.location.reload();
            }, 500);
        }
    </script>
</body>
</html>
"""

class StudentHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.serve_dashboard()
        else:
            super().do_GET()
    
    def serve_dashboard(self):
        # Load data
        predictions = load_predictions()
        sample_data = load_sample_data()
        
        if not predictions or not sample_data:
            self.send_error(500, "Could not load data")
            return
        
        # Calculate statistics
        total_students = len(predictions)
        high_risk_count = len([p for p in predictions if p['risk_label'] == 'High'])
        medium_risk_count = len([p for p in predictions if p['risk_label'] == 'Medium'])
        low_risk_count = len([p for p in predictions if p['risk_label'] == 'Low'])
        
        # Sort high-risk students
        high_risk_students = sorted(
            [p for p in predictions if p['risk_label'] == 'High'],
            key=lambda x: float(x['risk_score']),
            reverse=True
        )
        
        # Generate high-risk table
        high_risk_table = ""
        for student in high_risk_students[:10]:
            risk_class = f"risk-{student['risk_label'].lower()}-badge"
            dropout_text = "Yes" if student['predicted_dropout'] == '1' else "No"
            high_risk_table += f"""
                <tr>
                    <td>{student['student_id']}</td>
                    <td>{student['risk_score']}</td>
                    <td><span class="risk-badge {risk_class}">{student['risk_label']}</span></td>
                    <td>{dropout_text}</td>
                </tr>
            """
        
        # Generate all students table
        all_students_table = ""
        for student in predictions:
            risk_class = f"risk-{student['risk_label'].lower()}-badge"
            dropout_text = "Yes" if student['predicted_dropout'] == '1' else "No"
            all_students_table += f"""
                <tr>
                    <td>{student['student_id']}</td>
                    <td>{student['risk_score']}</td>
                    <td><span class="risk-badge {risk_class}">{student['risk_label']}</span></td>
                    <td>{dropout_text}</td>
                </tr>
            """
        
        # Generate student options
        student_options = ""
        for student in predictions:
            student_options += f'<option value="{student["student_id"]}">Student {student["student_id"]}</option>'
        
        # Generate student details for first student
        student_details_html = ""
        if predictions and sample_data:
            first_student = predictions[0]
            student_idx = int(first_student['student_id']) - 1
            if student_idx < len(sample_data):
                student_data = sample_data[student_idx]
                
                risk_class = f"risk-{first_student['risk_label'].lower()}"
                risk_score_class = f"risk-score {risk_class}"
                
                student_details_html = f"""
                    <div class="student-card">
                        <h3>Student {first_student['student_id']} Details</h3>
                        
                        <div class="{risk_score_class}">
                            Risk Score: {first_student['risk_score']}<br>
                            Risk Level: {first_student['risk_label']}
                        </div>
                        
                        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                            <div>
                                <h4>Basic Information</h4>
                                <p><strong>Gender:</strong> {student_data['gender']}</p>
                                <p><strong>Nationality:</strong> {student_data['Nationality']}</p>
                                <p><strong>Grade:</strong> {student_data['GradeID']}</p>
                                <p><strong>Topic:</strong> {student_data['Topic']}</p>
                            </div>
                            <div>
                                <h4>Family Information</h4>
                                <p><strong>Relation:</strong> {student_data['Relation']}</p>
                                <p><strong>Parent Survey:</strong> {student_data['ParentAnsweringSurvey']}</p>
                                <p><strong>Parent Satisfaction:</strong> {student_data['ParentschoolSatisfaction']}</p>
                                <p><strong>Absence Days:</strong> {student_data['StudentAbsenceDays']}</p>
                            </div>
                        </div>
                        
                        <h4>📊 Engagement Metrics</h4>
                        <div class="engagement-grid">
                            <div class="engagement-item">
                                <div class="engagement-value">{student_data['raisedhands']}</div>
                                <div>Raised Hands</div>
                            </div>
                            <div class="engagement-item">
                                <div class="engagement-value">{student_data['VisITedResources']}</div>
                                <div>Resources Visited</div>
                            </div>
                            <div class="engagement-item">
                                <div class="engagement-value">{student_data['AnnouncementsView']}</div>
                                <div>Announcements Viewed</div>
                            </div>
                            <div class="engagement-item">
                                <div class="engagement-value">{student_data['Discussion']}</div>
                                <div>Discussion Posts</div>
                            </div>
                        </div>
                        
                        <h4>💡 Recommendations</h4>
                        {self.get_recommendations(first_student['risk_label'], student_data)}
                    </div>
                """
        
        # Generate HTML
        html = HTML_TEMPLATE.format(
            total_students=total_students,
            high_risk_count=high_risk_count,
            medium_risk_count=medium_risk_count,
            low_risk_count=low_risk_count,
            high_risk_table=high_risk_table,
            all_students_table=all_students_table,
            student_options=student_options,
            student_details_html=student_details_html
        )
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def get_recommendations(self, risk_level, student_data):
        if risk_level == 'High':
            return """
                <div class="alert alert-danger">
                    <strong>🚨 Immediate Action Required:</strong><br>
                    • Schedule meeting with student and parents<br>
                    • Provide academic support and tutoring<br>
                    • Monitor attendance closely<br>
                    • Consider counseling services
                </div>
            """
        elif risk_level == 'Medium':
            return """
                <div class="alert alert-warning">
                    <strong>⚠️ Preventive Actions Recommended:</strong><br>
                    • Regular check-ins with advisor<br>
                    • Encourage participation in class activities<br>
                    • Provide additional resources if needed
                </div>
            """
        else:
            return """
                <div class="alert alert-success">
                    <strong>✅ Continue Monitoring:</strong><br>
                    • Maintain regular academic support<br>
                    • Encourage continued engagement<br>
                    • Monitor for any changes in behavior
                </div>
            """

def main():
    # Change to the correct directory
    os.chdir('c:/Users/Muzammil/OneDrive/Desktop/hackathon')
    
    # Check if data exists
    if not os.path.exists('predictions.csv'):
        print("❌ No predictions found. Run 'python simple_train_model.py' first.")
        return
    
    # Start server
    PORT = 8000
    Handler = StudentHandler
    
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"🚀 Starting server at http://localhost:{PORT}")
        print("📊 Student Dropout Early Warning System")
        print("🌐 Open your browser and go to http://localhost:8000")
        print("⏹️  Press Ctrl+C to stop the server")
        
        try:
            # Open browser automatically
            webbrowser.open(f'http://localhost:{PORT}')
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 Server stopped. Goodbye!")

if __name__ == "__main__":
    main()
