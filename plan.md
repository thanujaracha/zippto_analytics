# Plan: Zippto Night Owl

**Question to settle:** are midnight-to-4 AM orders making or losing money, and what should the CFO do?
**Deadline:** 27 Dec 2026, 11:59 PM IST. Our own target is 6 PM that day.
**Status:** approved on 25 Dec. M1 to M7 are built and tested on this computer. Next: publish them, then the bonus.

## 1. What we submit

| Item | What it is | Who does it |
|---|---|---|
| Public GitHub repo | SQL, Python, app, data and report | Claude prepares it, you push it |
| Live dashboard link | Streamlit app that shows M1 to M7 and the bonus | Claude prepares it, you deploy it |
| Report doc | PDF in the repo, with the 1-page CFO memo first | Claude drafts it, you review it |

Mandatory items count only if they work on the live link, so every one gets a page in the app.
Half the score is a 20-minute walkthrough, so the code stays simple and you get a practice sheet.

## 2. Decisions already made

| # | Topic | Decision |
|---|---|---|
| 1 | Publishing | You publish at the end. Claude never pushes or deploys. |
| 2 | Tools | Python 3.11, DuckDB SQL, Streamlit |
| 3 | Code level | Written so a beginner can explain every line |
| 4 | Time | About 5 to 6 hours a day on 26 and 27 Dec |
| 5 | Refunds in margin | The main number follows the cost sheet and leaves refunds out. The stricter version is shown beside it. |
| 6 | Refund timing | A refund belongs to the night or day of its original order |
| 7 | Duplicates | Report 3,702 rows, removed before test orders, with a breakdown |
| 8 | Bonus | All three, after the mandatory work is finished. Chat goes last. |
| 9 | CFO recommendation | **Provisional:** end free night delivery, keep Bengaluru and Mumbai, pause Gurugram and Hyderabad, review after 4 weeks. Final only once the build reproduces the figures and their confidence intervals support it. |
| 10 | Hour bands | Night 0-4, morning 6-12, afternoon 12-17, evening 17-22, late evening 22-24. (We planned a 4-6 band, but the data has no orders in those hours.) |
| 11 | Experiment verdict | Decided on margin per assigned user and its confidence interval. The +14.9% order lift is supporting evidence, never the verdict on its own. |
| 12 | Dashboard | One app with 8 pages (section 7) |
| 13 | Chat AI service | Use a key you already have, otherwise a free-tier service chosen when we build |
| 14 | AI judgment | `ai_log.md` records only real mistakes. You pick the one to present. |
| 15 | History | Local git commits as we go |

## 3. Definitions

- **Night:** ordered from 00:00 up to, but not including, 04:00 IST. Everything else is day.
- **Since launch:** ordered on or after 28 Sep 2026, 00:00 IST. That is 56 nights, to 22 Nov.
- **Clean orders:** delivered only, with no duplicates or test orders, one spelling per city, and all times in IST.
- **Net revenue:** 22% x (GMV - discount) + delivery fee.
- **Contribution margin:** net revenue - rider cost for that hour - Rs 7 packaging - night store cost.
- **Night store cost:** Rs 2,300 per night-enabled store per night, whether or not it had orders. See "Store cost" below.
- **Stricter margin:** the same, but with 22% of the refunded GMV also taken off.

### Why the main margin leaves refunds out

- The cost sheet defines net revenue as "22% of (GMV - discount) + delivery fee". It doesn't mention refunds.
- Question 6 lists what to subtract: discounts, rider, packaging and night store cost. Refunds aren't on that list.
- The brief handles refunds in other places: question 2 (net GMV = GMV minus refunds) and question 9 (refund rate). "Net GMV" and "net revenue" are two different measures.
- Refunds still cost money, so the stricter margin always appears beside the main one, and the memo says so. In the first pass, nights lose money either way.
- The stricter margin assumes a refund loses the 22% margin on the refunded amount. If the goods can't be resold, the real loss is bigger. The data doesn't tell us, so we list it as a limitation.

### Store cost

- Start from a full calendar of every night-enabled store on every night since launch: 16 stores x 56 nights = 896 store-nights. Then attach orders to it. Never start from the stores that had orders, because that would hide the cost of empty nights.
- Total cost is always 896 x Rs 2,300 = Rs 2,060,800.
- Each store-night's cost is split equally across its night orders.
- A store-night with no orders keeps its Rs 2,300 on a separate "unallocated" line, which still counts in city and overall totals.
- In the first pass, all 896 store-nights had at least one order, so the unallocated line should be Rs 0. The code handles empty nights anyway, and a test proves it.

## 4. Data cleaning (M1)

Order of steps, with row counts recorded before and after each one:

