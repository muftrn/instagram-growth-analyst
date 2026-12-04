# Hooks & captions — rewrite and generate in the creator's language

**Inputs:** `analysis.json` (`llm_context.hooks_top`, `hooks_bottom`, `top_captions`, `captions`, `keywords`, `hashtags`), the topic(s) the user wants to post about.

**Language:** explain in the user's language. Write every hook/caption in the **creator's content language**: `profile.language`, else the most frequent key in `captions.languages`. If several languages are used (e.g. `tr` + `en`), ask once or offer both. Respect local norms (tu/vous, sen/siz, du/Sie, formal Arabic vs dialect, Hinglish when the account uses it).

## Steps
1. Extract the patterns of `hooks_top` vs `hooks_bottom` (length, question vs statement, numbers, "you"-focus, curiosity gap, specificity).
2. For each requested topic write **10 hooks** across these types: number list, mistake/myth, bold claim, question, before/after, "POV", story opener, how-to, comparison, warning. Max ~10 words for Reels on-screen text, ≤ 125 characters for the caption's first line (what shows before "more").
3. Mark the 3 hooks that best match the account's winning patterns and explain why in one line each.
4. Write **2 full captions** per topic:
   - first line = hook; body = value in short lines; 1 clear CTA matched to the goal (save → useful, share → relatable, comment → opinion, follow → series);
   - searchable keywords used naturally (Instagram search reads captions);
   - 3–5 niche hashtags; prefer those with `lift > 1` in `hashtags`.
5. Rewrite the 3 weakest hooks from `hooks_bottom` and say what changed.

## Output
Tables: `Hook | Type | Why it may work`. Then captions in code blocks so the user can copy them.

## Rules
No clickbait that the content does not deliver. No fake urgency, fake giveaways, or claims about health/finance that need a professional.
