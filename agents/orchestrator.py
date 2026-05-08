import logging
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from llm_backend import generate
from tools.web_search import format_results, search
from agents.prompts import (
    build_email_body_prompt,
    build_revision_prompt,
    build_slide_summary_prompt,
    build_teaching_plan_prompt,
    build_web_resources_prompt,
)

logger = logging.getLogger(__name__)

class State(Enum):
    IDLE = auto()
    SUMMARISING = auto()
    PLANNING = auto()
    RESEARCHING = auto()
    REVISING = auto()
    EMAIL_DRAFT = auto()
    AWAITING_CONFIRMATION = auto()
    SENDING = auto()
    DONE = auto()
    ERROR = auto()

@dataclass
class SessionData:
    slides: any = None
    duration: str = "60"
    audience: str = "students"
    language: str = "English"
    recipient_email: str = ""
    slide_summary: str = ""
    concepts: str = ""
    teaching_plan: str = ""
    web_results: list = field(default_factory=list)
    web_resources_formatted: str = ""
    revision_notes: str = ""
    email_subject: str = ""
    email_body: str = ""
    state: State = State.IDLE
    last_error: str = ""
    log: list = field(default_factory=list)

    def add_log(self, msg):
        t = time.strftime("%H:%M:%S")
        self.log.append(f"[{t}] {msg}")

    @property
    def topic(self):
        return self.slides.filename.split('.')[0].replace('_', ' ') if self.slides else "Topic"

    def status_report(self):
        res = [f"State: {self.state.name}", f"File: {self.slides.filename if self.slides else 'none'}"]
        if self.last_error: res.append(f"Error: {self.last_error}")
        return "\n".join(res)

class TeachingAssistantOrchestrator:
    async def run_summarise(self, session):
        session.state = State.SUMMARISING
        txt = session.slides.full_text(12000)
        res = await generate(build_slide_summary_prompt(txt))
        session.slide_summary = res
        session.concepts = res.split("## Main Concepts")[1].split("##")[0] if "## Main Concepts" in res else res
        return res

    async def run_plan(self, session):
        session.state = State.PLANNING
        res = await generate(build_teaching_plan_prompt(session.slide_summary, session.concepts, session.duration, session.audience, session.language))
        session.teaching_plan = res
        return res

    async def run_research(self, session):
        session.state = State.RESEARCHING
        q = f"{session.topic} resources"
        results = await search(q)
        session.web_results = results
        fmt = format_results(results)
        annotated = await generate(build_web_resources_prompt(fmt, session.topic))
        session.web_resources_formatted = annotated
        return annotated

    async def run_revision(self, session):
        session.state = State.REVISING
        txt = session.slides.full_text(6000)
        res = await generate(build_revision_prompt(session.teaching_plan, txt, session.duration, session.audience))
        session.revision_notes = res
        return res

    async def run_email_draft(self, session):
        session.state = State.EMAIL_DRAFT
        msg = build_email_body_prompt(session.recipient_email, session.topic, session.audience, session.duration, session.language, session.teaching_plan, session.web_resources_formatted)
        body = await generate(msg)
        session.email_subject = f"Plan: {session.topic}"
        session.email_body = body
        session.state = State.AWAITING_CONFIRMATION
        return session.email_subject, body

    async def run_full_pipeline(self, session, cb=None):
        if cb: await cb("Summarizing...")
        await self.run_summarise(session)
        if cb: await cb("Planning...")
        await self.run_plan(session)
        if cb: await cb("Researching...")
        await self.run_research(session)
        if cb: await cb("Revising...")
        await self.run_revision(session)
        if cb: await cb("Drafting...")
        await self.run_email_draft(session)

    def build_preview(self, session):
        return f"# {session.topic}\n\n## Plan\n{session.teaching_plan}\n\n## Links\n{session.web_resources_formatted}"
