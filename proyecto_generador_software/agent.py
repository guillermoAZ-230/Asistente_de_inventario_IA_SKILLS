import os
from dotenv import load_dotenv
from groq import Groq
from skills import SKILL_CATALOG


class SoftwareAgent:
    def __init__(self, model_name: str = "qwen/qwen3.8-27b"):
        load_dotenv()
        api_key = os.environ.get("GROQ_API_KEY")
        self.client = Groq(api_key=api_key)
        self.model_name = model_name

    def ejecutar_skill(self, skill_key: str, descripcion_proyecto: str) -> str:
        if skill_key not in SKILL_CATALOG:
            raise ValueError(f"Skill '{skill_key}' no existe en SKILL_CATALOG.")

        system_prompt = SKILL_CATALOG[skill_key]["system_prompt"]

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": descripcion_proyecto},
        ]

        completion = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=0.2,
            max_tokens=800,
        )

        return completion.choices[0].message.content or ""

