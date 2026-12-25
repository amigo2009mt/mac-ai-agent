import os
from dotenv import load_dotenv
from agent import Agent

load_dotenv()

BANNER = '''\n╔════════════════════════════════════════════╗
║        MAC AI AGENT — POWER MODE           ║
║  Brain + Tools + Screen + Memory + Safety  ║
╚════════════════════════════════════════════╝\n'''

def main():
    print(BANNER)
    agent = Agent(os.getenv('OPENAI_API_KEY'), os.getenv('OPENAI_MODEL', 'gpt-5.6'))
    while True:
        try:
            text = input('You > ').strip()
        except (EOFError, KeyboardInterrupt):
            print('\nBye.')
            break
        if text.lower() in {'exit','quit'}:
            break
        if not text:
            continue
        try:
            print('\nAI > ' + agent.run(text))
        except Exception as e:
            print(f'\nERROR > {e}')

if __name__ == '__main__':
    main()
