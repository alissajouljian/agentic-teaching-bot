SYSTEM = "You are an expert teaching assistant. Structed, sound, and grounded in slides. Cite as [Slide N]."

SLIDE_SUMMARY_PROMPT = """Extracted text:
{slide_context}
Task:
1. Short summary.
2. Main concepts with slide refs.
3. Prerequisites.
## Lecture Summary
## Main Concepts
## Prerequisites"""

TEACHING_PLAN_PROMPT = """SUMMARY: {summary}
CONCEPTS: {concepts}
Duration: {duration}m, Audience: {audience}, Language: {language}
Create:
1. Learning Objectives
2. Timed Plan
3. Exercise
4. Recap"""

WEB_RESOURCES_PROMPT = """Results: {search_results}
Topic: {topic}
Write 1-line justification for each. Keep top {top_k}."""

REVISION_PROMPT = """PLAN: {teaching_plan}
SLIDES: {slide_context}
Check realism, timing, and grounding for {duration}m with {audience}."""

EMAIL_BODY_PROMPT = """Recipient: {recipient}, Topic: {topic}, Audience: {audience}, Duration: {duration}m.
Write email in {language} with the plan and links."""

def build_slide_summary_prompt(txt):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": SLIDE_SUMMARY_PROMPT.format(slide_context=txt)}]

def build_teaching_plan_prompt(s, c, d, a, l):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": TEACHING_PLAN_PROMPT.format(summary=s, concepts=c, duration=d, audience=a, language=l)}]

def build_web_resources_prompt(r, t, k=5):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": WEB_RESOURCES_PROMPT.format(search_results=r, topic=t, top_k=k)}]

def build_revision_prompt(p, t, d, a):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": REVISION_PROMPT.format(teaching_plan=p, slide_context=t, duration=d, audience=a)}]

def build_email_body_prompt(r, t, a, d, l, p, w):
    u = EMAIL_BODY_PROMPT.format(recipient=r, topic=t, audience=a, duration=d, language=l) + f"\n\nPLAN:\n{p}\n\nLINKS:\n{w}"
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": u}]
