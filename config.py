import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API Keys
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    DEEPINFRA_API_KEY = os.getenv("DEEPINFRA_API_KEY")
    
    # Model configurations
    SUPPORTED_MODELS = {
        "gemini": {
            "name": "Gemini 2.5 Flash",
            "provider": "Google",
            "model_id": "gemini-2.5-flash"
        },
        "openai": {
            "name": "GPT-4o",
            "provider": "OpenAI", 
            "model_id": "gpt-4o"
        },
        "groq": {
            "name": "LLaMA-3",
            "provider": "Groq",
            "model_id": "llama-3.1-70b-versatile"
        },
        "deepinfra": {
            "name": "DeepSeek-V2",
            "provider": "DeepInfra",
            "model_id": "deepseek-ai/deepseek-coder-33b-instruct"
        }
    }
    
    # File upload settings
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS = ['pdf', 'docx', 'doc', 'txt']
