from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, List
import os
import asyncio
import aiohttp
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Free AI Coder API", version="1.0.0")

# Enable CORS for VS Code extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CodeRequest(BaseModel):
    code: str
    prompt: str
    selection: Optional[str] = None
    language: Optional[str] = "python"
    file_path: Optional[str] = None

class AIResponse(BaseModel):
    generated_code: str
    api_used: str
    tokens_used: int

# Free AI API Configuration
FREE_APIS = {
    "gemini": {
        "url": "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent",
        "key": os.getenv("GEMINI_API_KEY", ""),
        "enabled": True
    },
    "huggingface": {
        "url": "https://api-inference.huggingface.co/models/mistralai/Mixtral-8x7B-Instruct-v0.1",
        "key": os.getenv("HF_API_KEY", ""),
        "enabled": True
    },
    "openrouter": {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "key": os.getenv("OPENROUTER_API_KEY", ""),
        "enabled": True
    }
}

@app.get("/")
async def root():
    return {
        "status": "running",
        "service": "Free AI Coder Backend",
        "free_apis_available": list(FREE_APIS.keys()),
        "docs": "/docs"
    }

@app.post("/generate")
async def generate_code(request: CodeRequest):
    """Main endpoint for code generation"""
    
    # Prepare the prompt
    full_prompt = f"""You are an expert coding assistant. Given the following code:
    
{request.code}

{('Selected text: ' + request.selection) if request.selection else ''}

Task: {request.prompt}

Generate ONLY the code to complete the task. No explanations. No markdown. Just the code."""

    # Try each free API in order
    for api_name, api_config in FREE_APIS.items():
        if not api_config["enabled"] or not api_config["key"]:
            continue
            
        try:
            result = await call_ai_api(api_name, api_config, full_prompt)
            if result:
                return AIResponse(
                    generated_code=result,
                    api_used=api_name,
                    tokens_used=len(result.split())
                )
        except Exception as e:
            print(f"API {api_name} failed: {e}")
            continue
    
    # If all APIs fail, return a fallback
    return AIResponse(
        generated_code="# Free AI APIs are currently busy. Try again in a moment.",
        api_used="fallback",
        tokens_used=0
    )

async def call_ai_api(api_name: str, api_config: Dict, prompt: str) -> Optional[str]:
    """Call different AI APIs"""
    
    headers = {
        "Content-Type": "application/json"
    }
    
    if api_name == "gemini":
        api_key = api_config.get("key")
        if not api_key:
            return None
            
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{api_config['url']}?key={api_key}",
                json=payload,
                headers=headers
            ) as response:
                data = await response.json()
                return data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
    
    elif api_name == "huggingface":
        headers["Authorization"] = f"Bearer {api_config['key']}"
        payload = {"inputs": prompt}
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                api_config["url"],
                json=payload,
                headers=headers
            ) as response:
                data = await response.json()
                return data[0].get("generated_text", "")
    
    elif api_name == "openrouter":
        headers["Authorization"] = f"Bearer {api_config['key']}"
        headers["HTTP-Referer"] = "https://vscode.com",
        headers["X-Title"] = "Free AI Coder"
        
        payload = {
            "model": "mistralai/mixtral-8x7b-instruct-v0.1",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1000
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                api_config["url"],
                json=payload,
                headers=headers
            ) as response:
                data = await response.json()
                return data.get("choices", [{}])[0].get("message", {}).get("content", "")
    
    return None

@app.get("/health")
async def health_check():
    """Health check endpoint for Render"""
    return {"status": "healthy", "service": "free-ai-coder-api"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))