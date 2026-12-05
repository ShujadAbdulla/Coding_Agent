# Coding_Agent — Project Management Case Study

**Project owner:** Shujad Abdulla  
**Repository:** https://github.com/ShujadAbdulla/Coding_Agent  
**Project type:** Personal AI product development project  
**Delivery approach:** Agile-inspired, incremental delivery (proposed plan; sprint history is not claimed)  
**Status:** Working prototype with a documented delivery and improvement plan

## 1. Executive summary

Coding_Agent is a Python voice-enabled coding assistant. Users can submit typed or spoken requests to a Gemini-powered agent. LangGraph orchestrates the agent and its tools, including workspace file operations, shell execution and optional web search. The application includes approval prompts for sensitive tool calls, a read-only mode, SQLite-backed chat sessions, configurable settings and editable notes.

The product goal is to make common developer workflows easier while keeping consequential tool actions visible and controlled.

## 2. Problem statement and product objective

**Problem:** Developers often switch between an editor, terminal, search tools and documentation while performing routine coding tasks. A conversational assistant can reduce this friction, but file and terminal access introduce operational risks.

**Objective:** Deliver a local coding assistant that accepts natural-language and voice requests, uses a controlled set of workspace tools, preserves conversation context and gives users control over sensitive actions.

## 3. Product scope

### Implemented capabilities (documented in the repository README)

- Typed and spoken requests, with transcript review, edit and cancel before submission.
- Gemini responses streamed to the application.
- Optional local text-to-speech using pyttsx3.
- Workspace file reading, searching, writing and editing.
- Shell tool execution and optional Tavily web search.
- Approval prompts before sensitive tool calls.
- Read-only mode that disables file writes, edits, shell commands and memory writes.
- SQLite-backed chat session saving and restoration.
- Configurable microphone, recording duration, gain, TTS and read-only settings.
- Notes management through MEMORY.md.

### Planned enhancements (not represented as implemented)

- Full codebase intelligence and RAG-based project memory.
- AI debugging agent and automated testing.
- Git/GitHub integration.
- Multi-agent architecture and autonomous coding mode.
- Stronger security isolation/sandboxing.
- Desktop application packaging for Windows.
- Expanded voice interaction.

## 4. Stakeholders and responsibilities

This is currently a personal project. The project owner is responsible for product decisions, implementation, testing, documentation and release decisions. Future contributors and end users are prospective stakeholders, not a currently staffed cross-functional team.

| Stakeholder | Interest / responsibility |
|---|---|
| Project owner | Scope, prioritisation, implementation, risk and release decisions |
| Developer / end user | Usability, workflow fit and feedback |
| External service providers | Availability and behaviour of Gemini, AssemblyAI and optional Tavily services |

## 5. Delivery approach

Use an Agile-inspired workflow with a prioritised product backlog, small deliverables, acceptance criteria, testing and review. Two-week iterations are a proposed planning cadence, not a claim about historical sprint execution.

### Proposed delivery phases

| Phase | Focus | Exit criteria |
|---|---|---|
| 1. Core agent | Gemini integration and LangGraph orchestration | A typed request reaches the agent and a response is returned |
| 2. Workspace tools | File operations and shell tool | Tool actions work within the intended workspace and errors are handled |
| 3. Voice and persistence | Speech transcription, TTS and SQLite sessions | Voice transcript can be reviewed; sessions can be restored |
| 4. Safety and quality | Approval flow, read-only mode and validation | Restricted actions are blocked or gated as specified; key flows are tested |
| 5. Product hardening | Tests, Git integration, sandbox research and desktop packaging | Release criteria are agreed and verified before distribution |

## 6. Backlog structure

Organise work into epics:

1. Agent orchestration
2. Workspace and developer tools
3. Voice experience
4. Session and memory management
5. Safety and permissions
6. Quality engineering
7. Productisation and desktop release

Each issue should contain a user story or task, priority, acceptance criteria, dependencies and a definition of done. Story points should be estimated only after the work is understood.

## 7. Sample user stories and acceptance criteria

### US-01 — Submit a coding request
As a developer, I want to submit a natural-language request so that I can ask the assistant for help without manually invoking each tool.

**Acceptance criteria**
- The user can submit a typed request.
- The request is sent to the configured model.
- The response is displayed to the user.
- Model or network errors are surfaced clearly.

### US-02 — Review a voice transcript
As a developer, I want to review, edit or cancel a voice transcript before submission so that transcription errors do not trigger unintended actions.

**Acceptance criteria**
- The application records and transcribes a voice request.
- The transcript is shown before it is sent to the agent.
- The user can send, edit or cancel it.

### US-03 — Control sensitive tool execution
As a user, I want sensitive tool calls to require approval so that I remain in control of consequential actions.

**Acceptance criteria**
- Sensitive tool calls request approval before execution.
- The user can reject an approval request.
- Read-only mode blocks the documented write, edit, shell and memory-write operations.
- The application communicates the outcome of the action.

### US-04 — Restore a saved session
As a user, I want to resume a saved conversation so that I can continue work after restarting the application.

**Acceptance criteria**
- Existing sessions can be listed.
- A selected session can be loaded.
- Stored messages are restored in the correct order.
- Missing or invalid session identifiers produce a useful error.

## 8. Risk register

| Risk | Likelihood / impact | Mitigation and monitoring |
|---|---|---|
| Incorrect model-generated action | Medium / High | Approval gates, validation and clear user feedback |
| Accidental file modification | Medium / High | Workspace restrictions, read-only mode and backup/testing practices |
| Shell command causes unintended effects | Medium / High | Approval, command restrictions and test environment |
| External API outage or rate limit | Medium / Medium | Error handling, user-visible status and retry policy |
| Voice transcription error | Medium / Medium | Transcript review, edit and cancel before submission |
| Session database corruption | Low / High | Backup strategy and session recovery tests |
| Secrets exposed in repository | Low / High | Environment variables, secret scanning and key rotation procedure |

Likelihood ratings are initial qualitative assessments and should be revised as evidence is collected.

## 9. Quality and release strategy

Test the main user journeys: typed request, voice request review, file search, file write/edit, shell execution approval, read-only restrictions, session save/load and service failure handling.

**Definition of Done**
- Scope and acceptance criteria are documented.
- Implementation is complete.
- Relevant tests pass.
- Security-sensitive behaviour is reviewed.
- Known defects and limitations are recorded.
- README and setup instructions are updated.
- Changes are committed and reviewed before release.

## 10. Delivery metrics to collect

Do not publish performance figures until actual project data exists.

| Metric | Definition |
|---|---|
| Throughput | Number of issues completed in an iteration |
| Cycle time | Time from work starting to completion |
| Sprint goal success | Whether the agreed iteration goal was met |
| Defect count | Defects found by severity and release |
| Test pass rate | Passed tests divided by executed tests |
| Escaped defects | Defects discovered after release |
| Scope change | Added or removed work after iteration planning |

For a solo project, use these metrics to demonstrate disciplined planning and delivery, not team-management experience.

## 11. Retrospective template

At the end of each iteration, record:
- What went well?
- What created delays or rework?
- What did users or tests reveal?
- What should change in the next iteration?
- Which improvement action will be tracked, by whom and by when?

## 12. Portfolio and interview positioning

This case study demonstrates practical exposure to product scoping, backlog management, user stories, acceptance criteria, prioritisation, technical risk analysis, quality planning and incremental delivery.

It is a personal project led by one owner. It should not be described as managing a multi-person Scrum team or as evidence of completed Scrum ceremonies unless those activities actually occurred.

**Repository:** https://github.com/ShujadAbdulla/Coding_Agent
