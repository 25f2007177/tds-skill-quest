from flask import Flask, request, jsonify, send_file
import sqlite3
import re
from pathlib import Path

app = Flask(__name__)
DB = Path(__file__).parent / "transcripts.db"

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "to", "of",
    "in", "on", "for", "and", "or", "how", "where", "do", "they",
    "show", "me", "about", "what", "at", "with"
}

@app.get("/")
def home():
    return jsonify({
        "service": "TDS Transcript Search",
        "status": "running",
        "endpoints": ["/health", "/search?q=deploy+Google+Cloud"]
    })

@app.get("/health")
def health():
    return jsonify({"status": "ok", "database_exists": DB.exists()})

@app.get("/skill.md")
def skill():
    return send_file("SKILL.md", mimetype="text/markdown")

@app.get("/search")
def search():
    question = request.args.get("q", "").strip()
    try:
        limit = max(1, min(int(request.args.get("limit", 5)), 5))
    except ValueError:
        limit = 5

    words = list(dict.fromkeys(
        w for w in re.findall(r"[a-zA-Z0-9]+", question.lower())
        if len(w) > 1 and w not in STOPWORDS
    ))

    if not words:
        return jsonify({"question": question, "count": 0, "results": []})

    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    # First try strict AND matching: every search word must be present.
    strict_query = " AND ".join('"' + w + '"' for w in words)

    rows = conn.execute("""
        SELECT c.video_id, c.title, c.start_sec, c.text,
               bm25(chunks_fts) AS score
        FROM chunks_fts
        JOIN chunks c ON c.rowid = chunks_fts.rowid
        WHERE chunks_fts MATCH ?
        ORDER BY score
        LIMIT ?
    """, (strict_query, limit)).fetchall()

    mode = "all_terms"

    # If strict matching finds nothing, use OR but rank by term coverage.
    if not rows:
        mode = "partial_terms"
        rows = conn.execute("""
            SELECT c.video_id, c.title, c.start_sec, c.text,
                   bm25(chunks_fts) AS score
            FROM chunks_fts
            JOIN chunks c ON c.rowid = chunks_fts.rowid
            WHERE chunks_fts MATCH ?
            ORDER BY
                (
                    """ + " + ".join(
                        "CASE WHEN instr(lower(c.text), ?) > 0 THEN 1 ELSE 0 END"
                        for _ in words
                    ) + """
                ) DESC,
                score
            LIMIT ?
        """, (" OR ".join('"' + w + '"' for w in words),
              *words, limit)).fetchall()

    conn.close()

    results = []
    for row in rows:
        sec = row["start_sec"]
        results.append({
            "title": row["title"],
            "video_id": row["video_id"],
            "timestamp_seconds": sec,
            "text": row["text"][:1000],
            "youtube_url": (
                f"https://www.youtube.com/watch?v={row['video_id']}&t={sec}s"
            )
        })

    return jsonify({
        "question": question,
        "search_mode": mode,
        "count": len(results),
        "results": results
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
