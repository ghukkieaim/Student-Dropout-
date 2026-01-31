import streamlit as st
import pandas as pd
import json
import csv
from collections import Counter
import plotly.express as px
import plotly.graph_objects as go

# Load model and data
@st.cache_data
def load_model():
    try:
        with open('simple_model.json', 'r') as f:
            model_data = json.load(f)
        return model_data
    except:
        return None

@st.cache_data
def load_predictions():
    try:
        return pd.read_csv('predictions.csv')
    except:
        return None

@st.cache_data
def load_sample_data():
    try:
        return pd.read_csv('data/sample_data.csv')
    except:
        return None

def predict_risk(student_data, model_data):
    """Simple risk prediction function"""
    train_data = model_data['train_data']
    encodings = model_data['encodings']
    
    # Encode student data
    for col, encoding in encodings.items():
        if col in student_data:
            student_data[col + '_encoded'] = encoding.get(student_data[col], 0)
    
    # Calculate risk score
    features = ['raisedhands', 'VisITedResources', 'AnnouncementsView', 'Discussion']
    
    scores = []
    for train_row in train_data:
        score = 0
        for feat in features:
            try:
                diff = abs(int(student_data[feat]) - int(train_row[feat]))
                score += diff
            except:
                score += 10
        
        cat_features = ['gender_encoded', 'ParentAnsweringSurvey_encoded', 'ParentschoolSatisfaction_encoded']
        for feat in cat_features:
            if student_data.get(feat) == train_row.get(feat):
                score -= 5
        
        scores.append((score, train_row['dropout']))
    
    scores.sort()
    nearest = scores[:3]
    dropout_votes = sum(1 for _, label in nearest if label == '1')
    risk_score = dropout_votes / 3
    
    # Determine risk level
    if risk_score > 0.7:
        risk_label = 'High'
    elif risk_score > 0.3:
        risk_label = 'Medium'
    else:
        risk_label = 'Low'
    
    return risk_score, risk_label

def get_risk_factors(student_data, model_data):
    """Get key risk factors for a student"""
    factors = []
    
    # Check engagement metrics
    engagement_features = {
        'raisedhands': 'Class participation (raised hands)',
        'VisITedResources': 'Resource usage',
        'AnnouncementsView': 'Announcement engagement',
        'Discussion': 'Discussion participation'
    }
    
    for feat, description in engagement_features.items():
        try:
            value = int(student_data[feat])
            if value < 20:
                factors.append(f"Low {description} ({value})")
            elif value < 40:
                factors.append(f"Moderate {description} ({value})")
        except:
            factors.append(f"Missing {description}")
    
    # Check parental factors
    if student_data.get('ParentschoolSatisfaction') == 'Bad':
        factors.append("Parent dissatisfaction with school")
    
    if student_data.get('ParentAnsweringSurvey') == 'No':
        factors.append("Parent not engaged in surveys")
    
    # Check attendance
    if student_data.get('StudentAbsenceDays') == 'Above-7':
        factors.append("High absenteeism")
    
    return factors

