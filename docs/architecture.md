# Architecture and protocol

```mermaid
flowchart TD
 UI[React renderer] -->|sandboxed preload| Main[Electron main and scheduler]
 Main -->|private JSON pipes| Engine[Python worker]
 Engine --> SQL[SQLite]
 Engine --> Adapter[Win32 and Explorer COM]
 Browser[Chrome and Edge] -->|authenticated feed| Engine
 Editor[VS Code] -->|authenticated feed| Engine
 Export[Manual JSON export] --> CLI[Optional encryption CLI]
 CLI -->|explicit upload| S3[Cognito and S3]
```

Electron owns shortcuts, single-instance locking, startup and tray. The renderer is sandboxed with context isolation and no Node access. New windows, navigation and permission requests are denied. The main process checks the sending frame and action list. It passes requests in FIFO order to a single Python worker, avoiding a public restore endpoint. Only the companion feed listens on loopback. Keep future OS-specific changes behind capture and restore in engine/windows.py.

## Storage

```mermaid
erDiagram
 SNAPSHOTS ||--|{ ITEMS : contains
 OBJECTS ||--o{ ITEMS : referenced
 SNAPSHOTS {
   int id PK
   real ts
   text name
   int fav
   int profile
 }
 ITEMS {
   int snapshot FK
   int n
   text hash FK
 }
 OBJECTS {
   text hash PK
   text body
 }
 SETTINGS {
   text k PK
   text v
 }
 SESSIONS {
   int id PK
   real started
   real ended
 }
 RESULTS {
   real ts
   text app
   text detail
   real seconds
 }
```

The initial Alembic revision 001 is applied programmatically by Store. Unknown versions fail closed. SQLAlchemy transactions cover snapshot insertion and deletion. Stable JSON items share SHA-256 keys. Unreferenced objects are removed during cleanup. Profiles use the same snapshot structure and remain independent of source deletion. Preferences and local search history are JSON settings. Sessions and item results are independent event records. This schema assumes one Windows account per data directory. No remote user table or persistent embedding index is required for this version.

## API

One UTF-8 JSON object per line on private stdio. Example request and response follow.

```json
{"op":"read","data":{"id":1}}
{"value":[]}
```

Exceptions return an error string. No request IDs are used. The Electron bridge exposes call and a listener for action events. No free-form shell invocation is available.

| Operation | Input and effect |
|---|---|
| state, live | Dashboard metadata or transient visible items |
| save | Main selects manual or scheduled mode and refreshes UI |
| read, fav, delete | Numeric id. Delete -1 erases all history after UI confirmation |
| name, profile | id and name. Profile also takes zero-based selection indices |
| restore | id, index and first boolean. Resets matching set on first. Returns per-item outcome |
| search | q with empty string to clear history |
| config | Partial preferences with matching types |
| dismiss, key | Acknowledge interruption or show enabled pairing key |
| export | Native file picker writes new JSON file only |
| exit | Main-only clean shutdown |

POST http://127.0.0.1:47631/feed takes Authorization Bearer pairing-key and JSON such as ["chrome",["https://example.org/"]]. Accepted sources are chrome, msedge and code. Up to 262143 bytes. Replies 204, 400, 403 or 413. The feed is write-only. Values expire after 75 seconds and exclusions are applied before database writes. The transport authenticates clients only. Do not treat local IPC as protection against an attacker with account access.
