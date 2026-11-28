import os
import sys
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

key = os.getenv("OPENAI_API_KEY", "")
print(f"OPENAI_API_KEY Loaded: {bool(key and key.startswith('sk-'))}")
print(f"Key Prefix: {key[:8]}... (Length: {len(key)})")

try:
    from openai import OpenAI
    client = OpenAI(api_key=key)
    models = list(client.models.list())
    print(f"LIVE OPENAI CONNECTION: SUCCESS! Available models count: {len(models)}")
    
    # Test a minimal completion
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "Respond with 'HUMEEN_AI_READY'"}],
        max_tokens=10
    )
    reply = completion.choices[0].message.content.strip()
    print(f"Live GPT-4o-mini Response: {reply}")
except Exception as e:
    print(f"LIVE OPENAI TEST FAILED: {type(e).__name__}: {e}")
