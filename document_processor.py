import base64
import io
import re
from PIL import Image
import pdf2image
import google.generativeai as genai
import requests
from bs4 import BeautifulSoup
import docx
import PyPDF2
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict, Any, Optional
from backend.config import Config
import os
import google.generativeai as genai

class DocumentProcessor:
    def __init__(self):
        self.config = Config()
        if self.config.GOOGLE_API_KEY:
            # genai.configure(api_key=self.config.GOOGLE_API_KEY)
            genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
    
    def extract_text_from_pdf(self, uploaded_file) -> Optional[str]:
        """Extract text from ALL pages of PDF file"""
        try:
            pdf_reader = PyPDF2.PdfReader(uploaded_file)
            text = ""
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                text += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
            return text
        except Exception as e:
            print(f"Error reading PDF: {str(e)}")
            return None
    
    def extract_text_from_docx(self, uploaded_file) -> Optional[str]:
        """Extract text from DOCX file"""
        try:
            doc = docx.Document(uploaded_file)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text
        except Exception as e:
            print(f"Error reading DOCX: {str(e)}")
            return None
    
    def extract_text_from_url(self, url: str) -> Optional[str]:
        """Extract text from web URL"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text
        except Exception as e:
            print(f"Error extracting text from URL: {str(e)}")
            return None
    
    def input_pdf_setup_all_pages(self, uploaded_file):
        """Extract ALL pages from PDF for comprehensive analysis"""
        if uploaded_file is not None:
            # Convert ALL pages of the PDF to images
            images = pdf2image.convert_from_bytes(uploaded_file.read())
            
            pdf_parts = []
            for i, image in enumerate(images):
                # Convert each page to bytes
                img_byte_arr = io.BytesIO()
                image.save(img_byte_arr, format='JPEG')
                img_byte_arr = img_byte_arr.getvalue()
                
                pdf_parts.append({
                    "mime_type": "image/jpeg",
                    "data": base64.b64encode(img_byte_arr).decode()
                })
            
            return pdf_parts
        else:
            raise FileNotFoundError("No file uploaded")
    
    def get_gemini_response_all_pages(self, input_text: str, pdf_content_all_pages: List, prompt: str) -> str:
        """Process all pages of PDF with Gemini"""
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        # Create content list with prompt and all pages
        content_list = [input_text, prompt]
        content_list.extend(pdf_content_all_pages)
        
        response = model.generate_content(content_list)
        return response.text
    
    def calculate_similarity_score(self, job_description_text: str, resume_text: str) -> float:
        """Calculate cosine similarity between job description and resume using TF-IDF"""
        try:
            # Use TF-IDF vectorization to convert text to numerical representation
            vectorizer = TfidfVectorizer(stop_words='english')
            
            # Create corpus with job description and resume
            corpus = [job_description_text, resume_text]
            
            # Fit and transform the corpus
            tfidf_matrix = vectorizer.fit_transform(corpus)
            
            # Calculate cosine similarity
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            # Convert to percentage
            similarity_percentage = round(similarity * 100, 2)
            
            return similarity_percentage
        except Exception as e:
            print(f"Error calculating similarity: {str(e)}")
            return 0
    
    def parse_candidate_info(self, response_text: str) -> Dict[str, Any]:
        """Parse the AI response to extract structured candidate information"""
        candidate_info = {
            'Name': 'N/A',
            'Email': 'N/A',
            'Phone': 'N/A',
            'Skills_Mentioned': 'N/A',
            'Skills_Matching_JD': 'N/A',
            'Matching_Skills_Count': 0,
            'Education': 'N/A',
            'Years_of_Experience': 'N/A',
            'Companies_Worked': 'N/A',
            'Match_Percentage': 'N/A'
        }
        
        try:
            # Parse the response using regex patterns
            name_match = re.search(r'(?:Name|Full Name):\s*(.+)', response_text, re.IGNORECASE)
            if name_match:
                candidate_info['Name'] = name_match.group(1).strip()
            
            email_match = re.search(r'(?:Email|Email ID):\s*(.+)', response_text, re.IGNORECASE)
            if email_match:
                candidate_info['Email'] = email_match.group(1).strip()
            
            phone_match = re.search(r'(?:Phone|Phone Number|Contact):\s*(.+)', response_text, re.IGNORECASE)
            if phone_match:
                candidate_info['Phone'] = phone_match.group(1).strip()
            
            skills_match = re.search(r'(?:Skills Mentioned|All Skills):\s*(.+?)(?=\n\n|\n[A-Z]|$)', response_text, re.IGNORECASE | re.DOTALL)
            if skills_match:
                candidate_info['Skills_Mentioned'] = skills_match.group(1).strip()
            
            matching_skills_match = re.search(r'(?:Skills Matching JD|Matching Skills):\s*(.+?)(?=\n\n|\n[A-Z]|$)', response_text, re.IGNORECASE | re.DOTALL)
            if matching_skills_match:
                candidate_info['Skills_Matching_JD'] = matching_skills_match.group(1).strip()
            
            skills_count_match = re.search(r'(?:Matching Skills Count|Skills Count):\s*(\d+)', response_text, re.IGNORECASE)
            if skills_count_match:
                candidate_info['Matching_Skills_Count'] = int(skills_count_match.group(1))
            
            education_match = re.search(r'(?:Education|Qualification):\s*(.+?)(?=\n\n|\n[A-Z]|$)', response_text, re.IGNORECASE | re.DOTALL)
            if education_match:
                candidate_info['Education'] = education_match.group(1).strip()
            
            experience_match = re.search(r'(?:Years of Experience|Experience):\s*(.+)', response_text, re.IGNORECASE)
            if experience_match:
                candidate_info['Years_of_Experience'] = experience_match.group(1).strip()
            
            companies_match = re.search(r'(?:Companies Worked|Previous Companies):\s*(.+?)(?=\n\n|\n[A-Z]|$)', response_text, re.IGNORECASE | re.DOTALL)
            if companies_match:
                candidate_info['Companies_Worked'] = companies_match.group(1).strip()
        
        except Exception as e:
            print(f"Error parsing candidate info: {str(e)}")
        
        return candidate_info
