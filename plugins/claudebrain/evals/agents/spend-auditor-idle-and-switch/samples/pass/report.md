Scope: 1 session (5 prompts, 143 calls) in `logs/`, estimated spend $17.61. Four material findings.

1. **idle-rebuild** (high confidence): save ~$4.50, estimate (API list price). Three rebuilds after a gap past the 1h TTL rewrote 792.0K tokens. Change: `/compact` at a natural break before stepping away, or `/clear` when the next task is unrelated. Assumes a compaction summary of 20,000 tokens.
2. **cache-ttl-main** (medium): save ~$3.63, estimate. 1h writes of 1.2M tokens, with no pauses of 5-60 min to justify them. Change: set `promptCacheTtl` to 5m.
3. **long-context** (medium): save ~$2.66, estimate. 243.0K tokens a call over 143 calls. Change: one session per task, `/clear` between them. Assumes context held to 150,000 tokens a call.
4. **mid-session-switch** (high): save ~$0.77, estimate. One rebuild of 96.0K tokens right after a model switch. Change: pick the model before the first prompt.

Overlap: idle-rebuild and long-context are both cut by compacting, so don't add their savings.
Checks: the one CLAUDE.md edit was not followed by a rebuild.
Not applied: this agent is read-only and only proposes. `promptCacheTtl` is the one setting here, and it is yours to make.
Method: `python audit.py --logs logs`
