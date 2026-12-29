# skills

Collections of agent skills and tools to try, published with GitHub Pages. Not all entries have been used or reviewed by us.

- [Motion & content creation](https://vanipy.com/skills/motion/): motion-design agent skills (including blender-strata, a ten-stage gated Blender MCP skill set), animation/3D libraries, and the video production pipeline (audio, beat sync, subtitles, export).
- [2D anime video with AI](https://vanipy.com/skills/anime/): agent skills, models and tools for anime production, from character sheets to finished episodes.
- [Long-form movie generation with AI](https://vanipy.com/skills/movie/): StateWeaver and alternatives (ViMax, OpenStory, Take One, film-production-skills, MovieAgent, HoloCine) for multi-scene films with consistent characters, Bloodshot for the route that writes the film as code instead, plus two unrelated projects both named ffmpeg-skill (kajisho5's toolkit and muhammaddadu's markdown skill) for editing, finishing and ffmpeg pipelines.
- [Using the Buffett toolkit](https://vanipy.com/skills/buffett/): how to use hft.md's free collection of Warren Buffett's letters as AI tools (a master prompt, 12 more prompts, 9 skills, 11 agents, 48 letters, 32 meetings, 14 writings), which of the 127 to reach for and when, and the steps to paste and use the master prompt.
- [Text to speech](https://vanipy.com/skills/voice/): Piper for offline and on-device speech (Indonesian included), the open models that sound more alive than a read-aloud voice (Kokoro, XTTS-v2, F5-TTS, Chatterbox, Orpheus, IndexTTS), and the hosted voices with the widest language lists. Each entry says whether it runs offline, whether it speaks Indonesian, and what it costs.
- [Design principles an agent can read](https://vanipy.com/skills/design-principles/): the durable decision documents a coding agent reads before it chooses, from pstack's 24 named principle rules to architecture decision records, a spec-kit constitution, Kiro steering and AGENTS.md, plus what is still only a name.
- [Project goals an agent can measure against](https://vanipy.com/skills/project-goals/): how success gets written down for an agent, from Spec Kit's mandatory measurable outcomes and Kiro's requirements/design/tasks to AWS's AI-DLC, a check the agent can run, and the eval harnesses that score it.
- [Empirical research loops, and what autoresearch is](https://vanipy.com/skills/empirical-research/): what the name actually points at (Karpathy's five-minute training loop, the skill that ports it, a paper pipeline, a hosted product), plus the research agents and benchmarks already running around it.

Each entry links to its official source; entries are re-checked by Instinct (an AI assistant) when the page changes.

## Notes: what is worth borrowing

- **A validator per stage that freezes the earlier ones** (from blender-strata's `stage_gate_audit.py`). Each stage ends by running a check on what it just built, and the stages before it become read-only invariants, so a later step cannot quietly undo an earlier one. Our stale-gallery check and the dirty-diff check on generated pages are the same idea with one stage instead of ten: the check runs on the artifact and refuses the next step when it drifted. Worth using whenever a job has more than one stage that could undo the last.

---

## Roadmap

One line per open item, and the line points at the issue that carries it.

- [#5 One stylesheet for the four collection pages](https://github.com/irvan-putra/skills/issues/5)

Built with AI assistance (Instinct and others). Not everything has been reviewed by Irvan.
