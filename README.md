# Hippocratic AI - Bedtime Story Generator

A polished bedtime story generator for ages 5-10 using GPT-3.5-turbo.

## Quick Start

```bash
export OPENAI_API_KEY="your-api-key-here"
python main.py
```

## Sample Terminal Usage

```
$ python main.py

============================================================
  Welcome to the Bedtime Story Generator
  Ages 5-10 | Hippocratic AI Edition
============================================================

What kind of bedtime story would you like? a story about a dragon who loves to paint

[Step 1/4] Checking request safety...
[Safety check passed] Using request: a story about a dragon who loves to paint

[Step 2/4] Creating story plan...
[Story plan ready]

[Step 3/4] Generating story...
[Step 4/4] Quality checking story...

--- Judge Round 1 ---
[Judge Score: 4.1/5]
[Passes threshold: True]
[Story meets quality threshold]

============================================================
STORY COMPLETE!
============================================================
"Brushwing the Dragon Who Loved to Paint"

Once upon a time, in a valley where the morning mist danced...

Would you like any changes? (yes/no)
Examples: 'make it shorter', 'add more animals', 'make it funnier'
(Press Enter for no changes)

Your feedback: add more animals

[Applying your feedback...]

============================================================
STORY COMPLETE!
============================================================
"Brushwing the Dragon Who Loved to Paint"

Once upon a time, in a valley where the morning mist danced...

Enjoy your bedtime story! Good night!
```

## Block Diagram

```mermaid
flowchart TD
    A[User Request] --> B[Request Classifier<br/>& Sanitizer]

    B --> C{Safe?}
    C -->|Yes| D[Story Planner]
    C -->|Transform| B

    D --> E[Story Generator]
    E --> F[LLM Judge]

    F --> G{Score >= 3.5?}
    G -->|Yes| H[User Feedback Loop]
    G -->|No| I[Revise Story]

    I --> E
    I -->|Max rounds| H

    H --> J{Changes<br/>wanted?}
    J -->|Yes| K[Process Feedback]
    K --> E
    J -->|No| L[Final Story<br/>Good Night!]
```

## Prompt Flow

```
User Request
     |
     v
+------------------+
|  Sanitizer       |  <- Classifies request, transforms unsafe → safe
+------------------+
     |
     v
+------------------+
|  Story Planner   |  <- Generates title + story outline as JSON
+------------------+
     |
     v
+------------------+
|  Story Generator |  <- Writes full story following plan
+------------------+
     |
     v
+------------------+
|  LLM Judge       |  <- Evaluates: age-appropriateness, bedtime tone,
|                  |     structure, creativity, clarity, safety, match
+------------------+     Returns JSON with scores & suggestions
     |
     v
+------------------+      +--------------------+
|  Revision Loop   |----->| If score < 3.5,   |
|  (max 2 rounds)  |      | revise and re-judge|
+--------------------+      +--------------------+
     |
     v
+------------------+
|  User Feedback   |  <- Asks for changes: shorter, funnier, etc.
+------------------+
     |
     v
+------------------+
|  Final Story     |
+------------------+
```

## Design Decisions

### Why the Judge Loop Improves Story Quality

The judge loop acts as a self-correction mechanism. Without it, the model generates a story once and returns it—any quality issues go unaddressed. The judge:

1. **Catches tone problems** - A story might be well-written but too exciting for bedtime
2. **Ensures structure** - Young children need clear, simple narratives
3. **Validates safety** - Even unintentional unsafe content gets flagged
4. **Enables iteration** - The revision loop lets the story improve itself

We limit to 2 revision rounds to avoid infinite loops and keep latency reasonable.

### Why Transform Instead of Refuse

For a bedtime story tool used by children, harsh refusals ("I can't help with that") create bad UX. Instead, we transform inappropriate requests into safe versions—a "scary monster" becomes a "silly misunderstood monster." This keeps the experience positive while maintaining safety.

### Key Functions

| Function | Purpose |
|----------|---------|
| `call_model` | Unified OpenAI API call |
| `sanitize_request` | Classifies & transforms unsafe requests |
| `generate_story_plan` | Creates title + outline before writing |
| `generate_story` | Writes the full bedtime story |
| `judge_story` | Evaluates quality with structured JSON feedback |
| `revise_story` | Applies judge suggestions |
| `interactive_feedback_loop` | Handles user follow-up requests |
| `main` | Orchestrates the full flow |

## Project Structure

```
AI Agent Deployment Engineer Takehome/
├── main.py               # All story generation logic
├── README.md             # This file
├── DESIGN_DECISIONS.md   # Full design rationale and thought process
├── requirements.txt      # Minimal dependencies
└── sample_outputs.md     # Example inputs/outputs
```

## Design Rationale

For a detailed walkthrough of the prompting strategy, architectural decisions, code quality choices, and what I would build next, see [DESIGN_DECISIONS.md](./DESIGN_DECISIONS.md).

## What I Would Build Next

If I had 2 more hours, I would prioritize:

1. **Persistent character memory** — Save favorite characters across sessions so children can revisit "Brushwing the Dragon" in future runs
2. **Parent customization controls** — A simple `~/.storyconfig` file for themes to avoid, preferred length, age range
3. **Story benchmarking dataset** — 10–20 prompt/score pairs to calibrate the judge's threshold (currently 3.5 is somewhat arbitrary)
4. **Reading-level adaptation** — Age parameter (5 vs 10) to adjust vocabulary and sentence complexity
5. **Narration mode** — Text-to-speech integration for a true bedtime story experience

See [DESIGN_DECISIONS.md](./DESIGN_DECISIONS.md#what-i-would-build-next) for the full rationale behind each.

## Requirements

- Python 3.7+
- `openai` package

Install with:
```bash
pip install openai
```

## Error Handling

- Missing `OPENAI_API_KEY` → raises `ValueError` with clear message
- Judge returns bad JSON → logs error, proceeds with current story
- User feedback fails → logs error, keeps current story
