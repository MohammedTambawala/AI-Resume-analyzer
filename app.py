import spacy
from flask import Flask, request, jsonify
from flask_cors import CORS
import PyPDF2
import io
import re

app = Flask(__name__)
CORS(app)  # This will allow the frontend to make requests to the backend

# Load the spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading 'en_core_web_sm' model...")
    from spacy.cli import download
    download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

# --- CORE AI LOGIC ---

def parse_sections(text):
    """
    Parses the resume text into sections based on common headings.
    This is the most critical upgrade for contextual analysis.
    """
    sections = {}
    # Expanded list of potential headings for each section
    headings = {
        'contact_info': [r'contact', r'information'],
        'summary': [r'summary', r'objective', r'profile'],
        'experience': [r'experience', r'work history', r'employment'],
        'education': [r'education', r'academic background'],
        'projects': [r'projects', r'personal projects'],
        'skills': [r'skills','technical skills', 'competencies'],
    }
    
    lines = text.split('\n')
    current_section = 'header' # Anything before the first heading
    sections[current_section] = []

    # Simple keyword-based sectioning
    # A more advanced version would use text classification or NER
    for line in lines:
        line_lower = line.strip().lower()
        found_heading = False
        for section_key, keywords in headings.items():
            for keyword in keywords:
                if re.match(f'^{keyword}', line_lower):
                    current_section = section_key
                    sections[current_section] = []
                    found_heading = True
                    break
            if found_heading:
                break
        
        if not found_heading and line.strip():
             # Make sure the section has been initialized before appending
            if current_section not in sections:
                sections[current_section] = []
            sections[current_section].append(line.strip())

    # Join the lines back into a single string for each section
    for section, content_lines in sections.items():
        sections[section] = '\n'.join(content_lines)
        
    return sections

def analyze_resume_text(text):
    """
    Analyzes the resume text based on the defined criteria, now with section awareness.
    """
    analysis_result = {
        "overallScore": 0,
        "categories": {},
        "red_flags": []
    }
    
    # 1. PARSE THE DOCUMENT INTO SECTIONS
    sections = parse_sections(text)
    doc = nlp(text) # Process the whole text once for general checks

    # 2. PERFORM CHECKS AND SCORING

    # Red Flags (Applied to whole document)
    # ---
    personal_pronouns = [token.text for token in doc if token.pos_ == "PRON" and token.text.lower() in ['i', 'me', 'my']]
    if personal_pronouns:
        analysis_result["red_flags"].append(f"Remove personal pronouns like: {', '.join(set(personal_pronouns))}.")

    # Spelling errors could be added here with a library like 'pyspellchecker'

    # Category: Style & Consistency (Score out of 10)
    # ---
    # This is a simplified check. A real one would be much more complex.
    style_score = 10
    if len(text.split()) > 700: # Penalize for being too long
        style_score -= 4
        
    analysis_result["categories"]["Style & Consistency"] = {
        "score": style_score,
        "suggestions": ["Aim for a clean, one-page resume for most student applications."] if style_score < 8 else []
    }
    
    # Category: Contact Information (Score out of 10)
    # ---
    contact_score = 0
    contact_text = sections.get('header', '') + sections.get('contact_info', '')
    suggestions_contact = []
    if re.search(r'[\w\.-]+@[\w\.-]+', contact_text):
        contact_score += 4
    else:
        suggestions_contact.append("Missing a clear email address.")
    if re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', contact_text):
        contact_score += 3
    else:
        suggestions_contact.append("Missing a phone number.")
    if "linkedin.com" in contact_text.lower():
        contact_score += 3
    else:
        suggestions_contact.append("Consider adding a link to your LinkedIn profile.")
        
    analysis_result["categories"]["Contact Information"] = {
        "score": contact_score,
        "suggestions": suggestions_contact
    }

    # Category: Experience (Score out of 10)
    # ---
    experience_score = 0
    experience_text = sections.get('experience', '')
    suggestions_experience = []
    action_verbs = ["managed", "led", "developed", "created", "engineered", "designed", "implemented", "optimized", "achieved", "launched"]
    
    if experience_text:
        experience_doc = nlp(experience_text)
        sentences = list(experience_doc.sents)
        if len(sentences) > 0:
            action_verb_count = 0
            quantification_count = 0
            for sent in sentences:
                # Check for action verbs at the start of a sentence/bullet point
                if sent.root.lemma_.lower() in action_verbs:
                    action_verb_count += 1
                # Check for numbers (quantification)
                if any(token.like_num for token in sent):
                    quantification_count += 1
            
            # Score based on percentage of sentences with these features
            experience_score += 5 * (action_verb_count / len(sentences))
            experience_score += 5 * (quantification_count / len(sentences))

            if (action_verb_count / len(sentences)) < 0.5:
                suggestions_experience.append("Start more bullet points with strong action verbs (e.g., Managed, Created, Led).")
            if (quantification_count / len(sentences)) < 0.5:
                suggestions_experience.append("Quantify your achievements with numbers and data to show impact (e.g., 'Increased efficiency by 15%').")
    else:
        suggestions_experience.append("No 'Experience' section found. Be sure to include any relevant work or internships.")

    analysis_result["categories"]["Experience"] = {
        "score": round(experience_score),
        "suggestions": suggestions_experience
    }
    
    # Calculate Overall Score
    total_score = 0
    num_categories = 0
    for category in analysis_result["categories"].values():
        total_score += category["score"]
        num_categories += 1
    
    if num_categories > 0:
        analysis_result["overallScore"] = round((total_score / (num_categories * 10)) * 100)

    return analysis_result

# --- API ENDPOINT ---

@app.route('/api/analyze', methods=['POST'])
def analyze_resume():
    if 'resume' not in request.files:
        return jsonify({"error": "No resume file provided"}), 400

    file = request.files['resume']
    
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    try:
        # Read the PDF file from memory
        pdf_file_obj = io.BytesIO(file.read())
        pdf_reader = PyPDF2.PdfReader(pdf_file_obj)
        
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()

        if not text.strip():
            return jsonify({"error": "Could not extract text from the PDF. The file might be an image-based PDF or corrupted."}), 400

        # Run the analysis
        analysis = analyze_resume_text(text)
        
        return jsonify(analysis)

    except PyPDF2.errors.PdfReadError:
         return jsonify({"error": "Invalid or corrupted PDF file."}), 400
    except Exception as e:
        print(f"An error occurred: {e}") # For debugging on the server
        return jsonify({"error": "An internal server error occurred."}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)