1. Load all 340,249 raw rows as text, so nothing changes silently.
2. Convert UTC times to IST by adding 5 hours 30 minutes. These are the 102,224 `legacy_pos` rows.
3. Remove 3,702 rows that repeat an `order_id`: 3,579 orders and 123 refunds. In every duplicate pair, the IST time, amount, customer and status match, so it doesn't matter which copy we keep.
4. Remove test orders: 917 raw rows, all from customer `C_TEST_QA` with a GMV of Rs 1.
5. Fix 13 city spellings into 4 cities (two of them end in an invisible space), and check them against the store's city.
6. Move refunds out of the order rows and link them to their order using the `-R` ending. All 10,005 match.
7. Keep cancelled orders out of the metrics.

We also report the checks that found nothing: no missing keys, no unknown stores or riders, and no refund larger than its order.

## 5. Validation targets for the 12 questions (M3)

**These are targets to check against, not values to use.** They came from a quick first look at the data.

- Every number in the app, report and memo must be calculated from the dataset by a query in the repo.
- These values may appear only in this plan, in `CLAUDE.md` (marked as targets) and in `tests/`. They must never be typed into `sql/`, `src/` or `app/`.
- If the build gives a different number, we find out why. We don't adjust the query just to hit the target.

| Q | Answer |
|---|---|
| 1 | 316,981 delivered orders |
| 2 | Bengaluru Rs 32,123,772; Mumbai Rs 29,164,027; Gurugram Rs 17,017,373; Hyderabad Rs 16,815,853 |
| 3 | 16.89% (29,343 of 173,726) |
| 4 | Night Rs 475.08, day Rs 575.30 |
| 5 | Night 80.31%, day 66.58% |
| 6 | Night -Rs 21.52, day +Rs 97.17 (stricter: -Rs 24.36 and +Rs 94.88) |
| 7 | Hyderabad, -Rs 52.14 (then Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77) |
| 8 | 85.72% of 8,968 customers |
| 9 | Night 2.72%, day 1.81% |
| 10 | 3,702 |
| 11 | 102,224 |
| 12 | Free delivery 0.7467, control 0.6501, lift +14.9% |

Night orders are judged against a 15-minute promise and day orders against 10 minutes, so the on-time figures in Q5 aren't a like-for-like speed comparison.

## 6. Analysis

### Unit economics (M2)
- Build the margin step by step: GMV, discount, net revenue, rider, packaging, store cost.
- Show it by hour band and city, and by hour within the night.
- Break-even: a store needs about 37 orders a night if everyone pays the Rs 25 fee.
- Scenario: if every user behaved like the control group, the 8-week result would be about +Rs 75k in Bengaluru, -Rs 6k in Mumbai, -Rs 211k in Hyderabad and -Rs 227k in Gurugram. This is an estimate and will be labelled as one.

### Experiment (M4)

**Main message to test: more orders don't necessarily mean more profit.**

| First-pass figure | Free delivery | Control |
|---|---|---|
| Night orders per assigned user | 0.7467 | 0.6501 |
| Margin per assigned user, before store cost | Rs 27.8 | Rs 40.3 |

Free delivery seems to bring more night orders but less margin per user. Before this goes in the memo, we must reproduce both rows and put a confidence interval on each difference. How the result decides the verdict:

- **Margin interval entirely below zero:** free delivery loses money, so recommend ending it.
- **Margin interval includes zero:** say the profit effect is unclear, and soften the recommendation.
- **Margin interval entirely above zero:** the first pass was wrong, so rethink the recommendation.

The checks:

- **Fair split check:** 21,098 against 20,902 users (first-pass p = 0.34). Also compare city mix and pre-launch orders.
- **Conversion:** share of assigned users with a night order (first pass 21.5% against 21.2%), with a two-proportion test.
- **Frequency:** night orders per assigned user, with Welch's t-test.
- **AOV and margin:** calculated from user-level data, because one person's orders aren't independent. Bootstrap confidence intervals.
- **Money (decides the verdict):** the difference in margin per assigned user, counting users with no night orders as zero, with a confidence interval. Repeat it with the stricter margin. Store cost is left out because it is fixed and doesn't depend on the group.
- **Novelty:** weekly lift with confidence intervals. First pass falls from +37% in week 1 to about 0% in week 8.
- **How it could be wrong:** novelty, only 8 weeks of data, several metrics tested at once, and no evidence about a fee other than Rs 0 or Rs 25.

### Bonus
1. **Day-time habit:** compare day orders before and after launch for night users and others. Night users chose themselves, so this isn't proof of cause. Also compare day orders between the two experiment groups, which is the fairer test.
2. **4-week forecast:** nightly orders by city using simple methods, tested on the last 2 weeks before we trust them, with a range and not just one line.
3. **Ask the data:** the AI writes one read-only query on the clean data, and the app shows the query with the answer. Ready-made questions still work if the AI is down.

