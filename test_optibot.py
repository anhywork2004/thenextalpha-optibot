"""
test_optibot.py
───────────────
Test OptiBot with sample questions.
"""

import sys
from dotenv import load_dotenv
from openai_sync import ask_optibot


def main():
    load_dotenv()
    
    question = "How do I add a YouTube video to my screen?"
    
    print("=" * 70)
    print("OptiBot — OptiSigns Support Assistant")
    print("=" * 70)
    print(f"\n🙋 Question: {question}\n")
    print("🤖 OptiBot:\n")
    
    try:
        answer = ask_optibot(question)
        print(answer)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
