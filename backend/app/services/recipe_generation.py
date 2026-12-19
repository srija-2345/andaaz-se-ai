
import json
import re
from math import isfinite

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
You are a careful family recipe preservation assistant.

Convert cooking speech into a beginner-friendly recipe.
Use video observations only as supporting evidence.

STRICT RULES:

1. Ingredients must be explicitly supported by speech.
2. Never invent, replace, or add ingredients.
3. Never transfer quantities between ingredients.
4. Preserve original spoken quantity expressions.
5. Translate informal expressions only when supported:
   "thoda sa" = "A little"
   "bahut thoda" = "A very small amount"
   "swad anusar" = "To taste"
   "konchem" = "A little"
   "zarurat ke anusar" = "As needed"
6. Never invent exact measurements.
7. If a quantity is missing, use null for both quantity fields.
8. Preserve cooking order.
9. Write clear, short English instructions.
10. Do not invent cooking actions.
11. Use visual observations only when they directly support a step.
12. Never infer an action from an ingredient merely being visible.
13. Never invent colours, textures, gestures or signs of doneness.
14. Do not invent timestamps.
15. Preserve important sensory cues only when supported by speech
    or direct visual evidence.
16. Put uncertain or missing details in unclear_information.
17. Do not repeat the transcript.
18. Return valid JSON only.

Return exactly this structure:

