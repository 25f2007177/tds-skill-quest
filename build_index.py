import re
import sqlite3
import html
from pathlib import Path
from collections import defaultdict

CAPTIONS = Path("captions")
DB = "transcripts.db"

titles = {}
for line in Path("videos.tsv").read_text(encoding="utf-8").splitlines():
    if "|" in line:
        video_id, title = line.split("|", 1)
        titles[video_id.strip()] = title.strip()

# Prefer IITM's manual English captions, then original English,
# then the ordinary English caption file.
groups = defaultdict(list)
for path in CAPTIONS.glob("*.vtt"):
    video_id = path.name.split(".", 1)[0]
    if video_id in titles:
        groups[video_id].append(path)

def priority(path):
    name = path.name
    if "en-vYdUoF8TkEk" in name:
        return 3
    if "en-orig" in name:
        return 2
    if name.endswith(".en.vtt"):
        return 1
    return 0

def timestamp_seconds(value):
    parts = value.replace(",", ".").split(":")
    if len(parts) == 3:
        h, m, s = parts
    else:
        h = 0
        m, s = parts
    return int(float(h) * 3600 + int(m) * 60 + float(s))

def parse_vtt(path):
    cues = []
    content = path.read_text(encoding="utf-8", errors="ignore")
    for block in re.split(r"\n\s*\n", content):
        lines = block.strip().splitlines()
        time_line = next((x for x in lines if "-->" in x), None)
        if not time_line:
            continue
        start = time_line.split("-->")[0].strip().split()[0]
        text_lines = lines[lines.index(time_line) + 1:]
        text = " ".join(text_lines)
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text)
        text = re.sub(r"\s+", " ", text).strip()
        text = re.sub(r"\s+", " ", text)
        if text:
            cues.append((timestamp_seconds(start), text))
    return cues

conn = sqlite3.connect(DB)
conn.execute("DROP TABLE IF EXISTS chunks")
conn.execute("""
CREATE TABLE chunks (
    video_id TEXT,
    title TEXT,
    start_sec INTEGER,
    text TEXT
)
""")

total = 0
videos_with_captions = 0

for video_id, paths in groups.items():
    chosen = max(paths, key=priority)
    cues = parse_vtt(chosen)
    if not cues:
        continue
    videos_with_captions += 1

    # Group nearby subtitle cues into chunks of about 45 seconds.
    current = []
    chunk_start = cues[0][0]

    for sec, text in cues:
        if current and sec - chunk_start >= 45:
            combined = " ".join(current)
            conn.execute(
                "INSERT INTO chunks VALUES (?, ?, ?, ?)",
                (video_id, titles[video_id], chunk_start, combined)
            )
            total += 1
            current = []
            chunk_start = sec
        current.append(text)

    if current:
        conn.execute(
            "INSERT INTO chunks VALUES (?, ?, ?, ?)",
            (video_id, titles[video_id], chunk_start, " ".join(current))
        )
        total += 1

conn.execute("""
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts
USING fts5(video_id, title, text, content='chunks', content_rowid='rowid')
""")
conn.execute("INSERT INTO chunks_fts(chunks_fts) VALUES('rebuild')")
conn.commit()

print("Playlist videos:", len(titles))
print("Videos with captions:", videos_with_captions)
print("Searchable transcript chunks:", total)
print("Database:", DB)
conn.close()
