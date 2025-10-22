import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from backend.document_processor import DocumentProcessor

class JDManager:
    def __init__(self):
        self.doc_processor = DocumentProcessor()
        self.jds_storage = []  # In-memory storage for JDs
    
    def add_jd_from_text(self, jd_text: str, title: str = None) -> Dict[str, Any]:
        """Add JD from text input"""
        jd_id = f"jd_{len(self.jds_storage) + 1}_{int(datetime.now().timestamp())}"
        
        jd_data = {
            'id': jd_id,
            'title': title or f"Job Description {len(self.jds_storage) + 1}",
            'content': jd_text,
            'source': 'text_input',
            'created_at': datetime.now().isoformat(),
            'parsed_data': self._parse_jd_content(jd_text)
        }
        
        self.jds_storage.append(jd_data)
        return jd_data
    
    def add_jd_from_file(self, uploaded_file, title: str = None) -> Dict[str, Any]:
        """Add JD from uploaded file"""
        # Extract text from file
        if uploaded_file.type == "application/pdf":
            jd_text = self.doc_processor.extract_text_from_pdf(uploaded_file)
        elif uploaded_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            jd_text = self.doc_processor.extract_text_from_docx(uploaded_file)
        elif uploaded_file.type == "text/plain":
            jd_text = str(uploaded_file.read(), "utf-8")
        else:
            raise ValueError("Unsupported file type")
        
        if not jd_text:
            raise ValueError("Could not extract text from file")
        
        jd_id = f"jd_{len(self.jds_storage) + 1}_{int(datetime.now().timestamp())}"
        
        jd_data = {
            'id': jd_id,
            'title': title or uploaded_file.name,
            'content': jd_text,
            'source': 'file_upload',
            'filename': uploaded_file.name,
            'created_at': datetime.now().isoformat(),
            'parsed_data': self._parse_jd_content(jd_text)
        }
        
        self.jds_storage.append(jd_data)
        return jd_data
    
    def add_jd_from_url(self, url: str, title: str = None) -> Dict[str, Any]:
        """Add JD from URL"""
        jd_text = self.doc_processor.extract_text_from_url(url)
        
        if not jd_text:
            raise ValueError("Could not extract text from URL")
        
        jd_id = f"jd_{len(self.jds_storage) + 1}_{int(datetime.now().timestamp())}"
        
        jd_data = {
            'id': jd_id,
            'title': title or f"JD from {url}",
            'content': jd_text,
            'source': 'url',
            'url': url,
            'created_at': datetime.now().isoformat(),
            'parsed_data': self._parse_jd_content(jd_text)
        }
        
        self.jds_storage.append(jd_data)
        return jd_data
    
    def _parse_jd_content(self, jd_text: str) -> Dict[str, Any]:
        """Parse JD content to extract structured information"""
        # This is a simplified parser - you can enhance with AI/NLP
        parsed_data = {
            'skills_mentioned': self._extract_skills(jd_text),
            'experience_required': self._extract_experience(jd_text),
            'education_required': self._extract_education(jd_text),
            'job_title': self._extract_job_title(jd_text),
            'responsibilities': self._extract_responsibilities(jd_text)
        }
        return parsed_data
    
    def _extract_skills(self, text: str) -> List[str]:
        """Extract skills from JD text"""
        # Common technical skills - you can expand this
        common_skills = [
            'Python', 'Java', 'JavaScript', 'React', 'Node.js', 'SQL', 'MongoDB',
            'AWS', 'Azure', 'Docker', 'Kubernetes', 'Git', 'Machine Learning',
            'Data Science', 'Pandas', 'NumPy', 'TensorFlow', 'PyTorch', 'Scikit-learn',
            'HTML', 'CSS', 'Angular', 'Vue.js', 'Spring Boot', 'Django', 'Flask',
            'PostgreSQL', 'MySQL', 'Redis', 'Elasticsearch', 'Apache Kafka',
            'Microservices', 'REST API', 'GraphQL', 'CI/CD', 'Jenkins', 'Terraform'
        ]
        
        found_skills = []
        text_lower = text.lower()
        
        for skill in common_skills:
            if skill.lower() in text_lower:
                found_skills.append(skill)
        
        return found_skills
    
    def _extract_experience(self, text: str) -> str:
        """Extract experience requirements"""
        import re
        
        # Look for patterns like "3+ years", "5-7 years", etc.
        experience_patterns = [
            r'(\d+)\+?\s*years?\s*(?:of\s*)?experience',
            r'(\d+)-(\d+)\s*years?\s*(?:of\s*)?experience',
            r'minimum\s*(\d+)\s*years?',
            r'at least\s*(\d+)\s*years?'
        ]
        
        for pattern in experience_patterns:
            match = re.search(pattern, text.lower())
            if match:
                return match.group(0)
        
        return "Not specified"
    
    def _extract_education(self, text: str) -> str:
        """Extract education requirements"""
        education_keywords = [
            'bachelor', 'master', 'phd', 'degree', 'diploma', 'certification',
            'computer science', 'engineering', 'mathematics', 'statistics'
        ]
        
        text_lower = text.lower()
        found_education = []
        
        for keyword in education_keywords:
            if keyword in text_lower:
                found_education.append(keyword)
        
        return ', '.join(found_education) if found_education else "Not specified"
    
    def _extract_job_title(self, text: str) -> str:
        """Extract job title from JD"""
        # Simple extraction - look for common job titles
        job_titles = [
            'software engineer', 'data scientist', 'product manager', 'devops engineer',
            'full stack developer', 'frontend developer', 'backend developer',
            'machine learning engineer', 'data analyst', 'business analyst',
            'project manager', 'scrum master', 'qa engineer', 'test engineer'
        ]
        
        text_lower = text.lower()
        
        for title in job_titles:
            if title in text_lower:
                return title.title()
        
        return "Not specified"
    
    def _extract_responsibilities(self, text: str) -> List[str]:
        """Extract key responsibilities"""
        # Look for bullet points or numbered lists
        import re
        
        # Simple extraction of lines that might be responsibilities
        lines = text.split('\n')
        responsibilities = []
        
        for line in lines:
            line = line.strip()
            if (line.startswith('•') or line.startswith('-') or 
                line.startswith('*') or re.match(r'^\d+\.', line)):
                if len(line) > 10:  # Filter out very short lines
                    responsibilities.append(line)
        
        return responsibilities[:10]  # Return top 10
    
    def get_all_jds(self) -> List[Dict[str, Any]]:
        """Get all stored JDs"""
        return self.jds_storage
    
    def get_jd_by_id(self, jd_id: str) -> Optional[Dict[str, Any]]:
        """Get JD by ID"""
        for jd in self.jds_storage:
            if jd['id'] == jd_id:
                return jd
        return None
    
    def delete_jd(self, jd_id: str) -> bool:
        """Delete JD by ID"""
        for i, jd in enumerate(self.jds_storage):
            if jd['id'] == jd_id:
                del self.jds_storage[i]
                return True
        return False
    
    def clear_all_jds(self):
        """Clear all JDs"""
        self.jds_storage = []
