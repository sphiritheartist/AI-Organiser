"""Filter saved notes by text and project."""


def search_notes(notes, query="", project=None):
    terms = query.casefold().split()
    return [
        note for note in notes
        if (project is None or (note["project"] or "General") == project)
        and all(term in " ".join(str(note.get(field) or "") for field in ("body", "summary", "project")).casefold()
                for term in terms)
    ]
