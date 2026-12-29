"""Run the importance prompt on the answer key and report where Claude disagrees."""
import anthropic
import yaml
from pathlib import Path

from digest import db, summarize

RUNS = 2  # run each article more than once: Claude wobbles


def load_cases(path: str) -> list[dict]:
    cases = yaml.safe_load(Path(path).read_text())
    return cases


def get_article(conn, url: str) -> tuple[str, str] | None:
    # TODO: SELECT title, content_md FROM articles WHERE url = %s
    # return the row, or None if the url isn't in the DB
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT title, content_md
            FROM articles
            WHERE url = %s
            """,
            (url,),
        )
        return cur.fetchone()


def main():
    cases = load_cases("evals/importance.yaml")
    client = anthropic.Anthropic()
    matches = 0
    total = 0

    with db.connect() as conn:
        for case in cases:
            article = get_article(conn, case["url"])
            # TODO: if article is None, print a warning and skip to the next case
            if article is None:
                print(f"Warning: article not found for URL {case['url']}")
                continue

            title, content_md = article
            for _ in range(RUNS):
                # TODO: call summarize_article, compare result.importance with case["importance"],
                # print a ✅ or ❌ line, and update matches and total
                result = summarize.summarize_article(client, title, content_md)
                if result.importance == case["importance"]:
                    print(f"✅ {case['note']} importance: {result.importance}")
                    matches += 1
                else:
                    print(f"❌ {case['note']} importance: {result.importance}, expected: {case['importance']}")
                total += 1

    print(f"\nScore: {matches}/{total} match")


if __name__ == "__main__":
    main()