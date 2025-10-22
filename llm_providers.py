import google.generativeai as genai
import openai
import requests
import json
from typing import Dict, Any
from backend.config import Config

class LLMProvider:
    def __init__(self):
        self.config = Config()
        self._setup_providers()
    
    def _setup_providers(self):
        """Initialize all LLM providers"""
        if self.config.GOOGLE_API_KEY:
            genai.configure(api_key=self.config.GOOGLE_API_KEY)
        
        if self.config.OPENAI_API_KEY:
            openai.api_key = self.config.OPENAI_API_KEY
    
    def get_response(self, model_choice: str, prompt: str, system_prompt: str = None) -> str:
        """Unified interface for all LLM providers"""
        try:
            if model_choice == "gemini":
                return self._get_gemini_response(prompt, system_prompt)
            elif model_choice == "openai":
                return self._get_openai_response(prompt, system_prompt)
            elif model_choice == "groq":
                return self._get_groq_response(prompt, system_prompt)
            elif model_choice == "deepinfra":
                return self._get_deepinfra_response(prompt, system_prompt)
            else:
                raise ValueError(f"Unsupported model: {model_choice}")
        except Exception as e:
            return f"Error with {model_choice}: {str(e)}"
    
    def _get_gemini_response(self, prompt: str, system_prompt: str = None) -> str:
        """Get response from Gemini"""
        model = genai.GenerativeModel('gemini-2.5-flash')
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        response = model.generate_content(full_prompt)
        return response.text
    
    def _get_openai_response(self, prompt: str, system_prompt: str = None) -> str:
        """Get response from OpenAI"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = openai.ChatCompletion.create(
            model="gpt-4o",
            messages=messages,
            max_tokens=2000,
            temperature=0.7
        )
        return response.choices[0].message.content
    
    def _get_groq_response(self, prompt: str, system_prompt: str = None) -> str:
        """Get response from Groq"""
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": "llama-3.1-70b-versatile",
            "messages": messages,
            "max_tokens": 2000,
            "temperature": 0.7
        }
        
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    
    def _get_deepinfra_response(self, prompt: str, system_prompt: str = None) -> str:
        """Get response from DeepInfra"""
        url = "https://api.deepinfra.com/v1/openai/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.DEEPINFRA_API_KEY}",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": "deepseek-ai/deepseek-coder-33b-instruct",
            "messages": messages,
            "max_tokens": 2000,
            "temperature": 0.7
        }
        
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
