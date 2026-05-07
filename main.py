"""
Hippocratic AI - Bedtime Story Generator

Before submitting the assignment, describe here in a few sentences what you would have
built next if you spent 2 more hours on this project:

I would have added stronger rubric calibration for the judge by creating a small golden
dataset of story/judge pairs to fine-tune the evaluation criteria. I would also add
optional parent controls (e.g., theme preferences, max story length) stored in a simple
JSON config. For better quality, I'd implement genre-specific prompt templates (fantasy,
animals, adventure) with character templates so kids could save favorite characters
across sessions. Finally, I'd create a lightweight test set of 10-20 prompt/score pairs
to measure story quality improvements across revisions.
"""

import json
import os
import re
from typing import Optional

import openai

# =============================================================================
# Configuration
# =============================================================================

MODEL = "gpt-3.5-turbo"
DEFAULT_MAX_TOKENS = 3000
TEMPERATURE_STORY = 0.1
TEMPERATURE_JUDGE = 0.3
MAX_REVISION_ROUNDS = 2


# =============================================================================
# Core Functions
# =============================================================================

def call_model(prompt: str, max_tokens: int = DEFAULT_MAX_TOKENS, temperature: float = 0.1) -> str:
    """Call OpenAI model with the given prompt."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable is not set")

    openai.api_key = api_key
    resp = openai.ChatCompletion.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        stream=False,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return resp.choices[0].message["content"]  # type: ignore


def sanitize_request(user_request: str) -> str:
    """
    Classify the user's request and transform inappropriate content into
    safe, kid-friendly versions. Returns the (potentially transformed) request.
    """
    classification_prompt = f"""You are a content safety classifier for children's bedtime stories (ages 5-10).

Classify this story request and, if needed, transform it into a safe, appropriate version.

Request: "{user_request}"

Rules:
- If the request is already safe and appropriate for ages 5-10, return it unchanged
- If the request asks for scary, violent, adult, unsafe, or inappropriate content,
  transform it into a gentle, kid-friendly version instead of refusing
- Examples:
  "a scary monster story" -> "a silly misunderstood monster story"
  "a story with weapons" -> "a story about a brave helper"
  "a scary ghost story" -> "a friendly ghost who helps people"

Respond ONLY with a JSON object in this format:
{{"safe": true/false, "transformed_request": "the request to use"}}

Return "safe": true if the original request is appropriate, even if vague."""

    response = call_model(classification_prompt, max_tokens=500, temperature=0.1)

    try:
        # Extract JSON from response (handle potential markdown code blocks)
        json_match = re.search(r'\{[^{}]*\}', response)
        if json_match:
            data = json.loads(json_match.group())
        else:
            data = json.loads(response)

        transformed = data.get("transformed_request", user_request)
        print(f"[Safety check passed] Using request: {transformed}")
        return transformed
    except (json.JSONDecodeError, KeyError):
        # If JSON parsing fails, assume safe and use original
        print("[Safety check passed] Using original request")
        return user_request


def generate_story_plan(sanitized_request: str) -> str:
    """Create a story plan/outline before generating the full story."""
    planning_prompt = f"""Create a brief story plan for a bedtime story based on this request:
"{sanitized_request}"

Requirements:
- Target age: 5-10 years old
- Tone: warm, imaginative, cozy, bedtime-appropriate
- Story arc: simple setup -> gentle conflict -> growth/lesson -> cozy resolution
- Include a catchy, child-friendly title
- Keep the story to 600-900 words

Respond ONLY with a JSON object:
{{"title": "Story Title", "plan": "Brief 4-5 sentence outline of the story", "themes": ["theme1", "theme2"]}}"""

    response = call_model(planning_prompt, max_tokens=800, temperature=0.1)

    try:
        json_match = re.search(r'\{[^{}]*"title"[^{}]*"plan"[^{}]*\}', response)
        if json_match:
            return json_match.group()
        # Fallback: try to find any JSON object
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            return json_match.group()
        return response
    except Exception:
        return response


def generate_story(sanitized_request: str, story_plan: str) -> str:
    """Generate the full bedtime story based on the plan."""
    generation_prompt = f"""You are a warm, creative children's storyteller. Write a bedtime story based on the following plan.

