#!/usr/bin/env python3
"""
HUMEEN OS — Local Live OpenAI Integration Verification Script
Run this script to test live OpenAI API connectivity once an API key is set in backend/.env.

Usage:
    cd backend
    python scripts/verify_live_openai.py
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

# Load .env
env_path = backend_dir / ".env"
load_dotenv(dotenv_path=env_path)


def main():
    print("=" * 70)
    print("HUMEEN OS — Live OpenAI Provider Verification Probe")
    print("=" * 70)

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    enabled = os.getenv("OPENAI_ENABLED", "false").lower() in ("true", "1", "yes")
    default_model = os.getenv("OPENAI_DEFAULT_MODEL", "gpt-4o")

    print(f"[*] Configuration Status:")
    print(f"    - OPENAI_ENABLED: {enabled}")
    print(f"    - OPENAI_DEFAULT_MODEL: {default_model}")
    print(f"    - API Key Configured: {'YES (Key length: ' + str(len(api_key)) + ' chars)' if api_key else 'NO (Key is empty)'}")

    if not api_key:
        print("\n" + "-" * 70)
        print("[!] STATUS: NOT_CONFIGURED")
        print("    OPENAI_API_KEY is empty in backend/.env.")
        print("    Live OpenAI network calls are disabled to fail closed safely.")
        print("\n    To enable and verify Live OpenAI Integration:")
        print("    1. Open 'backend/.env' in a text editor.")
        print("    2. Set OPENAI_ENABLED=true")
        print("    3. Set OPENAI_API_KEY=sk-your-actual-key")
        print("    4. Save the file and re-run:")
        print("       python scripts/verify_live_openai.py")
        print("-" * 70)
        return 0

    print("\n[*] Initializing Live OpenAI Responses Client...")
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, timeout=20.0, max_retries=1)

        print("[*] Sending minimal probe prompt to OpenAI Responses API...")
        # Minimal non-streaming test
        response = client.responses.create(
            model=default_model,
            instructions="You are HUMEEN OS Nexus probe. Reply with 'READY' and one sentence confirming receipt.",
            input=[{"role": "user", "content": "Ping"}],
        )

        output_text = ""
        for item in getattr(response, "output", []):
            if hasattr(item, "content"):
                output_text += str(item.content)
            elif isinstance(item, dict) and "content" in item:
                output_text += str(item["content"])

        usage = getattr(response, "usage", None)
        in_tok = getattr(usage, "input_tokens", 0) if usage else 0
        out_tok = getattr(usage, "output_tokens", 0) if usage else 0

        print("\n" + "=" * 70)
        print("[✓] LIVE OPENAI EXECUTION: SUCCESSFUL!")
        print(f"    - Response ID: {getattr(response, 'id', 'unknown')}")
        print(f"    - Model Used: {getattr(response, 'model', default_model)}")
        print(f"    - Tokens Consumed: input={in_tok}, output={out_tok}, total={in_tok + out_tok}")
        print(f"    - Agent Output: {output_text.strip()[:100]}")
        print("=" * 70)
        return 0

    except Exception as ex:
        print("\n" + "!" * 70)
        print(f"[!] LIVE OPENAI PROBE FAILED: {type(ex).__name__}")
        print(f"    Details: {str(ex)}")
        print("!" * 70)
        return 1


if __name__ == "__main__":
    sys.exit(main())
