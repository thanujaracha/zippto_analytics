# AI mistakes log

Real mistakes made by the AI (Claude) while building this project, and how each was caught. Nothing here is invented.

## 1. Missed an invisible space in city names (25 Dec 2026)

- **What went wrong:** while profiling the data, the AI listed 13 city spellings and wrote a mapping for them. It didn't notice that `'bengaluru '` and `'hyderabad '` end in a space, because printed tables hide it. The first build left 20,397 orders with no city.
- **Effect:** Mumbai was ranked first for net GMV instead of Bengaluru, and Hyderabad's night margin came out as -₹69.61 instead of -₹52.14.
- **How it was caught:** the answers didn't match the validation targets, which had taken the city from the store table instead. The "spellings not on our list" check also showed 20,397 problems.
- **Fix:** trim spaces before mapping. Printing the raw bytes confirmed the cause.

## 2. A check that couldn't fail (25 Dec 2026)

- **What went wrong:** the check "order city matches its store's city" reported 0 problems while those 20,397 orders had no city. In SQL, comparing an empty value with `<>` gives "unknown", so the rows were skipped.
- **How it was caught:** it disagreed with the spellings check on the same build.
- **Fix:** use `IS DISTINCT FROM`, which counts empty values as different.

## 3. A confident sentence that wasn't true (25 Dec 2026)

- **What went wrong:** the AI wrote on the Data quality page that most duplicates were the same order recorded by both systems. It had looked at only 6 example pairs, and all 6 happened to be like that.
- **How it was caught:** by counting. Only 1,547 of the 3,702 duplicates came from both systems. The other 2,155 came from one system.
- **Fix:** the page now shows the calculated count instead of a claim.
