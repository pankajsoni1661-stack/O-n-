# BriefReady: AI engine

Turns an informal client request into an evidence-backed, developer-ready project brief.
Core rule: **no assumption is presented as a confirmed client requirement.**

## What it does
One LLM call extracts requirements, ambiguities, contradictions, risks, questions and proposed
acceptance criteria. Deterministic Python then:
- verifies every quoted piece of evidence against the original request (exact match first, then
  normalised match mapped back to real character offsets) and demotes unsupported requirements to
  `unverified_requirements`;
- fixes ids, removes duplicates, drops dangling references;
- adds vague wording the LLM missed (vocabulary scan), guarantees every ambiguity, contradiction and
  high-priority gap has a clarification question, merges near-duplicate questions, and propagates priorities;
- assembles the project brief from verified content only.

Evidence verification only proves the quoted text exists in the request. It does not prove the
interpretation is correct. Priorities are reasoned, qualitative levels, not probabilities.

## Setup (Windows, Python 3.11)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then edit .env
python -m backend.config    # prints the active configuration
```
`.env`: `LLM_PROVIDER=mock` needs no key. For Gemini set `LLM_PROVIDER=gemini`, `GEMINI_API_KEY`,
and `GEMINI_MODEL` (copy a current model ID from https://aistudio.google.com/). For Groq set `LLM_PROVIDER=groq`, `GROQ_API_KEY` and `GROQ_MODEL`. Never commit `.env`.
Free-tier prompts may be used by the provider to improve its products: do not send real client data.

## Integration contract (for the FastAPI developer)
```python
from backend import analyze_request, BriefReadyError, InvalidRequestError, LLMProviderError, LLMOutputError, ConfigError

result: dict = analyze_request(project_request: str)
```
- **Input:** one string, 10 to 20,000 characters (configurable).
- **Output:** a JSON-serialisable dict. Call takes several seconds and blocks: use a plain `def` endpoint
  or a thread pool. See `examples/fastapi_example.py`.
- **Errors** (all but ConfigError subclass `BriefReadyError`):

| Exception | Meaning | Suggested HTTP |
|---|---|---|
| `InvalidRequestError` | empty, too short/long, no letters | 422 |
| `LLMProviderError` | API failure, auth, quota, timeout | 502 |
| `LLMOutputError` | model output unusable even after one repair call | 502 |
| `ConfigError` | missing key/model or bad .env | 500 |

### Output keys
| Key | Content |
|---|---|
| `original_request` | the cleaned request text. **All evidence offsets refer to this string**; highlight on this, not on your own copy |
| `project_overview` | 1 to 2 sentence summary |
| `confirmed_requirements` | explicitly stated, evidence verified |
| `unclear_requirements` | stated but vague, evidence verified (`clarification_needed`) |
| `unverified_requirements` | LLM items whose evidence was NOT found. Show as "unverified" or hide; never as confirmed |
| `missing_information` | gaps (never requirements), with `priority` and `priority_reason` |
| `ambiguities` | vague phrases with `why_ambiguous`, `info_needed`, `suggested_question` |
| `contradictions` | `certainty` = `definite` or `potential`, with verified quotes |
| `risks`, `clarification_questions` | sorted HIGH to LOW; `related_ids` point to items above |
| `acceptance_criteria` | `basis` (`confirmed`/`proposed`) and `approval_status` (`supported_by_request`/`needs_client_approval`) |
| `project_brief` | 11-section editable brief; items have `text`, source ids and `status` |
| `validation` | evidence validity rate, unsupported rate, duplicates removed, `warnings` |
| `metadata` | provider, model, `mock` flag |

Requirement/ambiguity/contradiction items carry `evidence_valid`, `evidence_match` (`exact`/`normalized`/`none`),
`evidence_start`, `evidence_end` and `flags` (for example `detected_by_lexicon`, `auto_generated_from_ambiguity`:
show these for human review). Ids: R requirements, M missing, A ambiguities, C contradictions, K risks,
Q questions, AC criteria. Ids can have gaps after merging but are stable and always valid references.
The brief has no separate deadline/budget/stakeholder sections: such confirmed items appear under
`technical_constraints` (prefixed `Deadline:`/`Budget:`) or `dependencies` (prefixed `Responsibility:` etc.).

## Run, test, evaluate
```powershell
python examples/run_demo.py "your request"        # readable output (add --json for raw)
python -m pytest -v                                # tests (no API calls)
python -m evaluation.run_eval --delay 6            # real evaluation on examples/sample_requests.json
```
The evaluation writes `evaluation/results/report_<provider>_<model>.md` with aggregate metrics, a
per-case table and a manual review sheet. The labelled set is small and the labels are a draft:
treat the numbers as indicative. Reports from `LLM_PROVIDER=mock` are meaningless.

## Layout
- `backend/ai_engine.py`: pipeline and public functions
- `backend/prompts.py`: all prompt text
- `backend/llm_client.py`: provider interface (mock, Groq, Gemini); add providers here only
- `backend/schemas.py`: Pydantic models
- `backend/validator.py`: input checks, evidence verification, integrity checks
- `backend/analyzer.py`: vocabulary scan, unclear/question coverage
- `backend/risk_analyzer.py`: contradiction risks, question merging, priority propagation
- `backend/brief_generator.py`: project brief assembly
- `evaluation/`: metrics and runner; `examples/`: demos and labelled requests; `tests/`: pytest suite

## Known limitations
- The vocabulary scan is keyword based and can false-positive (for example on negations); such items
  are flagged `detected_by_lexicon`.
- Semantically duplicate questions phrased very differently may survive merging.
- One LLM call: very long or very contradictory requests may exceed output limits (handled by a repair call, not guaranteed).
