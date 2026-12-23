import os
from dotenv import load_dotenv
from google import genai

# Load your .env file
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY_GAR")

print(f"Listing models for API key ending in: ...{api_key[-4:]}")
print("=" * 80)

try:
    client = genai.Client(api_key=api_key)
    
    # List all available models
    models = client.models.list()
    
    print(f"✅ Found {len(models)} available models:\n")
    
    for model in models:
        print(f"Name: {model.name}")
        print(f"  Display Name: {model.display_name}")
        print(f"  Supported Methods: {model.supported_actions}")
        print(f"  Description: {model.description[:100]}..." if model.description else "  Description: N/A")
        print("-" * 80)
        
except Exception as e:
    print(f"❌ FAILED! Error: {e}")
    print("\nThis confirms your API key is invalid or lacks permissions.")