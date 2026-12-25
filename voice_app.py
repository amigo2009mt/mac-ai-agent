
import os
from dotenv import load_dotenv
from openai import OpenAI
from agent import Agent
from voice import VoiceIO

load_dotenv()

def main():
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise SystemExit("OPENAI_API_KEY is missing. Put it in .env")

    client = OpenAI(api_key=key)
    agent = Agent(
        api_key=key,
        model=os.getenv("OPENAI_MODEL", "gpt-5.6"),
    )
    voice = VoiceIO(client)

    voice.speak("Voice agent ready.")
    print("Mac AI Voice Agent")
    print("Press Enter to listen. Type q then Enter to quit.")
    print("The microphone records up to 8 seconds per turn.")

    while True:
        cmd = input("\n[Enter = listen / q = quit] ").strip().lower()
        if cmd == "q":
            voice.speak("Goodbye.")
            break

        try:
            text = voice.listen_once(8)
            if not text:
                voice.speak("I didn't hear anything.")
                continue

            answer = agent.run(text)
            print(f"\n🤖 AI > {answer}")
            voice.speak(answer)

        except KeyboardInterrupt:
            print("\nStopped.")
            break
        except Exception as e:
            print(f"\nERROR > {e}")
            voice.speak("I hit an error. Check the terminal for details.")

if __name__ == "__main__":
    main()
