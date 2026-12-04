# Market Requirements Document (MRD): PolicyDesk

> Status note: No live company interviews have been run yet for this fictional-company build. Every market/user figure below is marked **[ASSUMED]** until replaced by real staff interviews; only local offline test results are marked **[MEASURED]**.

## 1. Problem & Discovery Notes
Employees waste time hunting through scattered policy folders or messaging HR, IT, and Finance for routine rules (leave, travel, passwords, vendor approvals) **[ASSUMED]**.
- **Estimated lookup delay:** Staff spend roughly **10–20 minutes** per policy question or wait **hours/days** for a support reply, and different agents sometimes give inconsistent answers **[ASSUMED]**.
- **Support burden:** Helpdesk staff repeatedly answer the same policy questions instead of handling real exceptions **[ASSUMED]**.
- **Governance gap:** Administrators lack a single audit trail showing who asked what, which policy documents changed, and how much AI assistance costs **[ASSUMED]**.

## 2. Target Users
| User | Primary Need | Current Pain |
| --- | --- | --- |
| **Employee** | A short, accurate answer with proof (document title and section) within seconds **[ASSUMED]** | Searches multiple long files or waits on chat/email replies **[ASSUMED]** |
| **Support agent** | Fewer repeat policy questions and cleanly routed exception tickets **[ASSUMED]** | Answers identical rule questions daily and re-routes misfiled tickets **[ASSUMED]** |
| **Administrator** | Access control, cost limits, and a tamper-evident audit trail **[ASSUMED]** | Cannot easily track usage, AI spend, or unauthorized document exposure **[ASSUMED]** |

## 3. Alternatives (Including Doing Nothing)
| Option | Strengths | Weaknesses |
| --- | --- | --- |
| **Do nothing** | Zero build cost (`$0`) **[MEASURED]** | Lost staff time and inconsistent answers continue **[ASSUMED]** |
| **Shared folder search or static FAQ** | Low cost, predictable output **[ASSUMED]** | Users still read whole documents; FAQs go stale quickly **[ASSUMED]** |
| **Buy a third-party SaaS Q&A tool** | Fast initial rollout **[ASSUMED]** | Per-seat fees, vendor lock-in, external data residency risks **[ASSUMED]** |
| **Build PolicyDesk** | Enforces tenant & department permissions before search; swappable AI/offline mode **[MEASURED]** | Engineering, maintenance, and model API costs **[ASSUMED]** |

## 4. Product Intent
Signed-in staff ask a policy question in plain English and receive a concise, cited answer drawn **only** from documents their organization and department allow them to read—or, when no allowed source answers it, a clear "not found" response with the option to raise a human-confirmed support ticket.

## 5. Success Measures (Pilot Targets)
- **Answer coverage:** At least **60%** of real pilot questions answered with a valid, accurate citation **[ASSUMED target]** *(offline baseline: **100%** accuracy on **50** synthetic golden cases **[MEASURED]**)*.
- **Helpdesk deflection:** At least **30%** fewer repeat policy questions reaching support after **1 month** of pilot use **[ASSUMED]**.
- **Zero access leaks:** **0** answers or passages revealed from documents outside the user's organization or allowed departments **[ASSUMED production target; 0 leaks across 50 golden cases MEASURED]**.
- **Triage quality:** Automated ticket routing maintains macro F1 of at least **0.75** on unseen wording **[ASSUMED target; 0.771 on 40 holdout rows MEASURED]**.

## 6. Stop Conditions (When to Halt or Pivot)
- Fewer than **40%** of pilot questions receive a correct, cited answer even after **2 rounds** of retrieval/document fixes **[ASSUMED]**.
- **1 or more** confirmed cross-tenant or cross-department data leaks that cannot be fixed and covered by an automated test **[ASSUMED]**.
- Monthly AI and hosting running cost exceeds the estimated value of staff time saved over **1 month** **[ASSUMED]**.

## 7. Three Ways the Idea Could Fail
1. **Stale or poorly structured policy docs:** If source Markdown files are outdated or vague, cited answers will be wrong or unhelpful **[ASSUMED]**.
2. **Low user trust:** If employees catch even **1** confident wrong citation or feel watched when asking sensitive HR questions, adoption drops **[ASSUMED]**.
3. **Uncontrolled LLM cost or downtime:** Without budgets, caching, and offline/degraded fallback, an API outage or prompt flood stalls the helpdesk **[ASSUMED]**.

## 8. Interview Guide (To Validate Assumptions With 5 Staff Members)
1. Tell me about the last time you needed a company rule—what did you search or who did you ask?
2. Roughly how many minutes did it take, and how did you verify the answer was current?
3. What would make you trust (or distrust) an automated policy answer?
4. When no rule exists, what makes raising a support ticket annoying today?
