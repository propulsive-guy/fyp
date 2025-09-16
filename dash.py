import streamlit as st
import requests
import pandas as pd
import json

# --- Page Configuration ---
# The page configuration must be the first Streamlit command in your script.
st.set_page_config(
    page_title="AI PDF Evaluator",
    page_icon="📝",
    layout="wide"
)

# --- App Title and Description ---
st.title("📝 AI-Powered PDF Answer Evaluator")
st.markdown("""
Welcome to the AI PDF Evaluator! This tool uses Google's Gemini model to evaluate a student's answer sheet against a model answer key.
Simply upload both PDF documents below and click 'Evaluate' to begin.
""")

# --- API Configuration ---
# This is the endpoint for your running Flask server.
# Make sure the Flask app (app.py) is running for this to work.
FLASK_API_URL = "http://127.0.0.1:5000/evaluate"

# --- Main Application ---
st.header("Upload Your Documents")

# Use columns for a cleaner layout
col1, col2 = st.columns(2)

with col1:
    model_pdf = st.file_uploader(
        "**Upload the Model Answer PDF**",
        type="pdf",
        help="Upload the official answer key or solution set in PDF format."
    )

with col2:
    student_pdf = st.file_uploader(
        "**Upload the Student's Answer PDF**",
        type="pdf",
        help="Upload the student's completed answer sheet in PDF format."
    )

st.markdown("---") # Visual separator

# The evaluation button
if st.button("🚀 Evaluate Answers", type="primary", use_container_width=True):
    # 1. Validation: Check if both files are uploaded
    if model_pdf is not None and student_pdf is not None:
        with st.spinner("The AI is reading the PDFs and evaluating the answers... This might take a moment. 🧠"):
            try:
                # 2. Prepare files for the API request
                files = {
                    'model_pdf': (model_pdf.name, model_pdf.getvalue(), 'application/pdf'),
                    'student_pdf': (student_pdf.name, student_pdf.getvalue(), 'application/pdf')
                }

                # 3. Make the POST request to the Flask backend
                response = requests.post(FLASK_API_URL, files=files, timeout=300) # 5-minute timeout

                # 4. Handle the response
                if response.status_code == 200:
                    st.success("✅ Evaluation Complete!")
                    
                    results = response.json()

                    # Display results in a more structured way
                    st.subheader("📊 Evaluation Results")

                    try:
                        # Convert results to a pandas DataFrame for nice table display
                        df = pd.DataFrame(results)
                        
                        # --- Display Metrics ---
                        total_score = df['score'].sum()
                        max_score = len(df) * 10
                        percentage = (total_score / max_score) * 100 if max_score > 0 else 0
                        
                        st.metric(label="**Overall Score**", value=f"{total_score} / {max_score}", delta=f"{percentage:.2f}%")
                        
                        # --- Display Detailed Breakdown Table ---
                        st.dataframe(df, use_container_width=True)

                    except Exception as e:
                        st.error("Could not parse the evaluation results. Displaying raw data.")
                        st.json(results)

                else:
                    # Handle server-side errors
                    error_data = response.json()
                    st.error(f"❌ An error occurred during evaluation (Status Code: {response.status_code})")
                    st.error(f"**Server Message:** {error_data.get('error', 'No error message provided.')}")
                    if 'raw_model_output' in error_data:
                        st.code(f"Raw AI Output:\n{error_data['raw_model_output']}", language='text')

            except requests.exceptions.RequestException as e:
                st.error(f"🔌 Connection Error: Could not connect to the evaluation server.")
                st.info("Please ensure the Flask backend server (`app.py`) is running and accessible.")
            except Exception as e:
                st.error(f"An unexpected error occurred: {e}")

    else:
        # Show an error if files are missing
        st.warning("⚠️ Please upload both the model answer and the student's answer PDFs before evaluating.")

# --- Footer ---
st.markdown("---")
st.markdown("Powered by **Google Gemini** and built with **Streamlit**.")