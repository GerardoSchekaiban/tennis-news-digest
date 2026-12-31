"""Run the whole pipeline once:  python -m digest.main

Each step is added in its milestone. Uncomment as you go.
"""

from pathlib import Path

import yaml, anthropic, pydantic, voyageai, os
from digest import db, summarize, dedup

from digest.sources import youtube, rss



def run():
    config = yaml.safe_load(Path("config/sources.yaml").read_text())

    # 1. fetch (milestones 1 and 5)
    #articles = youtube.fetch(config.get("youtube", []))
    articles = rss.fetch(config.get("rss", []))
    print(f"fetched {len(articles)} articles")

    # 2. store       (milestone 2)  db.save_articles(...)
    with db.connect() as conn:
        stored = db.save_articles(conn, articles)
        print(f"stored {stored} new articles")

    # 3. summarize   (milestones 3-4)
        client = anthropic.Anthropic()  
        for article_id, title, content_md in db.unsummarized(conn):

            try:
                summary = summarize.summarize_article(client, title, content_md)
                
            except (anthropic.APIError, pydantic.ValidationError, ValueError) as e:
                print(f"Error summarizing article {article_id}: {type(e).__name__}")

            else:
                '''Runs only if the try succeded.'''
                db.save_summary(conn, article_id, summary.model_dump())
                print(f"summarized {summary.headline} , {summary.importance}")

    # 4. dedup       (milestone 6)
        vo = voyageai.Client()
        embedded = dedup.embed_new(conn, vo)
        print(f"embedded {embedded} new articles")

        max_distance = float(os.environ["DEDUP_MAX_DISTANCE"])
        dups = dedup.mark_duplicates(conn, max_distance)
        print(f"marked {dups} duplicates")

    # 5. rank        (milestone 7)
    # 6. compose + email (milestone 8)


if __name__ == "__main__":
    run()
