"""Summarize and tag each article with Claude. MILESTONES 3 and 4."""

"""
Milestone 4: make the answer structured and ask Claude to return exactly that shape. Look up "structured outputs" /
"tool use" in the Anthropic docs. Validate the reply with pydantic.

Hint: video transcripts are long and unpunctuated. Truncating content_md to a
few thousand words keeps cost down and rarely hurts the summary.
"""
from typing import Literal
from pydantic import BaseModel, Field

Topic = Literal[
    "result", "preview", "injury", "ranking", "retirement",
    "interview", "coaching", "scheduling", "off-court", "other",
]

class ArticleSummary(BaseModel):
    headline: str = Field(max_length=90, description=(
        "A short, factual headline in English, at most 90 characters. "
        "Lead with the key fact, e.g. 'Alcaraz beats Shelton to reach ATP Finals final'. No clickbait."
    ))
    summary: str = Field(description=(
        "Two sentences in English: who, what, and the key result or score. "
        "Only facts stated in the article; no opinions or hype."
    ))
    tour: Literal["ATP", "WTA", "both", "other"] = Field(description=(
        "ATP for men's tennis, WTA for women's, both if the article covers both, "
        "other for anything else (e.g. ITF, juniors, the business of tennis)."
    ))
    players: list[str] = Field(description=(
        "Players the article is mainly about, with their full names as commonly written in English, "
        "e.g. 'Carlos Alcaraz', not 'Alcaraz' or 'Carlitos'. Empty list if none."
    ))
    tournament: str | None = Field(description=(
        "Official tournament name without sponsor or year, e.g. 'Wimbledon', 'ATP Finals', "
        "'Miami Open'. null if the article is not about a specific tournament."
    ))
    topics: list[Topic] = Field(description="One to three topics that best describe the article.")
    importance: int = Field(ge=1, le=5, description=(
    "How big this news is for a tennis fan, judged by the event, not by how famous the player is. "
    "5 = a Grand Slam title or final, the ATP/WTA Finals title, a new world No. 1, "
    "or the retirement of an all-time great. Only a few stories a year. "
    "4 = a Grand Slam semi-final, any match win at the ATP/WTA Finals, a Masters 1000 or WTA 1000 title, "
    "a Davis Cup or Billie Jean King Cup title, an Olympic medal, "
    "a major injury that rules a top player out of a big event, or a big change to the tour (rules, prize money, calendar). "
    "3 = a notable win or upset at a big event, a smaller title, "
    "other national team news (e.g. Davis Cup or Billie Jean King Cup ties, team selections, captain changes), "
    "or significant coaching or career news. "
    "2 = a routine match result, a preview, or minor news. "
    "1 = trivia, personal life, or off-court gossip. "
    "When in doubt between two levels, choose the lower one."
))

    

"""Milestone 3: send one article to SUMMARY_MODEL and print a 2-sentence summary. """

import os
from dotenv import load_dotenv

load_dotenv()  # read .env once, when this file is first imported

#Module-level constants.
MODEL = os.environ["SUMMARY_MODEL"]
SYSTEM = """You are a tennis journalist who writes a daily news digest for a tennis fan. \
You read one article at a time and extract structured information about it, following the description of each field. \
Use only facts stated in the article: never add scores, names, or results from your own knowledge. \
If the article does not give enough information for a field, use null or an empty list rather than guessing."""

def summarize_article(client, title: str, content_md: str) -> ArticleSummary:
    """Summarize the article with Claude and return the structured ArticleSummary pydantic model."""
    
    user_message = f"Title: {title}\n\nContent:\n{content_md}"

    response = client.messages.parse(
        model = MODEL,
        max_tokens=1000,
        system=SYSTEM,
        messages=[{"role": "user",  "content": user_message}],
        output_format=ArticleSummary
    )

    if response.parsed_output is None: 
        raise ValueError(f"Failed to parse response: {response.stop_reason}")
    
    return response.parsed_output
  

