# Public-Flip Checklist

> Everything that must be settled before this repo goes public.
> Source: issue #2 (2026-06-10 ecosystem diagnosis) + the standing validation gate.
> Status legend: ✅ done · ⏳ pending · ❌ blocking (must be green before the flip)
> **Honesty note:** the repo was flipped public *before* this checklist was fully green; the green statuses below were back-filled after the fact (2026-06-12).

| # | Item | Status | Notes |
|---|------|--------|-------|
| 1 | GitHub repo description filled | ✅ done | Filled 2026-06-12. |
| 2 | (D2) Five-element goal format points to its canonical definition | ✅ done | README `## Ecosystem` section (PR #1, merged 2026-06-10) names goal-workflow-designer's `goal` skill as the format owner. |
| 3 | (B2) Governance hook for executor models | ⏳ pending | Add a one-line slot to the goal-file template + 4 adapters: "before structural changes, check the host project's governance gates (CI guard / architecture gate skill)". Lets goal execution compose with claude-skills-governance-meta instead of silently bypassing it. |
| 4 | Real-usage validation gate | ✅ done | Validated end-to-end on the MathBattle pipeline run + 12-section external audit, 2026-06-11~12. |
| 5 | Git history secret scan | ✅ done | Regex-based full-history scan across all 6 repos 2026-06-12, zero hits (pattern classes: GitHub/AWS/OpenAI/Anthropic/Google tokens, private keys, JWT, credentialed connection strings); entropy-based gitleaks pass still recommended. |
| 6 | LICENSE / README (EN + zh-TW) / CHANGELOG / CONTRIBUTING present | ✅ done | Already in the repo. |
| 7 | English-native SKILL.md files | ⏳ pending | Roadmap item, not blocking — README "Language note" already sets expectations. |
| 8 | **Private-identifier scan before每次 publish**（not just before the flip） | ⏳ pending | 🔴 **Item 5 structurally cannot catch this.** Item 5 scans for *credential shapes* (tokens, keys, JWTs, connection strings). A private **identifier** — an internal project codename, a private vault's repo name, a path inside a private knowledge base — matches none of those regex classes, so it passes item 5 and still ships. <br>**Evidence it already happened:** `DESIGN-NOTES.md:137-138` carries a private vault name and a private-repo file path, and has been public since the flip. **Evidence it nearly happened again:** 2026-08-23, a 36-line addition to `skills/audit-existing-project/SKILL.md` named a target project plus a private vault and its private checklist filename — caught in review *before* push, by a person happening to think of it, **not by any check**. ADR-003's own 公私分離 rule (`公開定機制+ruleset，私有放 allowlist/綁定`) had been stated for two months at that point. <br>**Mechanism (keeps 公私分離 intact):** this repo owns the *rule* and the *classes*; the actual name list must live on the operator's private side (`house-profile` / a local `.reuse/` config) — **a list of private names is itself private, so it can never be committed here**. Absent that list the check degrades to ⬜ (`not run — NOT the same as "clean"`), same discipline as the scanner's route section. <br>**Classes to scan for:** internal project codenames · private repo / vault names · paths rooted in a private knowledge base · client names · directory names that only exist on the operator's machine. |

## How to use

- Work the ❌ rows first; flip to public only when no ❌ remains.
- When an item completes, change its status and append the commit / PR link in Notes.
- Topology context lives in [specmit/ECOSYSTEM.md](https://github.com/dragon375014/specmit/blob/main/ECOSYSTEM.md).
- ⚠️ **Items 1–7 were one-shot gates for the public flip. Item 8 is a recurring gate** — it has to run before *every* publish, because the failure mode is a single new paragraph, not a repo-wide state. A checklist whose items are all one-shot will quietly stop being read once the flip is done; that is why item 8 says so in its own title.
