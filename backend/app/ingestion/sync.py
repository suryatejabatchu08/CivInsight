"""Developer 1 owns incremental ingestion.

Compare normalized content hashes, then maintain Qdrant points and SQLite sync
metadata. The scaffold only reads the bundled export and never runs sync.
"""