def main():
    st.set_page_config(
        page_title="Student Dropout Early Warning System",
        page_icon="⚠️",
        layout="wide"
    )
    
    st.title("🎓 Student Dropout Early Warning System")
    st.markdown("Identify students at risk of dropping out and provide early intervention.")
    
    # Load data
    model_data = load_model()
    predictions_df = load_predictions()
    sample_data = load_sample_data()
    
    if model_data is None or predictions_df is None or sample_data is None:
        st.error("❌ Could not load model or data. Please run the training script first.")
        return
    
    # Sidebar
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox("Choose a page", ["📊 Dashboard", "👥 Student Analysis", "📤 Upload New Data"])
    
    if page == "📊 Dashboard":
        st.header("📊 Risk Dashboard")
        
        # Summary statistics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Students", len(predictions_df))
        
        with col2:
            high_risk = len(predictions_df[predictions_df['risk_label'] == 'High'])
            st.metric("High Risk Students", high_risk, delta=f"{high_risk/len(predictions_df)*100:.1f}%")
        
        with col3:
            medium_risk = len(predictions_df[predictions_df['risk_label'] == 'Medium'])
            st.metric("Medium Risk Students", medium_risk)
        
        with col4:
            low_risk = len(predictions_df[predictions_df['risk_label'] == 'Low'])
            st.metric("Low Risk Students", low_risk)
        
        # Risk distribution chart
        st.subheader("Risk Distribution")
        fig = px.pie(
            predictions_df, 
            names='risk_label', 
            title='Student Risk Levels',
            color_discrete_map={'High': 'red', 'Medium': 'orange', 'Low': 'green'}
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Risk score distribution
        st.subheader("Risk Score Distribution")
        fig = px.histogram(
            predictions_df, 
            x='risk_score', 
            nbins=10,
            title='Risk Score Distribution',
            color='risk_label',
            color_discrete_map={'High': 'red', 'Medium': 'orange', 'Low': 'green'}
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Top high-risk students
        st.subheader("🚨 Top High-Risk Students")
        top_high_risk = predictions_df[predictions_df['risk_label'] == 'High'].nlargest(10, 'risk_score')
        
        if not top_high_risk.empty:
            fig = go.Figure(data=[
                go.Bar(
                    x=top_high_risk['student_id'].astype(str),
                    y=top_high_risk['risk_score'],
                    marker_color='red',
                    text=top_high_risk['risk_score'].round(2),
                    textposition='auto'
                )
            ])
            fig.update_layout(
                title='Top 10 High-Risk Students',
                xaxis_title='Student ID',
                yaxis_title='Risk Score'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No high-risk students identified.")
    
    elif page == "👥 Student Analysis":
        st.header("👥 Individual Student Analysis")
        
        # Student selection
        student_ids = predictions_df['student_id'].tolist()
        selected_student = st.selectbox("Select a student to analyze:", student_ids)
        
        if selected_student:
            # Get student data
            student_idx = selected_student - 1
            if student_idx < len(sample_data):
                student_data = sample_data.iloc[student_idx].to_dict()
                student_prediction = predictions_df[predictions_df['student_id'] == selected_student].iloc[0]
                
                # Display student info
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.subheader(f"Student {selected_student} Information")
                    
                    info_cols = st.columns(3)
                    with info_cols[0]:
                        st.write("**Basic Info:**")
                        st.write(f"Gender: {student_data['gender']}")
                        st.write(f"Nationality: {student_data['Nationality']}")
                        st.write(f"Grade: {student_data['GradeID']}")
                    
                    with info_cols[1]:
                        st.write("**Academic Info:**")
                        st.write(f"Stage: {student_data['StageID']}")
                        st.write(f"Topic: {student_data['Topic']}")
                        st.write(f"Section: {student_data['SectionID']}")
                    
                    with info_cols[2]:
                        st.write("**Family Info:**")
                        st.write(f"Relation: {student_data['Relation']}")
                        st.write(f"Parent Survey: {student_data['ParentAnsweringSurvey']}")
                        st.write(f"Parent Satisfaction: {student_data['ParentschoolSatisfaction']}")
                
                with col2:
                    # Risk score display
                    risk_score = student_prediction['risk_score']
                    risk_label = student_prediction['risk_label']
                    
                    st.subheader("Risk Assessment")
                    
                    # Color-coded risk score
                    if risk_label == 'High':
                        color = "red"
                        emoji = "🚨"
                    elif risk_label == 'Medium':
                        color = "orange"
                        emoji = "⚠️"
                    else:
                        color = "green"
                        emoji = "✅"
                    
                    st.markdown(f"<h2 style='color: {color};'>{emoji} Risk Score: {risk_score:.2f}</h2>", unsafe_allow_html=True)
                    st.markdown(f"<h3 style='color: {color};'>Risk Level: {risk_label}</h3>", unsafe_allow_html=True)
                    
                    if risk_score > 0.5:
                        st.markdown("**🔴 Predicted Dropout Risk: Yes**")
                    else:
                        st.markdown("**🟢 Predicted Dropout Risk: No**")
                
                # Engagement metrics
                st.subheader("📊 Engagement Metrics")
                engagement_data = {
                    'Raised Hands': int(student_data['raisedhands']),
                    'Visited Resources': int(student_data['VisITedResources']),
                    'Viewed Announcements': int(student_data['AnnouncementsView']),
                    'Discussion Participation': int(student_data['Discussion'])
                }
                
                engagement_df = pd.DataFrame(list(engagement_data.items()), columns=['Metric', 'Value'])
                
                fig = px.bar(
                    engagement_df, 
                    x='Metric', 
                    y='Value',
                    title='Student Engagement Metrics',
                    color='Value',
                    color_continuous_scale='RdYlGn_r'
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Risk factors
                st.subheader("🔍 Risk Factors Analysis")
                risk_factors = get_risk_factors(student_data, model_data)
                
                if risk_factors:
                    for factor in risk_factors:
                        st.write(f"⚠️ {factor}")
                else:
                    st.write("✅ No significant risk factors identified")
                
                # Recommendations
                st.subheader("💡 Recommendations")
                
                if risk_label == 'High':
                    st.write("🚨 **Immediate Action Required:**")
                    st.write("- Schedule meeting with student and parents")
                    st.write("- Provide academic support and tutoring")
                    st.write("- Monitor attendance closely")
                    st.write("- Consider counseling services")
                elif risk_label == 'Medium':
                    st.write("⚠️ **Preventive Actions Recommended:**")
                    st.write("- Regular check-ins with advisor")
                    st.write("- Encourage participation in class activities")
                    st.write("- Provide additional resources if needed")
                else:
                    st.write("✅ **Continue Monitoring:**")
                    st.write("- Maintain regular academic support")
                    st.write("- Encourage continued engagement")
                    st.write("- Monitor for any changes in behavior")
    
    elif page == "📤 Upload New Data":
        st.header("📤 Upload New Student Data")
        
        st.write("Upload a CSV file with student data to get dropout risk predictions.")
        
        # File upload
        uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
        
        if uploaded_file is not None:
            try:
                # Read uploaded data
                new_data = pd.read_csv(uploaded_file)
                st.write("📋 Data Preview:")
                st.dataframe(new_data.head())
                
                # Validate required columns
                required_columns = ['gender', 'Nationality', 'PlaceofBirth', 'StageID', 'GradeID', 
                                  'SectionID', 'Topic', 'Semester', 'Relation', 'raisedhands', 
                                  'VisITedResources', 'AnnouncementsView', 'Discussion', 
                                  'ParentAnsweringSurvey', 'ParentschoolSatisfaction', 'StudentAbsenceDays']
                
                missing_columns = [col for col in required_columns if col not in new_data.columns]
                
                if missing_columns:
                    st.error(f"❌ Missing required columns: {', '.join(missing_columns)}")
                else:
                    st.success("✅ Data format validated!")
                    
                    if st.button("🔮 Generate Predictions"):
                        # Generate predictions for new data
                        st.write("🔄 Processing predictions...")
                        
                        predictions = []
                        for idx, row in new_data.iterrows():
                            student_data = row.to_dict()
                            risk_score, risk_label = predict_risk(student_data, model_data)
                            
                            predictions.append({
                                'student_id': idx + 1,
                                'risk_score': round(risk_score, 3),
                                'risk_label': risk_label,
                                'predicted_dropout': 1 if risk_score > 0.5 else 0
                            })
                        
                        predictions_df_new = pd.DataFrame(predictions)
                        
                        # Display results
                        st.subheader("📊 Prediction Results")
                        
                        # Summary
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Total Students", len(predictions_df_new))
                        with col2:
                            high_risk = len(predictions_df_new[predictions_df_new['risk_label'] == 'High'])
                            st.metric("High Risk", high_risk)
                        with col3:
                            avg_risk = predictions_df_new['risk_score'].mean()
                            st.metric("Average Risk Score", f"{avg_risk:.3f}")
                        
                        # Results table
                        st.subheader("📋 Detailed Results")
                        st.dataframe(predictions_df_new)
                        
                        # Download results
                        csv = predictions_df_new.to_csv(index=False)
                        st.download_button(
                            label="📥 Download Predictions",
                            data=csv,
                            file_name="dropout_predictions.csv",
                            mime="text/csv"
                        )
                        
                        # High-risk students alert
                        high_risk_students = predictions_df_new[predictions_df_new['risk_label'] == 'High']
                        if not high_risk_students.empty:
                            st.subheader("🚨 High-Risk Students Requiring Immediate Attention")
                            st.dataframe(high_risk_students)
            
            except Exception as e:
                st.error(f"❌ Error processing file: {str(e)}")
        
        # Show expected format
        st.subheader("📄 Expected CSV Format")
        st.write("Your CSV should include the following columns:")
        cols = ['gender', 'Nationality', 'PlaceofBirth', 'StageID', 'GradeID', 
               'SectionID', 'Topic', 'Semester', 'Relation', 'raisedhands', 
               'VisITedResources', 'AnnouncementsView', 'Discussion', 
               'ParentAnsweringSurvey', 'ParentschoolSatisfaction', 'StudentAbsenceDays']
        
        format_df = pd.DataFrame({'Required Columns': cols})
        st.dataframe(format_df)
        
        st.write("📝 **Sample Data Format:**")
        sample_format = pd.DataFrame({
            'gender': ['M', 'F'],
            'Nationality': ['KW', 'USA'],
            'PlaceofBirth': ['Kuwaitt', 'USA'],
            'StageID': ['lowerlevel', 'middlelevel'],
            'GradeID': ['Grade-4', 'Grade-7'],
            'SectionID': ['A', 'B'],
            'Topic': ['IT', 'Math'],
            'Semester': ['F', 'S'],
            'Relation': ['Father', 'Mother'],
            'raisedhands': [50, 80],
            'VisITedResources': [60, 90],
            'AnnouncementsView': [40, 70],
            'Discussion': [20, 50],
            'ParentAnsweringSurvey': ['Yes', 'No'],
            'ParentschoolSatisfaction': ['Good', 'Bad'],
            'StudentAbsenceDays': ['Above-7', 'Below-7']
        })
        st.dataframe(sample_format)

if __name__ == "__main__":
    main()