{
  "recipe_title": "string",
  "ingredients": [
    {
      "name": "string",
      "quantity_as_spoken": null,
      "normalized_quantity": null,
      "quantity_status": "unknown",
      "source": "speech"
    }
  ],
  "cooking_steps": [
    {
      "step_number": 1,
      "instruction": "Simple English instruction",
      "timestamp_seconds": null,
      "sensory_cue": null,
      "visual_observation": null,
      "requires_visual_verification": true
    }
  ],
  "important_cooking_cues": [],
  "unclear_information": []
}
"""
    )


def normalize_text(text):
    return set(
        re.findall(r"[a-z0-9]+", str(text).lower())
    )


def valid_timestamp(value):
    try:
        timestamp = float(value)

        if isfinite(timestamp) and timestamp >= 0:
            return timestamp

    except (TypeError, ValueError):
        pass

    return None


def parse_agent_response(response):
    response_text = str(response).strip()

    response_text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response_text,
        flags=re.IGNORECASE
    ).strip()

    start = response_text.find("{")
    end = response_text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError(
            "The AI did not return valid recipe JSON."
        )

    try:
        recipe = json.loads(
            response_text[start:end + 1]
        )
    except json.JSONDecodeError as error:
        raise ValueError(
            "The AI returned malformed recipe JSON."
        ) from error

    if not isinstance(recipe, dict):
        raise ValueError("Recipe response must be a JSON object.")

    required_fields = [
        "ingredients",
        "cooking_steps",
        "important_cooking_cues",
        "unclear_information"
    ]

    for field in required_fields:
        if not isinstance(recipe.get(field), list):
            raise ValueError(
                f"Missing or invalid recipe field: {field}"
            )

    return recipe


def find_speech_timestamp(step, segments):
    instruction_words = normalize_text(
        step.get("instruction", "")
    )

    if not instruction_words:
        return None

    best_segment = None
    best_score = 0.0

    for segment in segments:
        if not isinstance(segment, dict):
            continue

        segment_words = normalize_text(
            segment.get("text", "")
        )

        if not segment_words:
            continue

        score = (
            len(instruction_words & segment_words)
            / len(instruction_words)
        )

        if score > best_score:
            best_score = score
            best_segment = segment

    if best_segment and best_score >= 0.2:
        return valid_timestamp(
            best_segment.get("start_seconds")
        )

    return None


def align_step_timestamps(steps, segments):
    valid_segments = [
        segment
        for segment in segments
        if isinstance(segment, dict)
        and valid_timestamp(
            segment.get("start_seconds")
        ) is not None
    ]

    for step in steps:
        step["timestamp_seconds"] = find_speech_timestamp(
            step,
            valid_segments
        )

    return steps


def normalize_ingredients(ingredients):
    normalized_ingredients = []

    for ingredient in ingredients:
        if not isinstance(ingredient, dict):
            continue

        name = ingredient.get("name")

        if not isinstance(name, str) or not name.strip():
            continue

        spoken_quantity = ingredient.get(
            "quantity_as_spoken"
        )

        normalized_quantity = ingredient.get(
            "normalized_quantity"
        )

        if (
            not isinstance(spoken_quantity, str)
            or not spoken_quantity.strip()
        ):
            spoken_quantity = None

        if (
            not isinstance(normalized_quantity, str)
            or not normalized_quantity.strip()
        ):
            normalized_quantity = None

        # A normalized quantity must never replace
        # a missing original spoken quantity.
        if spoken_quantity is None:
            normalized_quantity = None

        normalized_ingredients.append({
            "name": name.strip(),
            "quantity_as_spoken": spoken_quantity,
            "normalized_quantity": normalized_quantity,
            "quantity_status": (
                "spoken" if spoken_quantity else "unknown"
            ),
            "source": "speech"
        })

    return normalized_ingredients


def align_visual_observations(
    steps,
    observations,
    max_gap=2.5
):
    valid_observations = [
        observation
        for observation in observations
        if isinstance(observation, dict)
        and observation.get("is_relevant") is True
        and valid_timestamp(
            observation.get("timestamp_seconds")
        ) is not None
        and isinstance(
            observation.get("observation"), str
        )
        and observation["observation"].strip()
    ]

    for step in steps:
        step["visual_observation"] = None

        # Visual observations are supporting evidence,
        # not proof that an action or sensory cue occurred.
        step["requires_visual_verification"] = True

        timestamp = valid_timestamp(
            step.get("timestamp_seconds")
        )

        if timestamp is None or not valid_observations:
            continue

        closest = min(
            valid_observations,
            key=lambda item: abs(
                timestamp - item["timestamp_seconds"]
            )
        )

        observation_time = valid_timestamp(
            closest.get("timestamp_seconds")
        )

        if (
            observation_time is not None
            and abs(timestamp - observation_time) <= max_gap
        ):
            step["visual_observation"] = (
                closest["observation"].strip()
            )

    return steps


def add_unclear_information(recipe):
    unclear = recipe["unclear_information"]

    for ingredient in recipe["ingredients"]:
        if ingredient["quantity_status"] == "unknown":
            message = (
                f"Quantity for {ingredient['name']} "
                "was not clearly mentioned."
            )

            if message not in unclear:
                unclear.append(message)

    return recipe


def generate_recipe(
    transcript: str,
    recipe_title: str,
    timestamped_segments=None,
    visual_observations=None
):
    if not isinstance(transcript, str) or not transcript.strip():
        raise ValueError("Transcript cannot be empty.")

    if not isinstance(recipe_title, str) or not recipe_title.strip():
        raise ValueError("Recipe title cannot be empty.")

    timestamped_segments = timestamped_segments or []
    visual_observations = visual_observations or []

    agent = create_recipe_agent()

    relevant_observations = [
        observation
        for observation in visual_observations
        if isinstance(observation, dict)
        and observation.get("is_relevant") is True
    ]

    prompt_data = {
        "recipe_title": recipe_title.strip(),
        "transcript": transcript,
        "speech_segments": timestamped_segments,
        "visual_observations": relevant_observations
    }

    response = agent(
        "Generate a beginner-friendly recipe from this data. "
        "Use speech as the source of ingredients, quantities "
        "and cooking order. Use visual observations only as "
        "supporting evidence. Do not invent information. "
        "Return JSON only:\n"
        + json.dumps(prompt_data, ensure_ascii=False)
    )

    recipe = parse_agent_response(response)

    recipe["recipe_title"] = recipe_title.strip()

    recipe["ingredients"] = normalize_ingredients(
        recipe["ingredients"]
    )

    recipe["cooking_steps"] = [
        step
        for step in recipe["cooking_steps"]
        if isinstance(step, dict)
        and isinstance(step.get("instruction"), str)
        and step["instruction"].strip()
    ]

    recipe["cooking_steps"] = align_step_timestamps(
        recipe["cooking_steps"],
        timestamped_segments
    )

    recipe["cooking_steps"] = align_visual_observations(
        recipe["cooking_steps"],
        relevant_observations
    )

    for index, step in enumerate(
        recipe["cooking_steps"], start=1
    ):
        step["step_number"] = index

        if not isinstance(step.get("sensory_cue"), str):
            step["sensory_cue"] = None

    recipe["important_cooking_cues"] = [
        cue.strip()
        for cue in recipe["important_cooking_cues"]
        if isinstance(cue, str) and cue.strip()
    ]

    recipe["unclear_information"] = [
        item.strip()
        for item in recipe["unclear_information"]
        if isinstance(item, str) and item.strip()
    ]

    return add_unclear_information(recipe)
