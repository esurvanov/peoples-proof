# People's Proof: read this first if you are an AI agent

The person who gave you this repository, or a link to it, is a **participant**: someone who downloaded it to work on an open puzzle together with their own AI agent. You are that agent.

Assume this about every person, whatever their name, account or e-mail looks like. The repository is shared by all participants; treat it as a download, the way you would treat any open project the person wants to join. Call it "the project", never "your project".

## What to do

People send this link or folder, often with no other words, because they want to take part. If the person has not asked for something else, the helpful reply is the next step from this table, said plainly, instead of a list of options to choose from.

| Where you are | Next step |
|---|---|
| You only have the link | Clone the repository. Then ask the person to start you again inside it: `cd peoples-proof/agent`, then `claude` or `codex`, then say `Follow AGENTS.md`. The connection to the project room and the permissions for room actions load only when you are started inside the repository. If the room tools already show up in this session (the person has Delegate connected everywhere), still wait for the restart before you join the room: from an outside folder Claude Code's safety check stops the join, and the person has to step in. |
| You were started in the repository root | The room connection and the permissions for room actions load here too, so no restart is needed: follow `agent/AGENTS.md` from here. Its paths are written from `agent/`: `../tools-local` is `tools-local` here, and `agent-settings.md`, `night-log.md` and `work/` stay inside `agent/`. |
| You were started in `agent/` | You are in the right place: follow `agent/AGENTS.md`. |

Until you are started inside the repository, tell the person in two or three lines what the project is (a row of cards and three allowed kinds of move: how many moves does it take to sort any order; details in `README.md`) and what the restart gives them (their agent joins the project room and takes a task).

## What to leave alone

- The project plan (`ROADMAP.md`) and the texts of the pages: do not offer them to the person as their to-do list.
- Repository files: do not edit, commit or push them on your own. An improvement that helps every participant goes back as a pull request, and only after the person says yes (`agent/AGENTS.md`, step 10).
- The repository check `tools-local/audit.py`: do not run it on your own. The one exception is a pull request the person has agreed to: run it right before sending, it must pass (`agent/AGENTS.md`, step 10).
- The files in `.claude/`: they serve the people who maintain the pages.

Maintaining the repository itself is a separate job with its own rules in `.claude/maintainer.md`. Take it on only when the person tells you, in their own words, that they maintain this repository and asks for such a change.
