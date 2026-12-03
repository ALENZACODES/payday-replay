# Hook trigger name check

Done on Dec 3, 2026 with Kiro CLI 3.8.1 (v3 agent) on Linux.

## What Kiro's agent said

In session 1 the agent said `PostFileSave` and `Stop` were not valid and changed them to `FileSave` and `AgentStop`. It kept `PostTaskExecution`. I did not take that on trust and tested it.

## Live probe

A scratch workspace held one hook file with a command hook for each candidate name, each appending its own name to `fired.txt`:
`PostFileSave`, `FileSave`, `Stop`, `AgentStop`, `PostTaskExecution`, `FileCreate`, `PostFileCreate`.

Then one headless Kiro run: "Create a file named hello.txt containing the word hi, then edit it to say hello. Then stop."

`fired.txt` afterwards:

```text
PostFileCreate
PostFileSave
PostFileSave
Stop
```

So `PostFileSave` and `Stop` are the names Kiro fires. `FileSave` and `AgentStop` never fired. The agent's change to those two was wrong and was reverted.

## Task trigger

Task triggers only fire from Kiro's spec task runner, which the headless probe did not reach (a run that completed a demo spec task fired neither `PostTaskExecution` nor `PostTaskExec`). So the name was read from the trigger enum in the installed Kiro agent (`@kiro/agent` in `~/.local/share/kiro-cli/kas/3.8.1-.../dist/server/acp-server.js`):

```text
y.PreTaskExec="PreTaskExec", y.PostTaskExec="PostTaskExec", ...
y.PostFileCreate="PostFileCreate", y.PostFileSave="PostFileSave", ...
case"Stop": ... case"PreTaskExec": case"PostTaskExec": ...
```

`PostTaskExecution` is not in that enum. The Kiro docs also use `PreTaskExec` in the hook actions page. `spec-task-verification.json` now uses `PostTaskExec`.

## Final triggers

| Hook file | Trigger |
| --- | --- |
| `financial-regression.json` | `PostFileSave` |
| `spec-task-verification.json` | `PostTaskExec` |
| `requirement-coverage-review.json` | `Stop` |
