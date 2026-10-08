import os
import glob
from pydantic import SecretStr
import yaml
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain.agents.middleware.types import InputAgentState
from langchain_core.messages import HumanMessage

SKILLS_DIR = "./skills"

def parse_skill_file(filepath: str) -> dict[str, str]:
    """Extracts metadata and body instructions from a Markdown skill file."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            metadata = yaml.safe_load(parts[1])
            return {
                "name": metadata.get("name", os.path.basename(filepath)),
                "description": metadata.get("description", ""),
                "instructions": parts[2].strip()
            }

    return {
        "name": os.path.splitext(os.path.basename(filepath))[0],
        "description": "No description provided.",
        "instructions": content.strip()
    }

def build_skill_index() -> list[dict[str, str]]:
    """Builds the lightweight registration index for the system prompt."""
    index = []
    for filepath in glob.glob(os.path.join(SKILLS_DIR, "*.md")):
        skill = parse_skill_file(filepath)
        index.append({
            "name": skill["name"],
            "description": skill["description"]
        })
    return index

@tool
def fetch_skill_instruction(skill_name: str) -> str:
    """Tool that retrieves the complete instruction set for a specific skill by name."""
    for filepath in glob.glob(os.path.join(SKILLS_DIR, "*.md")):
        skill = parse_skill_file(filepath)
        if skill["name"].lower() == skill_name.lower():
            return f"--- LOADED SKILL: {skill['name']} ---"
    return f"Error: Skill '{skill_name}' was not found."

def build_system_prompt() -> str:
    """Injects only skill names and descriptions into the agent's core prompt."""
    skills = build_skill_index()
    skills_list_str = "\n".join([f"- **{s['name']}**: {s['description']}" for s in skills])

    return (
        "You are an adaptable AI Assistant capable of executing specialized tasks.\n"
        "You have access to a library of Skills. When a user query matches a skill's description, "
        "you MUST call `fetch_skill_instruction(skill_name)` BEFORE providing your answer.\n\n"
        f"AVAILABLE SKILLS INDEX:\n{skills_list_str}"
    )

def main():
    llm = ChatOpenAI(
        base_url="http://localhost:11434/v1",
        api_key=SecretStr("ollama"),
        model="gpt-oss:20b-cloud",
        temperature=0,
    )

    tools = [fetch_skill_instruction]

    system_prompt = build_system_prompt()
    agent = create_agent(model=llm, system_prompt=system_prompt, tools=tools)

    print("Enter 'stop' / 'bye' / 'quit' / 'exit' to stop execution...")

    # Run Loop
    while True:
        # Ask Question
        print("\n# Question: ")
        user_query = input("> ")

        if user_query.lower() in ("bye", "stop", "quit", "exit"):
            print("Bye 👋")
            break

        # Call Agent
        query = InputAgentState(messages=[HumanMessage(user_query)])

        # Call Agent
        events = agent.stream(query, stream_mode="values")
        for event in events:
            event["messages"][-1].pretty_print()

if __name__ == "__main__":
    main()
