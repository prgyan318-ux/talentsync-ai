from typing import List, Dict, Any
from backend.document_processor import DocumentProcessor
from backend.llm_providers import LLMProvider

class ReverseMatcher:
    """Handles 1 Resume → Multiple JDs matching"""
    
    def __init__(self):
        self.doc_processor = DocumentProcessor()
        self.llm_provider = LLMProvider()
    
    def match_resume_to_multiple_jds(self, resume_text: str, resume_info: Dict, 
                                   jds_list: List[Dict], model_choice: str = "gemini") -> List[Dict]:
        """Match one resume against multiple JDs and rank them"""
        
        results = []
        
        for jd in jds_list:
            try:
                # Calculate similarity score
                similarity_score = self.doc_processor.calculate_similarity_score(
                    jd['content'], resume_text
                )
                
                # Generate detailed analysis using AI
                analysis_prompt = f"""
                Analyze how well this resume matches the given job description.
                
                RESUME CONTENT:
                {resume_text}
                
                JOB DESCRIPTION:
                {jd['content']}
                
                CANDIDATE INFO:
                Name: {resume_info.get('Name', 'N/A')}
                Skills: {resume_info.get('Skills_Mentioned', 'N/A')}
                Experience: {resume_info.get('Years_of_Experience', 'N/A')}
                Education: {resume_info.get('Education', 'N/A')}
                
                Provide analysis in this format:
                
                Job Fit Score: [X/10]
                Matching Skills: [List skills that match]
                Missing Skills: [List skills candidate lacks]
                Experience Match: [How well experience aligns]
                Education Match: [How well education aligns]
                Strengths for this role: [Key strengths]
                Areas of concern: [Potential weaknesses]
                Recommendation: [STRONG FIT/GOOD FIT/MODERATE FIT/POOR FIT]
                """
                
                ai_analysis = self.llm_provider.get_response(model_choice, analysis_prompt)
                
                # Parse AI analysis to extract structured data
                parsed_analysis = self._parse_ai_analysis(ai_analysis)
                
                jd_match_result = {
                    'jd_id': jd['id'],
                    'jd_title': jd['title'],
                    'jd_source': jd['source'],
                    'similarity_score': f"{similarity_score}%",
                    'ai_analysis': ai_analysis,
                    'job_fit_score': parsed_analysis.get('job_fit_score', 'N/A'),
                    'matching_skills': parsed_analysis.get('matching_skills', 'N/A'),
                    'missing_skills': parsed_analysis.get('missing_skills', 'N/A'),
                    'experience_match': parsed_analysis.get('experience_match', 'N/A'),
                    'education_match': parsed_analysis.get('education_match', 'N/A'),
                    'strengths': parsed_analysis.get('strengths', 'N/A'),
                    'concerns': parsed_analysis.get('concerns', 'N/A'),
                    'recommendation': parsed_analysis.get('recommendation', 'N/A'),
                    'jd_content_preview': jd['content'][:500] + "..." if len(jd['content']) > 500 else jd['content']
                }
                
                results.append(jd_match_result)
                
            except Exception as e:
                # Handle errors gracefully
                error_result = {
                    'jd_id': jd['id'],
                    'jd_title': jd['title'],
                    'jd_source': jd['source'],
                    'similarity_score': 'Error',
                    'ai_analysis': f"Error analyzing: {str(e)}",
                    'job_fit_score': 'Error',
                    'matching_skills': 'Error',
                    'missing_skills': 'Error',
                    'experience_match': 'Error',
                    'education_match': 'Error',
                    'strengths': 'Error',
                    'concerns': 'Error',
                    'recommendation': 'Error',
                    'jd_content_preview': jd['content'][:500] + "..." if len(jd['content']) > 500 else jd['content']
                }
                results.append(error_result)
        
        # Sort results by similarity score (descending)
        results.sort(key=lambda x: float(x['similarity_score'].replace('%', '').replace('Error', '0')), 
                    reverse=True)
        
        return results
    
    def _parse_ai_analysis(self, analysis_text: str) -> Dict[str, str]:
        """Parse AI analysis to extract structured information"""
        import re
        
        parsed = {}
        
        # Extract job fit score
        fit_score_match = re.search(r'Job Fit Score:\s*(.+)', analysis_text, re.IGNORECASE)
        if fit_score_match:
            parsed['job_fit_score'] = fit_score_match.group(1).strip()
        
        # Extract matching skills
        matching_skills_match = re.search(r'Matching Skills:\s*(.+?)(?=\n[A-Z]|$)', analysis_text, re.IGNORECASE | re.DOTALL)
        if matching_skills_match:
            parsed['matching_skills'] = matching_skills_match.group(1).strip()
        
        # Extract missing skills
        missing_skills_match = re.search(r'Missing Skills:\s*(.+?)(?=\n[A-Z]|$)', analysis_text, re.IGNORECASE | re.DOTALL)
        if missing_skills_match:
            parsed['missing_skills'] = missing_skills_match.group(1).strip()
        
        # Extract experience match
        experience_match = re.search(r'Experience Match:\s*(.+?)(?=\n[A-Z]|$)', analysis_text, re.IGNORECASE | re.DOTALL)
        if experience_match:
            parsed['experience_match'] = experience_match.group(1).strip()
        
        # Extract education match
        education_match = re.search(r'Education Match:\s*(.+?)(?=\n[A-Z]|$)', analysis_text, re.IGNORECASE | re.DOTALL)
        if education_match:
            parsed['education_match'] = education_match.group(1).strip()
        
        # Extract strengths
        strengths_match = re.search(r'Strengths for this role:\s*(.+?)(?=\n[A-Z]|$)', analysis_text, re.IGNORECASE | re.DOTALL)
        if strengths_match:
            parsed['strengths'] = strengths_match.group(1).strip()
        
        # Extract concerns
        concerns_match = re.search(r'Areas of concern:\s*(.+?)(?=\n[A-Z]|$)', analysis_text, re.IGNORECASE | re.DOTALL)
        if concerns_match:
            parsed['concerns'] = concerns_match.group(1).strip()
        
        # Extract recommendation
        recommendation_match = re.search(r'Recommendation:\s*(.+)', analysis_text, re.IGNORECASE)
        if recommendation_match:
            parsed['recommendation'] = recommendation_match.group(1).strip()
        
        return parsed
    
    def generate_career_recommendations(self, resume_info: Dict, jd_matches: List[Dict], 
                                      model_choice: str = "gemini") -> str:
        """Generate career recommendations based on JD matches"""
        
        # Prepare summary of matches
        matches_summary = ""
        for i, match in enumerate(jd_matches[:5], 1):  # Top 5 matches
            matches_summary += f"""
            
JD {i}: {match['jd_title']}
Similarity Score: {match['similarity_score']}
Job Fit Score: {match['job_fit_score']}
Recommendation: {match['recommendation']}
Missing Skills: {match['missing_skills']}
"""
        
        career_prompt = f"""
        As a senior career counselor and HR expert, provide comprehensive career recommendations for this candidate based on their resume and job market analysis.
        
        CANDIDATE PROFILE:
        Name: {resume_info.get('Name', 'N/A')}
        Current Skills: {resume_info.get('Skills_Mentioned', 'N/A')}
        Experience: {resume_info.get('Years_of_Experience', 'N/A')}
        Education: {resume_info.get('Education', 'N/A')}
        
        JOB MARKET ANALYSIS (Top Matches):
        {matches_summary}
        
        Please provide:
        
        1. CAREER STRENGTHS:
        [What are the candidate's key strengths in the current job market?]
        
        2. SKILL GAPS TO ADDRESS:
        [What skills should the candidate develop to improve their marketability?]
        
        3. RECOMMENDED CAREER PATHS:
        [Based on the analysis, what career paths would be most suitable?]
        
        4. IMMEDIATE ACTION ITEMS:
        [What should the candidate do in the next 3-6 months?]
        
        5. LONG-TERM STRATEGY:
        [What should be the 1-2 year career development plan?]
        
        6. SALARY EXPECTATIONS:
        [Based on the matches, what salary range should they target?]
        
        7. INTERVIEW PREPARATION:
        [Key areas to focus on for interviews in their target roles]
        
        Provide specific, actionable advice that will help the candidate succeed in their job search.
        """
        
        return self.llm_provider.get_response(model_choice, career_prompt)
