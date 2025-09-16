import os
import io
import json
import logging
from flask import Flask, request, jsonify
from dotenv import load_dotenv
import google.generativeai as genai
import fitz  
from PIL import Image


logging.basicConfig(level=logging.INFO)


app = Flask(__name__)


try:
    api_key = "AIzaSyD9ujxl0VMojzGZsU-_HeINhfNtMY2Ziys"
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found in .env file or environment variables.")
    genai.configure(api_key=api_key)
    logging.info("Gemini API configured successfully.")
except Exception as e:
    logging.error(f"Error configuring Gemini API: {e}")

    exit()



def process_pdf_to_parts(file_storage):
    """
    Extracts text and images from an uploaded PDF file.
    Returns a list of parts (text and PIL.Image objects) for the Gemini API.
    """
    parts = []
    try:
      
        pdf_bytes = file_storage.read()
        
        pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")

        for page_num in range(len(pdf_document)):
            page = pdf_document.load_page(page_num)
            
        
            text = page.get_text()
            if text.strip(): 
                parts.append(text)

           
            image_list = page.get_images(full=True)
            for img_index, img in enumerate(image_list):
                xref = img[0]
                base_image = pdf_document.extract_image(xref)
                image_bytes = base_image["image"]
                
         
                image = Image.open(io.BytesIO(image_bytes))
                parts.append(image)
                logging.info(f"Extracted image from page {page_num + 1}")

        pdf_document.close()
        logging.info(f"Successfully processed PDF: {file_storage.filename}")

    except Exception as e:
        logging.error(f"Error processing PDF {file_storage.filename}: {e}")
        raise
        
    return parts



@app.route('/evaluate', methods=['POST'])
def evaluate_answers():
    """
    API endpoint to evaluate a student's PDF against a model answer PDF.
    """
    logging.info("Received request for /evaluate")

   
    if 'student_pdf' not in request.files or 'model_pdf' not in request.files:
        return jsonify({"error": "Both 'student_pdf' and 'model_pdf' files are required."}), 400

    student_file = request.files['student_pdf']
    model_file = request.files['model_pdf']

    if student_file.filename == '' or model_file.filename == '':
        return jsonify({"error": "File names cannot be empty."}), 400


    try:
        logging.info("Processing model answer PDF...")
        model_answer_parts = process_pdf_to_parts(model_file)
        
        logging.info("Processing student answer PDF...")
        student_answer_parts = process_pdf_to_parts(student_file)
    except Exception as e:
        return jsonify({"error": f"Failed to process PDF files. Reason: {e}"}), 500

 
    try:
       
        model = genai.GenerativeModel('gemini-1.5-flash-latest') 

  
        prompt_parts = [
            "You are an expert AI teaching assistant. Your task is to evaluate a student's answer sheet against a model answer key.",
            "You will be given the content (text and images) from two documents: the **Model Answer** and the **Student's Answer**.",
            "\n--- START OF MODEL ANSWER ---\n",
            *model_answer_parts,
            "\n--- END OF MODEL ANSWER ---\n",
            "\n--- START OF STUDENT'S ANSWER ---\n",
            *student_answer_parts,
            "\n--- END OF STUDENT'S ANSWER ---\n",
            "\n**INSTRUCTIONS:**\n",
            "1.  Go through the documents question by question.",
            "2.  For each question, compare the student's answer (including any text, diagrams, or images) to the corresponding model answer.",
            "3.  Evaluate the student's response for correctness, completeness, and accuracy.",
            "4.  For questions involving images or diagrams, visually compare the student's drawing to the model answer's drawing. Note any differences, omissions, or errors.",
            "5.  Assign a score from 0 to 10 for **each question**.",
            "6.  Provide brief, constructive feedback explaining the reason for the score.",
            "7.  Your final output **MUST** be a valid JSON object. Do not add any text or markdown formatting before or after the JSON object.",
            "8.  The JSON object should be a list, where each item represents a question and has the following keys: 'question_number', 'score', and 'feedback'.",
            "Example format: ```json\n[{\"question_number\": 1, \"score\": 8, \"feedback\": \"The definition was correct but the example was incomplete.\"}, {\"question_number\": 2, \"score\": 10, \"feedback\": \"Excellent. The diagram was accurate and well-labeled.\"}]```"
        ]
        
        logging.info("Sending request to Gemini API...")
        response = model.generate_content(prompt_parts)
        
     
        cleaned_response_text = response.text.strip().replace("```json", "").replace("```", "").strip()
        
        logging.info("Received response from Gemini API.")
        
       
        evaluation_result = json.loads(cleaned_response_text)
        
        return jsonify(evaluation_result), 200

    except Exception as e:
        logging.error(f"An error occurred during Gemini API call or response parsing: {e}")
       
        raw_text = "N/A"
        if 'response' in locals() and hasattr(response, 'text'):
            raw_text = response.text
        return jsonify({"error": "Failed to get a valid evaluation from the AI model.", "details": str(e), "raw_model_output": raw_text}), 500



if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