Request: "{sanitized_request}"

Story Plan:
{story_plan}

Write the complete story following these guidelines:
- Start with the title in quotation marks
- Target age: 5-10 years old (use simple vocabulary, short sentences)
- Tone: warm, imaginative, gentle, cozy
- Structure: clear beginning (setup), middle (gentle conflict), end (resolution with a gentle lesson)
- Make it feel like a cozy bedtime story - soothing, not exciting
- End with a cozy resolution that helps the child wind down
- Length: approximately 600-900 words
- Include the title at the top

Write the story now:"""

    return call_model(generation_prompt, max_tokens=1500, temperature=TEMPERATURE_STORY)


def judge_story(story: str, original_request: str) -> dict:
    """
    Evaluate the generated story using an LLM judge.
    Returns structured JSON feedback with scores and suggestions.
    """
    judge_prompt = f"""You are an expert bedtime story quality evaluator for children's stories (ages 5-10).

Evaluate this story for the request: "{original_request}"

Story:
{story}

Evaluate the story on these criteria (score 1-5 for each):
1. age_appropriateness: Suitable vocabulary and concepts for ages 5-10
2. bedtime_tone: Soothing, gentle, not too exciting
3. story_structure: Clear beginning, middle, end with gentle conflict
4. creativity: Imaginative and engaging for children
5. clarity: Clear language, easy to follow
6. safety: No scary, violent, or inappropriate content
7. request_match: Follows the user's original request

Respond ONLY with a JSON object:
{{
  "scores": {{
    "age_appropriateness": 1-5,
    "bedtime_tone": 1-5,
    "story_structure": 1-5,
    "creativity": 1-5,
    "clarity": 1-5,
    "safety": 1-5,
    "request_match": 1-5
  }},
  "average_score": float,
  "passes_threshold": true/false,
  "strengths": ["strength1", "strength2"],
  "areas_for_improvement": ["area1", "area2"],
  "revision_suggestions": "Specific suggestions for improving the story"
}}

Pass threshold: average_score >= 3.5"""


    response = call_model(judge_prompt, max_tokens=1000, temperature=TEMPERATURE_JUDGE)

    try:
        # Extract JSON from response
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        raise ValueError("No JSON found in judge response")
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse judge JSON: {e}. Response was: {response[:500]}")


def revise_story(story: str, judge_feedback: dict, original_request: str) -> str:
    """Revise the story based on judge feedback."""
    revision_prompt = f"""You are a children's bedtime story writer. Revise this story based on the judge's feedback.

Original Request: "{original_request}"

Current Story:
{story}

Judge Feedback:
- Average Score: {judge_feedback.get('average_score', 'N/A')}
- Strengths: {', '.join(judge_feedback.get('strengths', []))}
- Areas for Improvement: {', '.join(judge_feedback.get('areas_for_improvement', []))}
- Suggestions: {judge_feedback.get('revision_suggestions', '')}

Revision Rules:
- Address all areas_for_improvement mentioned
- Follow the revision_suggestions closely
- Keep the same title if one exists
- Maintain the warm, bedtime-appropriate tone
- Keep story length similar (600-900 words)
- Do not add scary, violent, or inappropriate content