## 7. Dashboard pages (M5)

| Page | Shows | Covers |
|---|---|---|
| Overview | Orders, GMV, AOV, margin per order, repeat rate and on-time %, with filters for city, hour band, week and experiment group. Drill-down: city, then store, then hour. | M5 |
| Data quality | Every issue, rows affected, the fix, counts before and after | M1 |
| Unit economics | Margin build-up, hour band by city table, break-even | M2 |
| 12 questions | Each answer with its SQL | M3 |
| Experiment | Tests, confidence intervals, weekly lift | M4 |
| CFO memo | The one-page memo | M6 |
| AI judgment | Where AI helped, how it was checked, where it was wrong | M7 |
| Bonus | Habit, forecast, chat | Bonus |

## 8. Files

```
amms/
  CLAUDE.md            everything an AI agent needs with no earlier context (first file we write)
  plan.md              this plan
  README.md            what the project is and how to run it
  ai_log.md            real AI mistakes and how they were caught
  requirements.txt     exact package versions
  data/raw/            the original zip
  data/clean/          small cleaned files the app reads
  sql/                 numbered: 01 load, 02 clean, 03 margin, 04 the 12 questions
  src/                 build.py, experiment.py, forecast.py
  app/                 Streamlit app and its pages
  results/             numbers saved by the build, read by the app, memo and report
  tests/               automated tests (section 10) and the validation targets
  report/              report PDF and its source
  walkthrough.md       practice questions and answers for the 20-minute walkthrough
```

`CLAUDE.md` will hold the brief, definitions, decisions, data traps, correct numbers, file map, commands, Python 3.11 rule, current status, and the rule that Claude doesn't publish. We update it after every stage.

## 9. Order of work

**26 Dec**
1. `CLAUDE.md`, local git, folders and a Python 3.11 environment.
2. Cleaning and margin SQL, with the automated tests written alongside. **Checkpoint:** you can explain each cleaning step.
3. The 12 questions with saved answers and queries.
4. Experiment analysis. **Checkpoint:** you can explain the +14.9% and why it fades.
5. Dashboard pages for M1 to M5.

**27 Dec**
6. CFO memo, AI judgment page and report PDF.
7. All tests pass locally, then **you push and deploy the mandatory version** using my steps.
8. Test the live link in a private window: every page opens, every filter works, and the numbers match the saved results.
9. **Gate: no bonus work starts until M1 to M7 pass step 8 on the live link.** A broken live dashboard is the biggest risk to the score.
10. Bonus: habit, forecast, then chat. You push the update, and we repeat step 8. If the update breaks anything, go back to the mandatory version.
11. Practise the walkthrough.
12. Submit by 6 PM.

If time runs short, cut in this order: chat, forecast, habit. Never cut mandatory work or walkthrough practice.

## 10. How we know it's right

### Automated tests

They run with one command (`pytest`) and must all pass before every deploy.

| Test | Passes when |
|---|---|
| No duplicates | Every `order_id` appears once after cleaning |
| No test orders | No `is_test` rows and no `C_TEST_QA` customer in the clean data |
| Times in IST | Every `legacy_pos` time moved by exactly 5 h 30 min, `app` times didn't change, and duplicate pairs from both systems show the same time |
| Refunds linked | Every refund matches exactly one delivered order, and none is larger than its order |
| Cities | Only the 4 correct names remain, and each matches its store's city |
| Row counts | Raw rows minus the rows removed at each step equals the clean rows |
| Store cost total | Allocated plus unallocated cost equals Rs 2,060,800 |
| Empty store-nights | On a small made-up example with an empty night, the Rs 2,300 is still counted |
| Dashboard matches | The app's own metric functions give the same numbers as the saved results |
| Validation targets | The 12 answers match section 5 |
| Nothing hardcoded | No section 5 value is typed into `sql/`, `src/` or `app/` |

### Other checks

- Each of the 12 answers is calculated twice: once in SQL and once separately in pandas.
- The memo, report and app take their numbers from the same saved results, which the build creates from the raw zip.

## 11. Risks

| Risk | What we do |
|---|---|
| The live dashboard is broken, even though the analysis is good | Deploy and test M1 to M7 before any bonus work |
| The live app is asleep or down during judging | Open it before judging, and keep screenshots in the report |
| The answer key treats refunds or duplicates differently | Show the main number, the alternative and the reason |
| The AI key leaks or runs up a bill | Keep it in Streamlit's secrets, never in the repo, and limit use |
| You can't explain part of the code | Checkpoints during the build, plus `walkthrough.md` |

## 12. Still needed from you

- Before the chat is built: which AI service you have a key for, if any. Don't paste the key into the conversation.
- Before publishing: a GitHub account and a Streamlit Community Cloud account.
