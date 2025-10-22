from typing import Dict, List, Any
from backend.llm_providers import LLMProvider

class InterviewEngine:
    def __init__(self):
        self.llm_provider = LLMProvider()
    
    def generate_first_question(self, resume_text: str, job_description: str, candidate_info: Dict, model_choice: str = "gemini") -> str:
        """Generate the first interview question"""
        prompt = f"""
        As a senior technical interviewer, generate the FIRST interview question for this candidate.
        
        Candidate Information:
        Name: {candidate_info['Name']}
        Skills: {candidate_info['Skills_Mentioned']}
        Experience: {candidate_info['Years_of_Experience']}
        Education: {candidate_info['Education']}
        
        Job Description:
        {job_description}
        
        Resume Content:
        {resume_text}
        
        Generate a good opening question that:
        1. Makes the candidate comfortable
        2. Tell me about yourself 
        3. Assesses their background
        4. Is relevant to the job role
        5. Sets the tone for technical discussion
        
        Provide ONLY the question, no additional text or formatting.
        """
        
        return self.llm_provider.get_response(model_choice, prompt).strip()
    
    def generate_next_question(self, resume_text: str, job_description: str, candidate_info: Dict, 
                             conversation_history: str, question_count: int, model_choice: str = "gemini") -> str:
        """Generate the next interview question with optimized prompts"""
        
        # Pre-defined question patterns to reduce AI generation time
        question_patterns = {
            2: "technical_skills",
            3: "experience_deep_dive", 
            4: "project",
            5: "role_fit"
        }
        
        pattern = question_patterns.get(question_count + 1, "general")
        
        # Shorter, more focused prompts
        if pattern == "technical_skills":
            prompt = f"""
            Based on the candidate's introduction and these key skills from their resume: {candidate_info['Skills_Matching_JD'][:200]}
            
            Ask a specific technical question about one of their core skills mentioned in the job description.
            
            Job requirements: {job_description[:300]}
            
            Question only, no formatting:
            """
        elif pattern == "experience_deep_dive":
            prompt = f"""
            From their previous responses: {candidate_info['Skills_Matching_JD'][:200]}
            
            Ask about a specific project or achievement they mentioned.
            
            Question only:
            """
        elif pattern == "project":
            prompt = f"""
            Based on job role: {candidate_info['Skills_Matching_JD'][:200]}
            
            Ask a question about project mentioned or challenges.
            
            Question only:
            """
        else:  # role_fit
            prompt = f"""
            Final question about their interest in this role and company fit.
            
            Question only:
            """
        
        return self.llm_provider.get_response(model_choice, prompt).strip()
    
    def evaluate_final_interview(self, conversation_history: str, resume_text: str, 
                               job_description: str, candidate_info: Dict, model_choice: str = "gemini") -> str:
        """Evaluate the complete interview and make hiring decision"""
        prompt = f"""
        As a senior recruiter with 15+ years of experience, evaluate this candidate's complete interview performance and make a hiring decision.
        
        Candidate Information:
        Name: {candidate_info['Name']}
        Skills: {candidate_info['Skills_Mentioned']}
        Experience: {candidate_info['Years_of_Experience']}
        Resume Match Score: {candidate_info['Match_Percentage']}
        
        Job Description:
        {job_description}
        
        Complete Interview Conversation:
        {conversation_history}
        
        Provide a comprehensive evaluation including:
        
        OVERALL SCORE: [X/10]
        HIRING DECISION: [HIRE/NOT HIRE/MAYBE - SECOND ROUND]
        REASONING:
        [Detailed explanation of the decision with specific examples from the interview]

        """
        
        return self.llm_provider.get_response(model_choice, prompt)
    


    def generate_multi_candidate_chat_response(self, question, all_candidates, job_description, selected_model):
        """
        Generate AI response for questions about all candidates
        """
        try:
            # Prepare candidates summary for AI context
            candidates_summary = ""
            for i, candidate in enumerate(all_candidates, 1):
                candidates_summary += f"""
                
    CANDIDATE {i}:
    Name: {candidate['Name']}
    Email: {candidate['Email']}
    Phone: {candidate['Phone']}
    Experience: {candidate['Years_of_Experience']}
    Education: {candidate['Education']}
    Companies: {candidate['Companies_Worked']}
    Skills Mentioned: {candidate['Skills_Mentioned']}
    Skills Matching JD: {candidate['Skills_Matching_JD']}
    Matching Skills Count: {candidate['Matching_Skills_Count']}
    Match Percentage: {candidate['Match_Percentage']}
    Filename: {candidate['Filename']}
    """
            
            # Create comprehensive prompt for multi-candidate analysis
            prompt = f"""
    You are an expert HR consultant and talent acquisition specialist. You have been provided with a job description and multiple candidate profiles. Please analyze all candidates and provide a comprehensive response to the user's question.

    JOB DESCRIPTION:
    {job_description}

    ALL CANDIDATES DATA:
    {candidates_summary}

    USER QUESTION: {question}

    Please provide a CONCISE and focused. Follow these guidelines:, professional response that:
    1. Analyzes all relevant candidates
    2. Provides specific examples and data points
    3. Gives actionable insights and recommendations
    4. Compares candidates when appropriate
    5. Considers both technical skills and cultural fit
    6. Provides rankings or recommendations when requested

    Format your response in a clear, structured manner with headings and bullet points where appropriate.
    """
            
            # Get AI response using the selected model - Fixed parameter order
            response = self.llm_provider.get_response(selected_model, prompt)
            
            return response
            
        except Exception as e:
            return f"I apologize, but I encountered an error while analyzing the candidates: {str(e)}. Please try again or rephrase your question."
        


    # def generate_multi_candidate_chat_response(self, question, all_candidates, job_description, selected_model):
    #     """
    #     Generate AI response for questions about all candidates
    #     """
    #     try:
    #         # Prepare candidates summary for AI context
    #         candidates_summary = ""
    #         for i, candidate in enumerate(all_candidates, 1):
    #             candidates_summary += f"""
                
    # CANDIDATE {i}:
    # Name: {candidate['Name']}
    # Email: {candidate['Email']}
    # Phone: {candidate['Phone']}
    # Experience: {candidate['Years_of_Experience']}
    # Education: {candidate['Education']}
    # Companies: {candidate['Companies_Worked']}
    # Skills Mentioned: {candidate['Skills_Mentioned']}
    # Skills Matching JD: {candidate['Skills_Matching_JD']}
    # Matching Skills Count: {candidate['Matching_Skills_Count']}
    # Match Percentage: {candidate['Match_Percentage']}
    # Filename: {candidate['Filename']}
    # """
            
    #         # Create comprehensive prompt for multi-candidate analysis
    #         prompt = f"""
    # You are an expert HR consultant and talent acquisition specialist. You have been provided with a job description and multiple candidate profiles. Please analyze all candidates and provide a comprehensive response to the user's question.

    # JOB DESCRIPTION:
    # {job_description}

    # ALL CANDIDATES DATA:
    # {candidates_summary}

    # USER QUESTION: {question}

    # Please provide a detailed, professional response that:
    # 1. Analyzes all relevant candidates
    # 2. Provides specific examples and data points
    # 3. Gives actionable insights and recommendations
    # 4. Compares candidates when appropriate
    # 5. Considers both technical skills and cultural fit
    # 6. Provides rankings or recommendations when requested

    # Format your response in a clear, structured manner with headings and bullet points where appropriate.
    # """
            
    #         # Get AI response using the selected model
    #         llm_provider = LLMProvider()
    #         response = llm_provider.get_response(prompt, selected_model)
            
    #         return response
            
    #     except Exception as e:
    #         return f"I apologize, but I encountered an error while analyzing the candidates: {str(e)}. Please try again or rephrase your question."
        


    # def generate_chat_response(self, question: str, resume_data: Dict, job_description: str, model_choice: str = "gemini") -> str:
    #     """Generate response for chat interface"""
    #     system_prompt = """
    #     You are an expert hiring assistant and recruiter. You have access to candidate resume data and job description.
    #     Answer questions about candidate fit, skills gaps, rankings, and hiring recommendations.
    #     Be specific and provide actionable insights.
    #     """
        
    #     context = f"""
    #     Job Description: {job_description}
    #
    #     Candidate Information:
    #     Name: {resume_data.get('Name', 'N/A')}
    #     Skills: {resume_data.get('Skills_Mentioned', 'N/A')}
    #     Matching Skills: {resume_data.get('Skills_Matching_JD', 'N/A')}
    #     Experience: {resume_data.get('Years_of_Experience', 'N/A')}
    #     Education: {resume_data.get('Education', 'N/A')}
    #     Match Score: {resume_data.get('Match_Percentage', 'N/A')}
        
    #     Question: {question}
    #     """
        
    #     return self.llm_provider.get_response(model_choice, context, system_prompt)



    # Add this method to your InterviewEngine class