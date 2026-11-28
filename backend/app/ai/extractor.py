import os
import json

from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

_client = None


def get_client():
    # Created lazily so a missing GROQ_API_KEY only breaks AI features,
    # not the whole API at startup.
    global _client
    if _client is None:
        _client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    return _client

def extract_task_info(user_input):

    prompt = f"""
Extract:

- project
- task
- deadline
- priority

Priority can be:
High
Medium
Low

If no project is mentioned,
generate a suitable project name.

Return ONLY valid JSON.

Example:

{{
  "project": "Ecommerce",
  "task": "Fix payment API",
  "deadline": "tomorrow",
  "priority": "High"
}}

User Input:
{user_input}
"""

    response = get_client().chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    content = response.choices[0].message.content

    # Remove markdown formatting if present
    content = content.replace("```json", "")
    content = content.replace("```", "")
    content = content.strip()

    return json.loads(content)