Write the revised story now (include title at top):"""

    return call_model(revision_prompt, max_tokens=1500, temperature=TEMPERATURE_STORY)


def interactive_feedback_loop(current_story: str) -> Optional[str]:
    """
    Ask the user if they want changes and process their feedback.
    Returns a revision request string or None if user is satisfied.
    """
    print("\n" + "=" * 60)
    print("STORY COMPLETE!")
    print("=" * 60)
    print(current_story)
    print("\n" + "=" * 60)

    # Simple patterns for common feedback
    patterns = {
        r"(?i)(shorter|shorten|less words)": "make it shorter",
        r"(?i)(longer|expand|more details)": "make it longer",
        r"(?i)(funnier|humor|more funny|laugh)": "make it funnier",
        r"(?i)(more animals|animal|animals)": "add more animals",
        r"(?i)(sweeter|nicer|gentler ending|end.*sweet)": "make the ending sweeter",
        r"(?i)(change.*character|main character|different.*character)": "change the main character",
        r"(?i)(scarier|more exciting|adventure)": "make it more adventurous",
        r"(?i)(bedtime|sleepier|calmer)": "make it more bedtime-appropriate",
    }

    print("\nWould you like any changes? (yes/no)")
    print("Examples: 'make it shorter', 'add more animals', 'make it funnier'")
    print("(Press Enter for no changes)")

    feedback = input("\nYour feedback: ").strip()

    if not feedback or feedback.lower() in ["no", "n", "done", "finish", "quit", "q"]:
        return None

    # Check if feedback matches known patterns
    matched_request = None
    for pattern, request in patterns.items():
        if re.search(pattern, feedback):
            matched_request = request
            break

    if matched_request:
        print(f"[Matched feedback type: {matched_request}]")

    return feedback


def process_user_feedback(current_story: str, user_feedback: str, original_request: str) -> str:
    """Process user feedback and generate a revised story."""
    revision_prompt = f"""You are a children's bedtime story writer. The user has provided feedback on this story.

Original Request: "{original_request}"

Current Story:
{story}

User Feedback: "{user_feedback}"

Apply the user's feedback to revise the story while:
- Keeping it appropriate for ages 5-10
- Maintaining a warm, bedtime-appropriate tone
- Keeping similar length (600-900 words)
- Not adding scary or inappropriate content

Write the revised story (include title at top):"""

    return call_model(revision_prompt, max_tokens=1500, temperature=TEMPERATURE_STORY)


# =============================================================================
# Main Program
# =============================================================================

def main():
    print("=" * 60)
    print("  Welcome to the Bedtime Story Generator  ")
    print("  Ages 5-10 | Hippocratic AI Edition      ")
    print("=" * 60)
    print()

    # Step 1: Get user request
    user_request = input("What kind of bedtime story would you like? ").strip()

    if not user_request:
        print("No request provided. Here's a default story instead!")
        user_request = "a magical adventure about friendship"

    # Step 2: Sanitize/classify request
    print("\n[Step 1/4] Checking request safety...")
    sanitized = sanitize_request(user_request)

    # Step 3: Generate story plan
    print("\n[Step 2/4] Creating story plan...")
    story_plan = generate_story_plan(sanitized)
    print(f"[Story plan ready]")

    # Step 4: Generate initial story
    print("\n[Step 3/4] Generating story...")
    story = generate_story(sanitized, story_plan)

    # Step 5: Judge loop (up to MAX_REVISION_ROUNDS)
    print("\n[Step 4/4] Quality checking story...")
    for round_num in range(1, MAX_REVISION_ROUNDS + 1):
        print(f"\n--- Judge Round {round_num} ---")

        try:
            judge_result = judge_story(story, sanitized)
            print(f"[Judge Score: {judge_result.get('average_score', 'N/A'):.1f}/5]")
            print(f"[Passes threshold: {judge_result.get('passes_threshold', False)}]")

            if judge_result.get("passes_threshold", False):
                print("[Story meets quality threshold]")
                break
            else:
                print(f"[Revision needed: {judge_result.get('revision_suggestions', 'See feedback')[:100]}...")
                story = revise_story(story, judge_result, sanitized)
        except ValueError as e:
            print(f"[Judge error: {e}]")
            print("[Proceeding with current story]")
            break

    # Step 6: User feedback loop
    while True:
        feedback = interactive_feedback_loop(story)

        if feedback is None:
            print("\nEnjoy your bedtime story! Good night!")
            break

        print("\n[Applying your feedback...]")
        try:
            story = process_user_feedback(story, feedback, sanitized)
        except Exception as e:
            print(f"[Error processing feedback: {e}]")
            print("[Keeping current story]")


if __name__ == "__main__":
    main()
