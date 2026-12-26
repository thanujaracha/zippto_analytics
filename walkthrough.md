# Walkthrough practice

Say the answers in your own words. Open the file named in each one while you practise.

## The three questions they said they will ask

**1. Explain a cleaning decision.** (`sql/02_clean.sql`)
Some orders came from an older system, `legacy_pos`, that saves time in UTC. India is 5 hours 30 minutes ahead, so I added 330 minutes to those rows. It matters because night is midnight to 4 AM. An order at 1 AM in India is stamped 7:30 PM the day before in UTC, so it would look like an evening order. Without the fix, nights look like 13.7% of orders. The correct figure is 16.9%.
*Proof it's right:* some orders were saved by both systems, and after the fix both copies show exactly the same time.

**2. How did you compute margin?** (`sql/03_margin.sql`)
For each order: 22% of the order value after discount, plus the delivery fee. That is net revenue. Then I subtract the rider (₹58 at night, ₹34 for most of the day), ₹7 packaging, and a share of the night store cost. Each night store costs ₹2,300 a night, and I split that across its orders that night. I start from a list of every store and every night, so a night with no orders would still be counted.
A night order makes ₹48.71 before store cost, the store costs ₹70.23 per order, so it loses ₹21.52.

**3. Could the experiment result be wrong?** (`src/experiment.py`)
Yes, in a few ways. The lift faded from 37% to 0%, so the 8-week average is misleading. We only tested ₹0 and ₹25, so a ₹10 fee might work better. And 8 weeks can't show long-term loyalty. I'm confident about the main point, though: the 95% interval for margin per user is ₹10.80 to ₹14.16 **less**, which is nowhere near zero, and it holds after refunds too.

## Other likely questions

**Why did you leave refunds out of margin?**
The cost sheet's formula and question 6 don't include them. I show a stricter version beside it: -₹24.36 instead of -₹21.52. The conclusion is the same.

**Why does a refund count at the time of its order?**
Every refund is stamped 6 hours after the order, so a 2 AM order is refunded at 8 AM. If I used the refund's time, night problems would be blamed on the day.

**How did you find duplicates?**
The same `order_id` appears twice. I couldn't compare whole rows, because one copy can be in UTC and the other in IST. I kept the first copy, and checked that the copies agree on time, amount, customer and status.

**Why compare users and not orders?**
Users were put into groups at random, not orders. One person can place many orders, and those are related. Counting them as separate would make me look more certain than I am. Users who never ordered at night count as zero.

**What is a p-value?**
How often you'd see a difference at least this big by luck if free delivery did nothing. Below 0.05 is the usual cut-off.

**What is a 95% confidence interval?**
A range of believable values for the true difference. If it doesn't include zero, the effect is probably real.

**What is a bootstrap?**
I re-draw users at random from my own data 2,000 times, recalculate each time, and see how much the answer moves. I use it for per-order figures, such as average order value.

**How did you check the random split was fair?**
Group sizes were 21,098 and 20,902 (p = 0.34), and before launch both groups ordered the same amount (3.41 each).

**What is the novelty effect?**
People try something because it's new, then go back to normal. Here the extra orders dropped from 37% in week 1 to about 0% in week 8.

**If free delivery gives more orders, why stop it?**
It gave up ₹25 on every order, including orders people would have placed anyway. The extra orders didn't earn that back. It also didn't bring in new night customers: 21.5% against 21.2%.

**Why keep Mumbai if it might lose money?**
It has 40 orders per store per night and needs about 37 when everyone pays. But some of those 40 came from free delivery, so it's close: the estimate runs from about -₹37,000 to +₹25,000. That's why the memo sets a 4-week review.

**Where was AI wrong?** (`ai_log.md`)
It missed an invisible space in `'bengaluru '` and `'hyderabad '`, so 20,397 orders lost their city and Mumbai was wrongly ranked first. I caught it because the answers didn't match numbers written down earlier. One of the AI's own checks also said everything was fine, because SQL skips empty values when it compares them.

**Why DuckDB and Streamlit?**
DuckDB runs normal SQL on files, with no server to set up. Streamlit turns Python into a web page and hosts it free.

**How do you know the dashboard is right?**
The tests use the same functions as the dashboard and compare them with the answer table. The 12 answers are also calculated a second time in pandas, with separate code.

## Practice plan

1. Read `sql/02_clean.sql` and `sql/03_margin.sql` aloud, explaining each block.
2. Answer the three main questions without notes, in under 2 minutes each.
3. Ask Claude to act as the interviewer and pick questions at random.
