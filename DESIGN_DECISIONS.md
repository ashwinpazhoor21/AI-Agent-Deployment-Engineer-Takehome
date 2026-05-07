# Design Decisions

## Project Goal

This system generates bedtime stories for children ages 5–10 using GPT-3.5-turbo. The core experience we're aiming for: a child or parent asks for a specific kind of story, and the system produces a warm, imaginative, structurally sound story that feels appropriate for winding down at bedtime—not too exciting, not too scary, but genuinely engaging.

## Prompting Strategy

### Why Generation and Evaluation Are Separate

The judge loop exists because generation and evaluation are different cognitive tasks. When a model writes a story, it's optimizing for coherence and engagement. When a separate model evaluates that story, it can apply a rubric without being biased by the effort already put into writing. This mirrors how a human editor works—distance creates perspective.

In the code, `generate_story` and `judge_story` are completely separate functions with separate prompts. The generator prompt never mentions evaluation criteria; it focuses purely on creative output. The judge prompt never tries to write—only assess.

### How Prompts Enforce Bedtime Tone and Safety

The generation prompt explicitly instructs the model to produce "a cozy bedtime story—soothing, not exciting." This framing prevents the model from defaulting to adventure-story energy. The judge then validates this: `bedtime_tone` is one of seven scored dimensions, so a story that's too action-packed will lose points even if it's well-written.

Safety works differently here than in typical content filtering. Rather than refusing "scary monster story," the sanitizer transforms it into "a silly misunderstood monster story." This keeps the system child-friendly without creating a negative experience. A refusal feels like punishment; a transformation feels like redirection.

### The Planner/Judge/Revision Architecture

I initially considered a single-prompt approach where the model generates and self-evaluates in one call. The separate architecture won for two reasons:

1. **Token efficiency**: A single super-prompt conflates instructions and examples, eating into the story's token budget.

2. **Cleaner revision**: When the judge returns structured JSON with `areas_for_improvement` and `revision_suggestions`, those fields map directly into the revision prompt. The feedback loop becomes explicit and traceable rather than implicit in a self-modified draft.

The planner runs first because outlining before writing produces better structure. For this age group especially, clear narrative beats matter—children follow simple setups, gentle conflicts, and resolutions more easily than open-ended or cyclical narratives.

### Structured Rubric in the Judge

The judge returns a JSON object with seven dimensions, each scored 1–5. This wasn't just for rigor—it was for debuggability. When a story fails, I can see exactly which dimension caused it. Without the rubric, I'd only know "something feels off." With it, I know "the bedtime tone score was 2 because the ending had too much action."

## Code Quality Decisions

### Modular Functions

Each step in the pipeline maps to a single function: `sanitize_request`, `generate_story_plan`, `generate_story`, `judge_story`, `revise_story`. This wasn't over-engineering—it was practical debugging. If the judge returns bad JSON, I can see that in `judge_story`. If the story is too long, I check `generate_story`. Each function does one thing.

### Minimal Dependencies

Only `openai` is required. I avoided LangChain, LlamaIndex, and other frameworks because this task doesn't need them. Adding a framework means maintaining compatibility, learning its quirks, and explaining it in an interview. The stdlib `json`, `os`, `re`, and `typing` modules handle everything else.

### Environment Variables and Error Handling

The `call_model` function raises a `ValueError` with a clear message if `OPENAI_API_KEY` isn't set. This fails fast and visibly rather than producing a confusing API error downstream. Similarly, judge JSON parsing wraps failures gracefully—the system logs the error and proceeds with the current story rather than crashing.

### Limiting Revision Loops

The revision loop caps at 2 rounds (`MAX_REVISION_ROUNDS = 2`). This prevents infinite loops if the judge keeps failing to pass the story, and it keeps latency reasonable. Generating and judging a story costs two API calls; two revisions means at most six calls. Without the cap, a pathological story could spiral.

### Why Simplicity Was Prioritized

This codebase needs to be explainable in an interview. An interviewer should be able to read `main()` and understand the full flow in under a minute. The functions should read like English descriptions of what they do. This constraints all decisions: no clever metaprogramming, no class hierarchies, no abstraction layers that don't earn their keep.

## Creativity & Product Thinking

### Designing for Bedtime Specifically

Most story generation systems optimize for engagement or creativity. This one optimizes for bedtime. That's a different emotional register. A bedtime story should leave a child feeling safe, calm, and ready for sleep—not buzzing with excitement. The prompts encode this by explicitly asking for "cozy resolution" and "winding down."

The title field exists because children love having a named story they can request again. "Tell me the dragon who paints again" is a more natural interaction than re-describing the plot.

### The User Feedback Loop

The feedback loop after generation is intentionally simple. Rather than building a complex intent classifier for arbitrary edits, I relied on regex patterns that match common request types: "shorter," "funnier," "more animals." This covers 80% of what a parent or child would actually ask, and it's auditable. You can read the pattern-matching code and immediately understand what it does.

### Balancing Imagination and Safety

The sanitizer's transformation logic is the most "creative" part of the system. "A scary monster" → "A silly misunderstood monster" preserves the imaginative core while flipping the emotional valence. This felt more aligned with the project's spirit than a flat refusal, which would feel like the machine broke.

## Tradeoffs & Constraints

### Assignment Time Constraints

With a 2–3 hour window, I prioritized a working pipeline over advanced features. The current system does what it says; future versions could do more. I deliberately avoided starting with a more complex architecture that I might not finish.

### Prompt Engineering vs. Fine-Tuning

Fine-tuning GPT-3.5-turbo for story generation would likely produce better results per call, but it requires labeled training data and a training pipeline. Prompt engineering achieves 80% of the quality with a fraction of the complexity. For this assignment, prompt engineering was the right tradeoff: faster iteration, no data collection, fully API-based.

### Latency and Cost

GPT-3.5-turbo is fast and cheap relative to larger models. A full generation + judging + one revision typically completes in under 10 seconds. If I used GPT-4 or a fine-tuned model, quality might improve but cost per story would increase significantly and latency would rise.

### Avoiding Overengineering

I deliberately skipped: parent authentication, story persistence, multiple language support, reading level adjustment, and character customization. Each of these is a legitimate feature, but adding them would bloat the codebase and distract from the core pipeline. The judge loop and revision architecture are the main technical differentiators—those are what I wanted to demonstrate clearly.

## What I Would Build Next

### Persistent Character Memory

Right now, no story state persists between runs. A child might want to revisit "Brushwing the Dragon" in a future session. Storing character templates in a simple JSON file would enable this without adding database complexity.

### Parent Customization Controls

A `~/.storyconfig` file with preferences (themes to avoid, preferred story length, age range) would let parents customize without rebuilding prompts. This feels like the natural next layer of personalization.

### Story Benchmarking

A small evaluation set of 10–20 prompt/score pairs would let me measure whether judge revisions actually improve stories over time. Right now, the threshold of 3.5 is somewhat arbitrary. With data, I could calibrate it more rigorously.

### Reading-Level Adaptation

Ages 5–10 spans significant developmental ground. A 5-year-old benefits from shorter sentences and simpler vocabulary; a 10-year-old can handle more complex plots. Adding an age parameter to the prompts would be straightforward and high-impact.

### Narration Mode

The current output is plain text. Adding a text-to-speech integration (or even just an exported audio file) would make this a true bedtime story experience rather than a story to read. This is where the product could differentiate most clearly.
