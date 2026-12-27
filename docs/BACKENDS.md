# Storage backends

`SQLiteMemory` is the only backend that ships. `MemoryBackend` in `store.py` describes what another one must offer: `add`, `search`, `delete` and `export`.

## What a backend must do

- **Keep namespaces apart.** Every call names one namespace. It must never read, change or reveal a record in another, and names are case-sensitive.
- **Return only live records.** An expired record must not appear in `search` or `export`.
- **Save all or nothing.** When `add` returns, the record is saved. If it raises, nothing was saved.
- **Search predictably.** The best match comes first, equal scores have a fixed order, and at most `limit` records are returned. No match is an empty result, not an error.
- **Report a delete honestly.** `True` only if that record existed in that namespace.
- **Fail with an error.** An unavailable backend must raise, and never return an empty result. Error text must not hold record text or keys.

## How `SQLiteMemory` fails

| Situation | What happens |
| --- | --- |
| Invalid text, name, limit or lifetime | `ValueError`, nothing saved |
| Namespace is full | `ValueError`, nothing saved, also when several writers compete |
| Another program holds the file for more than five seconds | `sqlite3.OperationalError`. Try again later |
| File is damaged or not a database | `sqlite3.DatabaseError`. The file is not changed or repaired |
| File has another schema or version | `ValueError`, the file is not changed |
| Folder does not exist | `ValueError`, the folder is not created |
| Program or computer stops during a write | The unfinished write is undone the next time the store is opened |

The command line prints one fixed message and returns 2 for all of these.

Several processes on one computer can use the same store. Do not put it on a network drive, where file locking is often unreliable.

The optional [Letta import](LETTA-BLOCK.md) is not a backend. If its server is down, slow or sends something invalid, it raises `ValueError` and does not create or change the local store.

## How well search works

`python examples/evaluate_retrieval.py` asks 19 questions about 12 invented notes:

| Kind of question | Right note first |
| --- | --- |
| Uses the same words as the note | 8 of 8 |
| Uses another form of the word, such as "telescopes" for "telescope" | 0 of 4 |
| Uses other words, such as "boat" for "ferry" | 0 of 4 |
| No note answers it, so nothing should be found | 2 of 3 |

The search compares whole words, not meanings. Common words count too: "the price of silver" finds a note because both contain "the". So a match is not proof that a note is relevant.

The script also times searches with 100 and 1,000 records. Every search reads the whole namespace, so the time grows with its size. The times depend on the computer, and the set is too small to predict quality on real memories.
