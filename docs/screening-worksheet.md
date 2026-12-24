# Discuss screening differences offline

Keep the two original screening logs unchanged. Use this worksheet to see
each flagged record once, inspect both decisions and record what the team
does next. An empty cell for a missing vote does **not** mean exclusion.

## Make a private worksheet

Use Python 3.11 and the two scripts in the same directory. The commands below
run from the repository root and use only the Python standard library.
Keep working files in a private folder outside the repository. Replace the
sample paths with your own. Quote any path containing spaces.

~~~sh
python -I -B -S scripts/compare_screening.py --corpus ../candidates.csv --stage title_abstract ../reviewer-a.csv ../reviewer-b.csv --output ../comparison.json
python -I -B -S scripts/screening_worksheet.py --corpus ../candidates.csv --stage title_abstract ../reviewer-a.csv ../reviewer-b.csv --report ../comparison.json --output ../worksheet.csv
~~~

If you already have a [comparison report](extending-the-corpus.md#compare-two-reviewers-offline),
run only the second command. Supply the same three CSVs in the same roles and
the same stage. For full text, use `full_text` and the corresponding candidate
list and report. You can inspect the JSON in the [offline reader](../scripts/screening-reader.html).

Run the commands separately. **Exit 1 still produces a useful file.**

| Exit | Meaning | Next step |
| --- | --- | --- |
| 0 | Every candidate was paired and there were no extra IDs. | Check for disagreements and shared identifiers. |
| 1 | Some candidates could not be paired or a reviewer supplied extra IDs. | Inspect the flagged records. Resolve coverage issues before deciding eligibility. |
| 2 | The inputs failed a check or a file could not be read or written. | Check the stage, CSV versions, reviewer order, report and destination. Use a writable local folder. |

The exporter recomputes the comparison and checks the entire report, including
the three input hashes, votes, flags and totals. Duplicate JSON fields fail.
Even a change to an unpublished note or a CSV line ending changes the input
hash. Retain the old set together and generate a new comparison and worksheet
under new names for revised logs. Existing files are never overwritten.
The exporter finishes a temporary file in the same folder before creating
the destination. On macOS and Linux, choose a filesystem supporting hard
links. If the operation is unsupported, the exporter stops.

## Work through the rows

Open a **copy** of the worksheet as UTF-8, comma-delimited text. Import every
column as text. The table has one row per flagged ID, including shared DOI
warnings. Unflagged agreements are omitted. When there are no flags the CSV
contains only the header. Use the verified JSON for counts and denominators.

1. Look up `record_key` in the original files by removing exactly one
   leading `id:`. For example, `id:-1-2` means the original ID was `-1-2`.
   The prefix protects formula-like IDs, leading zeros and dates in spreadsheets.
2. Check `status`, `flags` and `next_step`. Multiple flags are separated
   by ` | `. For `outside_corpus`, confirm which candidate list was intended.
   For `unpaired`, check identity, missing votes and stage, then rerun using
   corrected copies. A vote at a different stage is shown for context only.
3. For `paired` records, compare the `a_` and `b_` columns. If both
   reviewers excluded a record for `other`, consult the original notes in
   private. A shared DOI merits an identity check before discussion. It never
   merges records. A shared DOI alone is no evidence of conflicting decisions.
4. Fill in `action_taken` and `rationale` on your working copy. Record the
   adjudicator's code and date (YYYY-MM-DD). Leave `final_decision` empty
   until the team reaches a decision. For `include` enter a `final_subset`.
   For `exclude` enter a `final_reason`. Use the project's
   [decision codes](../data/screening/screening_log.schema.json). Record an
   unresolved question explicitly rather than guessing.

The export contains no reviewer codes, titles, abstracts or free-text notes
from the CSVs. Record IDs and votes can still identify confidential work.
Keep all copies private. Enter your own notes as plain text and avoid pasting
spreadsheet formulas. The exporter neither imports edits nor verifies consensus,
independence or the original judgments.

## Recheck provenance

The last four columns contain `sha256:` followed by the SHA-256 of each
original file. The report digest refers to the exact JSON bytes. A `case_id`
is `case:` followed by the SHA-256 of a compact, key-sorted JSON array
containing `screening-case-v1`, the stage, the original ID and the comparison's
three input hashes. Re-exporting or reformatting only the JSON preserves case IDs.
Changing any input CSV, reviewer order or stage creates a different set of IDs.
Check the fingerprints before carrying work across versions. They cannot
authenticate the people involved.

The exporter refuses a worksheet above 1,048,575 data rows or an ID above
32,764 characters to avoid spreadsheet truncation. Check the limits of your
own editor before opening large files.

## إرشادات سريعة بالعربية

احتفظ بالملفات الأصلية الثلاثة وتقرير المقارنة في مجلد خاص. نفّذ الأمرين
بالترتيب، أو الأمر الثاني فقط إذا كان التقرير موجودًا. استخدم المرحلة نفسها
وترتيب المراجعين نفسه. رمز الخروج ١ يعني وجود مشكلة في تغطية السجلات،
ويمكنك فتح الملف الناتج لمعرفة السبب. الرمز ٠ لا يعني اتفاق المراجعين.

افتح نسخة من الجدول بصيغة نصية. احذف البادئة `id:` فقط عند البحث عن
المعرّف الأصلي. يظهر كل سجل يحتاج إلى مراجعة مرة واحدة. غياب القرار لا يعني
الاستبعاد. تحقّق من هوية السجل والمرحلة أولاً، ثم ناقش الخلاف ووثّق سببه
وتاريخ حسمه ورمز المسؤول. اترك القرار النهائي فارغًا إذا لم يُحسم الخلاف.
