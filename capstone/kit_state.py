"""
kit_state.py - a journal that makes an agent restart-safe (Session 12, Lab 1 applied).

The four moves from job.py:
  1. decide which tools must run only ONCE per job (book_item: it spends money)
  2. BEFORE running one, look in the journal; if this exact call (tool + args) is there,
     return the saved result and do NOT run it again
  3. run the tool
  4. RIGHT AFTER it succeeded, write call + result to the journal. Never journal a failure.
When the whole goal finishes, clear the journal: the next run is a new job.
"""
import json
import os


class Journal:
    def __init__(self, path):
        self.path = path

    def _load(self):
        try:
            return json.load(open(self.path)) if os.path.exists(self.path) else {}
        except ValueError:
            return {}

    @staticmethod
    def key(name, args):
        return name + ":" + json.dumps(args, sort_keys=True)

    def done(self, name, args):
        """The saved result if this exact call already succeeded in this job, else None."""
        return self._load().get(self.key(name, args))

    def record(self, name, args, result):
        if str(result).startswith("error"):
            return                                       # a failed call is not "done"
        rows = self._load()
        rows[self.key(name, args)] = result
        tmp = self.path + ".tmp"
        json.dump(rows, open(tmp, "w"), indent=2)
        os.replace(tmp, self.path)                       # atomic: a crash never leaves half a file

    def clear(self):
        if os.path.exists(self.path):
            os.remove(self.path)
