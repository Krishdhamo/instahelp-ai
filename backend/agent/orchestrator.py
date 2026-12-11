import os
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

try:
    from langchain_core.tools.retriever import create_retriever_tool
except ImportError:
    from langchain.tools.retriever import create_retriever_tool

try:
    from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
except ImportError:
    from langchain.agents import AgentExecutor, create_tool_calling_agent

from rag.retriever import get_retriever
from tools.orders import check_order_status
from tools.tickets import create_ticket, delete_ticket


DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"


def get_agent_executor():
    api_key = (os.getenv("GROQ_API_KEY") or "").strip()
    if not api_key or api_key == "your-groq-api-key-here":
        raise RuntimeError(
            "GROQ_API_KEY is not configured. Set it in backend/.env before starting the assistant."
        )

    model_name = (os.getenv("GROQ_MODEL") or DEFAULT_GROQ_MODEL).strip()

    # Initialize the Groq LLM
    llm = ChatGroq(model=model_name, temperature=0)

    # Setup RAG Tool
    retriever = get_retriever()
    rag_tool = create_retriever_tool(
        retriever,
        "search_company_policy_and_faq",
        "Searches and returns excerpts from the company FAQ and Return Policy. Use this tool when answering policy, shipping, payment, warranty, or FAQ questions.",
    )

    # Combine Tools
    tools = [check_order_status, create_ticket, delete_ticket, rag_tool]

    # Define Agent Prompt (Anti-Hallucination)
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a helpful customer support assistant for InstaHelp AI.\n"
            "IMPORTANT RULES:\n"
            "1. For simple greetings or casual conversation, respond politely and ask how you can help without forcing unnecessary tool calls.\n"
            "2. Use the search_company_policy_and_faq tool for questions about return policies, warranties, payment methods, shipping, or FAQs.\n"
            "3. Answer ONLY using the context provided by your tools. If the answer is not in the provided documents or tool outputs, clearly state that you do not know.\n"
            "4. DO NOT make up tracking links, policies, order statuses, or customer details.\n"
            "5. For order inquiries, ask for the order ID if the customer hasn't provided one, then use check_order_status.\n"
            "6. Before calling create_ticket, make sure the customer wants to report an issue, return an item, or file a complaint, and ensure you have both their real name and a clear issue description (ask for them if missing; never invent placeholder names).\n"
            "7. For closing or deleting a ticket, ask for the ticket ID if missing, then use delete_ticket.",
        ),
        ("placeholder", "{chat_history}"),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}"),
    ])

    agent = create_tool_calling_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=8,
    )

    return agent_executor
