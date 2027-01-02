# Snuffles Studio
Short 3D films made entirely in Claude's cloud.

| Folder | Film |
|---|---|
| `emu/` | 5-second test: birds go to war |
| `milo/` | The Honest Man, about 48 seconds |
| `brick/` | Brick, about 59 seconds |

`bash studio/milo/split.sh draft` makes the voice, two small stills per shot and a rough edit on one machine.
`bash studio/milo/split.sh 6`, started on six machines, shares the full render (`studio/brick/split.sh 10` for ten). Results arrive on `claude/studio-run-*` branches.
