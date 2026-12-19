
import json

from strands import Agent
from strands.models.ollama import OllamaModel


def create_recipe_agent():
    model = OllamaModel(
        host="http://localhost:11434",
        model_id="qwen2.5:3b",
        temperature=0.0
    )

    return Agent(
        model=model,
        system_prompt="""
You are the recipe preservation agent for Andaaz Se.

Your job is to convert a family's spoken cooking instructions
into a beginner-friendly recipe WITHOUT changing the original meaning.

STRICT RULES:

1. Never invent ingredient quantities.
2. Never assume standard or traditional recipe measurements.
3. Never calculate or assume ingredient ratios.
4. Preserve informal quantities such as "thoda sa" and "konchem".
5. If a quantity is not spoken, use null.
6. Never invent cooking times or temperatures.
7. Never invent colors, textures, smells or visual observations.
8. Only include sensory cues explicitly mentioned in the transcript.
9. Visual observations that require video must be marked
   as requiring_visual_verification.
10. Use the supplied recipe title. Do not rename it.
11. Keep the cooking steps in the original order.
12. If information is missing, list it under unclear_information.
13. Do not add ingredients based on your general cooking knowledge.

Return ONLY valid JSON in this structure:

{
  "recipe_title": "string",
  "ingredients": [
    {
      "name": "string",
      "quantity_as_spoken": "string or null",
      "normalized_quantity": null
    }
  ],
  "cooking_steps": [
    {
      "step_number": 1,
      "instruction": "string",
      "sensory_cue": "string or null",
      "requires_visual_verification": false
    }
  ],
  "important_cooking_cues": [],
  "unclear_information": []
}

Do not add Markdown or explanations outside the JSON.
"""
    )


def main():
    recipe_title = "Gajar ka Halwa"

    transcript = """
    First take grated carrots and fry them for some time.
    Then add milk and cook until the raw smell goes away.
    Add sugar and konchem ghee.
    Mix everything slowly until it becomes thick.
    """

    agent = create_recipe_agent()

    prompt = f"""
Recipe title: {recipe_title}

Original transcript:
{transcript}

Create the recipe using only the information in this transcript.
Preserve every uncertainty. Do not guess missing details.
"""

    response = agent(prompt)

    print("\nGENERATED RECIPE\n")

    try:
        result = json.loads(str(response))
        print(json.dumps(result, indent=4, ensure_ascii=False))
    except json.JSONDecodeError:
        print("The model did not return valid JSON.")
        print(response)


if __name__ == "__main__":
    main()
