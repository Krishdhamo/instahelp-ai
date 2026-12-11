import os
import sys
from dotenv import load_dotenv

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

load_dotenv(os.path.join(BACKEND_DIR, ".env"))
load_dotenv()

from agent.orchestrator import get_agent_executor  # noqa: E402


def test():
    try:
        executor = get_agent_executor()
        res = executor.invoke({"input": "Hello", "chat_history": []})
        print("Success:", res)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    test()
