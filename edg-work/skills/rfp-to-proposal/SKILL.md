---
name: rfp-to-proposal
description: "Answer an RFP, RFI or SOW for Easy Data Group: read the tender, build the compliance matrix (every requirement with an id, its RFP section and our answer), list the clarification questions, size the team and effort per period, write the technical proposal in the EDG brand (Word + PDF, English and Arabic when asked), then have it reviewed by the proposal-reviewer agent before submission. This skill should be used when a client sends an RFP, RFI, tender, SOW, bill of quantities or request for proposal, or asks for a technical proposal, offer, response or quotation document. Triggers include: وصلنا RFP, جهز البروبوزال, رد على المناقصة, اعمل عرض فني, technical proposal, respond to this RFP, RFI response, tender response, write the proposal."
---

# RFP to proposal

The answer is judged against the client's own document, line by line. Everything in the proposal must trace to a requirement, and every requirement must have an answer. Paths below are relative to this skill's folder; the pack's shared tools are in `../../shared`.

## 1. Intake (first hour)
1. Make a work folder for the bid: `<Client>/RFP/` (the tender files as received, never edited), `<Client>/work/` (matrix, specs, drafts), `<Client>/final/` (what is submitted).
2. Read the whole RFP once, including annexes and the bill of quantities. Note: submission deadline, clarification deadline, format rules (page limits, language, separate technical and commercial envelopes), evaluation criteria and weights, mandatory forms.
3. Write a one-page bid summary in `work/bid_summary.md`: client, need, deadlines, evaluation, what we would build, team we can field, go / no-go risks. Show it to the bid owner before writing anything long.

## 2. Compliance matrix
```bash
python scripts/rfp_requirements.py "RFP/<file>.pdf" "RFP/<annex>.docx" --out work/compliance_matrix.xlsx
```
- It pulls every sentence with requirement language (shall, must, required, should, submit, the agency/vendor ...) with its RFP section and page, typed Mandatory / Desirable / Submission / Info, ids R001...
- Then by hand: merge duplicates, split compound sentences, add requirements hidden in tables and BoQ lines, and fill *Proposal section*, *Response* (Comply / Partially comply / Not comply / Clarification needed) and *How EDG answers it*.
- Every Mandatory row needs a proposal section before the draft goes to review. "Partially" and "Not comply" need a one-line reason the client can accept.

## 3. Clarification questions
Anything ambiguous, contradictory or missing (budget, data access, integrations, who owns what, acceptance rules) becomes a question with the RFP reference, sent before the clarification deadline. Keep the list in the matrix (*Notes / clarification question*). Never guess silently: state the assumption in section 11 of the proposal if no answer comes.

## 4. Solution, team and effort
- Design only what we can deliver with people we can name. Use the platform we really use (UnifyApps, Power Platform, custom) and say why.
- Effort: person-days per deliverable per role, then per period (month, 30-day block, phase). Any role above 100% in any period is a red flag: change the plan, the team or the timeline before writing.
- Calendar: count business days on the client's week and plan holidays and Ramadan (`references/ksa-calendar.md`). Include review and correction windows the RFP sets.
- Commercials: the proposal's totals must reconcile with the priced BoQ, line by line. Never commit to numeric outcome targets the client's own dependencies decide; write them as "proposed targets, confirmed after baseline".

## 5. Write the proposal
1. Copy `templates/proposal_template_en.json` to `work/spec_proposal_en.json`. Its sections follow our past proposals: Executive summary, Understanding, Today vs future, Solution and architecture, Functional scope, Integrations, NFRs, Delivery and timeline, Team and governance, References, Assumptions / dependencies / exclusions / risks / subcontractors and licensing, Commercial basis, Appendix A compliance matrix, Appendix B calendar, Revision history. Reorder to match the RFP's own response schedule when it prescribes one: evaluators look for their own headings.
2. Writing rules:
   - Lead with the client's outcome, then how. Short sentences, tables for anything with more than two attributes.
   - Use the RFP's terms and section numbers ("as SOW 9 requires").
   - Real names for the team, real references we are allowed to name, real measured results. Empty or invented is worse than missing.
   - Every number appears once at its source and is referred to elsewhere; the same deliverable must have the same quantity and date in every section.
   - No other client's name, no competitor or vendor names that the client did not mention, no internal notes.
3. Arabic version when the RFP asks: same sections and tables, `lang: "ar"`, numbers and names checked against the English.
4. Build:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File "../../shared/scripts/build_doc.ps1" -Specs "work/spec_proposal_en.json" -OutDir "work/draft" -AllowFillIns
   ```
   (`-AllowFillIns` only for drafts. The final build refuses any `[[fill-in]]`.)

## 6. Review, then submit
1. Run the **proposal-reviewer** agent on the draft .docx with the RFP and the matrix. It returns a copy with Word comments tagged [BLOCKER] [FEASIBILITY] [FIX] [TECH] [GAP] [DECISION] and a summary.
2. Fix every BLOCKER, answer every DECISION with the bid owner, then build the final without `-AllowFillIns` into `final/`.
3. Submission checklist: all mandatory forms signed; technical and commercial separated if required; file names as the RFP asks; PDF opens and is searchable; page limit met; leak check clean (the build runs it); sent before the deadline with proof of submission.
4. Keep the matrix and the final specs: the next bid starts from them.
