"""Drop near-duplicate stories using embeddings. MILESTONE 6.

Five sites will report the same final. Idea:
- embed headline + summary for each new article
- compare with articles from the last ~2 days using pgvector's cosine distance (<=>)
- if the closest one is under a threshold, mark it as a duplicate
"""

import os

from digest import db

EMBED_MODEL = os.environ["EMBED_MODEL"]


def embed_new(conn, vo) -> int:
    """Embed headline + summary for every article that has no embedding yet."""
    rows = db.unembedded(conn)

    # if there are no rows, return 0 right away (a guard clause)
    if not rows:
        return 0

    # build `texts`, the same line as in scratch/distances.py
    texts = [f"{row[1]['headline']}\n{row[1]['summary']}" for row in rows]

    vecs = vo.embed(texts, model=EMBED_MODEL, input_type="document").embeddings

    # loop over rows and vecs together, and save each vector for its article id
    # hint: `for (article_id, summary), vec in zip(rows, vecs):`

    for (article_id, summary), vec in zip(rows, vecs):
        db.save_embedding(conn, article_id, vec)

    return len(rows)

def mark_duplicates(conn, max_distance: float) -> int:
    """Check every unchecked article against earlier originals. Returns how many duplicates were found."""
    found = 0
    for article_id, embedding, published_at, fetched_at in db.undeduped(conn):
        article_time = published_at or fetched_at   # Python's version of COALESCE

        nearest = db.nearest_earlier(conn, article_id, embedding, article_time)
        if nearest is None:
            duplicate_of, distance = None, None     # nothing to compare against
        else:
            other_id, distance = nearest
            duplicate_of = other_id if distance < max_distance else None
            if duplicate_of:
                found += 1

        db.save_dedup(conn, article_id, duplicate_of, distance)
    return found