"""Filesystem watcher — incrementally updates the cache as files change."""

from __future__ import annotations

import time
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from wikictl.wiki import Wiki


class _Handler(FileSystemEventHandler):
    def __init__(self, wiki: Wiki) -> None:
        self.wiki = wiki

    def on_any_event(self, event: FileSystemEvent) -> None:
        src = getattr(event, "src_path", "")
        if not src:
            return
        path = Path(str(src))
        if path.suffix != ".md":
            return
        try:
            path.relative_to(self.wiki.wiki_dir)
        except ValueError:
            return
        try:
            self.wiki.graph.update_page(path)
            self.wiki._invalidate_search()
        except Exception as e:  # pragma: no cover
            print(f"[watch] error updating {path}: {e}")


def watch_wiki(wiki: Wiki) -> None:
    handler = _Handler(wiki)
    observer = Observer()
    observer.schedule(handler, str(wiki.wiki_subdir), recursive=True)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        observer.stop()
        observer.join()
