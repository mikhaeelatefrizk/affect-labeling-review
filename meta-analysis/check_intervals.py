"""Independent arithmetic check for the 96 fits in estimator_intervals_v1.csv.

Run with Python 3.9+ in any directory. The two CSVs may sit beside this file
or in a folder given as a command-line argument. Add --influence to also check
study_influence_v1.csv and --sources to check source_sensitivity_v1.csv.
No packages, network, imports from the analysis or
spreadsheet software are needed.

This checks the review's stated calculations from d, n1, n2 and design.
It cannot establish the original extractions, sampling assumptions, independence
of effects, appropriateness of the estimands or clinical interpretation.
The study labels and comparison grid deliberately describe this version only.
"""

import argparse
import csv
import math
from itertools import combinations, product, zip_longest
from pathlib import Path


SHARED = (
    "Kircanski 2012 (vs. reappraisal)",
    "Kircanski 2012 (vs. distraction)",
    "Kircanski 2012 (vs. exposure-only)",
)
TABIBNIA = "Tabibnia 2008 (Exp 2: neg-label vs. exposure)"
OTHER = (
    "Niles 2015 (SCR-NS, recovery)",
    "Plaisted 2022 (HR recovery, adolescents, RCT)",
    "Fitzpatrick 2019 (SCR, healthy controls)",
    "Matejka 2013 (emotion-verb. vs. fact, neg)",
)
IDS = {
    **dict.fromkeys(SHARED, "kircanski2012"), TABIBNIA: "tabibnia2008",
    OTHER[0]: "niles2015", OTHER[1]: "plaisted2022",
    OTHER[2]: "fitzpatrick2019", OTHER[3]: "matejka2013",
}
CORRELATIONS = (0, 0.25, 0.5, 0.75)
SMALL = ("q", "hk_lo", "hk_hi", "mkh_lo", "mkh_hi")
TOL = 1e-12  # Absolute tolerance for values printed to twelve decimal places.


def read_rows(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        table = csv.DictReader(stream, strict=True)
        names = table.fieldnames or []
        if len(set(names)) != len(names) or not set(required) <= set(names):
            raise ValueError(f"{path.name} has missing or duplicate columns")
        for row in table:
            if None in row or None in row.values():
                raise ValueError(f"{path.name} has an incomplete or extra field at line {table.line_num}")
            yield row


def number(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError("Expected a finite number")
    return x


def effect(row, correlation):
    n, m, d = int(row["n1"]), int(row["n2"]), number(row["d"])
    if row["design"] == "within" and n == m and n >= 3:
        df = n - 1
        variance = (2 + d*d) * (1 - correlation) / n
    elif row["design"] == "between" and min(n, m) >= 2:
        df = n + m - 2
        variance = 1/n + 1/m + d*d/(2*(n+m))
    else:
        raise ValueError(f"Invalid design or counts in {row['study']}")
    correction = 1 - 3/(4*df - 1)
    return correction*d, correction**2 * variance


def bisect(f, low, high):
    """Single crossing from positive to negative on the supplied interval."""
    if not (f(low) > 0 and f(high) < 0):
        raise ValueError("No bracketed solution")
    for _ in range(80):
        mid = (low + high)/2
        if f(mid) > 0:
            low = mid
        else:
            high = mid
    return (low + high)/2


def t_critical(df):
    # t = sqrt(df) * tan(theta) transforms the t density to a multiple of
    # cos(theta) ** (df-1). Integrate by parts and find central coverage 0.95.
    def area(theta):
        older, newer = theta, math.sin(theta)
        for power in range(2, df):
            term = math.sin(theta) * math.cos(theta)**(power-1)
            older, newer = newer, ((power-1)*older + term) / power
        return newer

    target = 0.95 * area(math.pi/2)
    theta = bisect(lambda z: target - area(z), 0, math.pi/2)
    return math.sqrt(df) * math.tan(theta)


def multiply(a, b):
    # Polynomial coefficients in ascending powers of between-effect variance x.
    out = [0.0] * (len(a) + len(b) - 1)
    for i, left in enumerate(a):
        for j, right in enumerate(b):
            out[i+j] += left*right
    return out


def subtract(a, b):
    return [x-y for x, y in zip_longest(a, b, fillvalue=0)]


def derivative(a):
    return [i*x for i, x in enumerate(a) if i]


def variance_root(coefficients):
    # Descartes' rule of signs on the computed coefficients checks whether
    # the nonnegative variance search has at most one positive root. Refuse
    # more complex cases instead of silently choosing a local optimum.
    signs = [n > 0 for n in coefficients if n]
    if not signs or signs[-1] or sum(a != b for a, b in zip(signs, signs[1:])) > 1:
        raise ValueError("This variance equation needs separate examination")
    if coefficients[0] <= 0:
        return 0.0

    def evaluate(x):
        return math.fsum(c * x**i for i, c in enumerate(coefficients))

    high = 1.0
    while evaluate(high) >= 0:
        high *= 2
    return bisect(evaluate, 0.0, high)


def estimates(g, v):
    # For weights 1/(v_i+x), the weighted residual sum is A(x)/B(x).
    # B is the product of (v_i+x) times the sum of weights. A follows
    # from the pairwise-difference identity for weighted residuals.
    n = len(g)

    def excluding(*omit):
        polynomial = [1.0]
        for i, variance in enumerate(v):
            if i not in omit:
                polynomial = multiply(polynomial, [variance, 1.0])
        return polynomial

    pairs = [multiply([(g[i]-g[j])**2], excluding(i, j))
             for i, j in combinations(range(n), 2)]
    a = [math.fsum(terms) for terms in zip(*pairs)]
    b = [math.fsum(terms) for terms in zip(*(excluding(i) for i in range(n)))]
    # PM sets A/B = n-1. The restricted log likelihood is proportional to
    # -log(B) - A/B up to a constant. Its score has numerator (A-B)B' - A'B.
    pm = variance_root(subtract(a, multiply([n-1], b)))
    reml = variance_root(subtract(multiply(subtract(a, b), derivative(b)),
                                  multiply(derivative(a), b)))
    fixed = [1/x for x in v]
    total = math.fsum(fixed)
    c = total - math.fsum(w*w for w in fixed)/total
    dl = max(0.0, (a[0]/b[0] - (n-1)) / c)
    return {"DL": dl, "PM": pm, "REML": reml}


def mean_limits(g, v, tau2, critical):
    weights = [1/(variance + tau2) for variance in v]
    total = math.fsum(weights)
    mean = math.fsum(a*b for a, b in zip(g, weights))/total
    half = 1.96/math.sqrt(total)
    values = dict(g=mean, tau2=tau2, ci_lo=mean-half, ci_hi=mean+half)
    if critical is not None:
        q = math.fsum(w*(a-mean)**2 for w, a in zip(weights, g))/(len(g)-1)
        hk = critical*math.sqrt(q/total)
        mkh = critical*math.sqrt(max(q, 1.0)/total)
        values.update(q=q, hk_lo=mean-hk, hk_hi=mean+hk,
                      mkh_lo=mean-mkh, mkh_hi=mean+mkh)
    return values


def verify_values(key, row, values, tolerance=TOL):
    maximum = 0.0
    for field, expected in values.items():
        error = abs(number(row[field]) - expected)
        if not math.isfinite(error) or error > tolerance:
            raise ValueError(f"{key} {field} expected {expected:.14g}, found {row[field]}")
        maximum = max(maximum, error)
    return maximum


def count_intervals(counts, values):
    for i, kind in enumerate(("ci", "hk", "mkh")):
        counts[i] += values[kind + "_lo"] <= 0 <= values[kind + "_hi"]


def check_influence(folder, inputs, complete):
    """Reconstruct every deletion from study labels, never from CSV position."""
    fields = ("g", "tau2", "ci_lo", "ci_hi") + SMALL
    keys = ("paired_r", "kircanski_contrast", "method", "omitted_study_id")
    columns = [side + field for side in ("full_", "without_")
               for field in ("studies", "contrasts") + fields]
    saved = {}
    for row in read_rows(folder / "study_influence_v1.csv", [*keys, "delta_g", *columns]):
        key = (number(row["paired_r"]), row["kircanski_contrast"],
               row["method"], row["omitted_study_id"])
        if key in saved:
            raise ValueError(f"Duplicate study omission {key}")
        saved[key] = row

    critical = t_critical(4)
    counts = {study: [0, 0, 0] for study in IDS.values()}
    maximum = 0.0
    checked = 0
    for r, choice in product(CORRELATIONS, SHARED):
        names = (choice, TABIBNIA) + OTHER
        for removed in names:
            kept = [name for name in names if name != removed]
            g, v = zip(*(effect(inputs[name], r) for name in kept))
            for method, tau2 in estimates(g, v).items():
                key = (r, choice, method, IDS[removed])
                row = saved.pop(key, None)
                if row is None:
                    raise ValueError(f"Missing study omission {key}")
                for side, size in (("full_", len(names)), ("without_", len(kept))):
                    if any(int(row[side + field]) != size for field in ("studies", "contrasts")):
                        raise ValueError(f"Study or contrast count differs in {key}")
                full = complete[r, choice, method]
                reduced = mean_limits(g, v, tau2, critical)
                expected = {"delta_g": reduced["g"] - full["g"]}
                for field in fields:
                    expected["full_" + field] = full[field]
                    expected["without_" + field] = reduced[field]
                maximum = max(maximum, verify_values(key, row, expected, tolerance=1e-11))
                count_intervals(counts[IDS[removed]], reduced)
                checked += 1
    if saved or checked != 216:
        raise ValueError("Expected precisely 216 whole-study comparisons")
    print(f"PASS  {checked} whole-study comparisons, maximum error {maximum:.3g}")
    print("After omission: intervals including zero (normal, HK, modified HK) per 36 comparisons")
    for study, numbers in counts.items():
        print(f"  {study}: {', '.join(map(str, numbers))}")
    print("Kircanski omission repeats 12 refits across three choices. All rows reuse data.")


def check_sources(folder, inputs):
    """Check each reported omission using label joins and independent arithmetic."""
    flags = ("tabibnia2008", "niles2015", "matejka2013")
    numeric = ("g", "tau2", "ci_lo", "ci_hi") + SMALL
    columns = ("paired_r", "kircanski_contrast", *flags, "method",
               "studies", "contrasts", *numeric)
    for name, row in inputs.items():
        expected = "unresolved" if IDS[name] in flags else "extracted"
        if row.get("derivation") != expected:
            raise ValueError(f"Unexpected extraction status for {name}")
    saved = {}
    for row in read_rows(folder / "source_sensitivity_v1.csv", columns):
        key = (number(row["paired_r"]), row["kircanski_contrast"],
               tuple(row[tag] for tag in flags), row["method"])
        if key in saved:
            raise ValueError(f"Duplicate source fit {key}")
        saved[key] = row

    critical = {df: t_critical(df) for df in range(2, 6)}
    maximum = 0.
    checked = 0
    for states in product(("included", "omitted"), repeat=3):
        counts = [0, 0, 0]
        status = dict(zip(flags, states))
        retained = [name for name in (TABIBNIA,) + OTHER
                    if status.get(IDS[name]) != "omitted"]
        n = len(retained) + 1
        for r, choice in product(CORRELATIONS, SHARED):
            g, v = zip(*(effect(inputs[name], r) for name in [choice] + retained))
            for method, tau2 in estimates(g, v).items():
                key = (r, choice, states, method)
                row = saved.pop(key, None)
                if row is None:
                    raise ValueError(f"Missing source fit {key}")
                if (row["studies"], row["contrasts"]) != (str(n), str(n)):
                    raise ValueError(f"Study or contrast count differs in {key}")
                values = mean_limits(g, v, tau2, critical[n-1])
                maximum = max(maximum, verify_values(key, row, values, tolerance=1e-10))
                count_intervals(counts, values)
                checked += 1
        omitted = ", ".join(s for s in flags if status[s] == "omitted") or "none"
        print(f"  Omit {omitted} ({n} studies) - normal, HK, modified HK include zero: "
              + ", ".join(map(str, counts)) + " of 36")
    if saved or checked != 288:
        raise ValueError("Expected precisely 288 source sensitivity fits")
    print(f"PASS  {checked} source sensitivity fits, maximum error {maximum:.3g}")
    print("The same data are reused. This checks arithmetic only.")


def compare(folder, *, influence=False, sources=False):
    inputs = {}
    for row in read_rows(folder / "extracted_effect_sizes.csv",
                         ("study", "d", "n1", "n2", "design")):
        if row["study"] in inputs:
            raise ValueError("Duplicate contrast label")
        inputs[row["study"]] = row
    if set(inputs) != set(SHARED + (TABIBNIA,) + OTHER):
        raise ValueError("Expected the eight original study and comparator labels")

    columns = ("paired_r", "kircanski_contrast", "tabibnia", "method", "studies",
               "contrasts", "g", "tau2", "ci_lo", "ci_hi") + SMALL
    saved = {}
    for row in read_rows(folder / "estimator_intervals_v1.csv", columns):
        key = (number(row["paired_r"]), row["kircanski_contrast"],
               row["tabibnia"], row["method"])
        if key in saved:
            raise ValueError(f"Duplicate fit {key}")
        saved[key] = row

    counts = {"included": [0, 0, 0], "omitted": [0, 0, 0]}
    critical = {df: t_critical(df) for df in (4, 5)}
    maximum_error, verified, checked = 0.0, 0, 0
    example = None
    complete = {}
    for r, choice, tag in product(CORRELATIONS, ("all_three",) + SHARED, counts):
        single = choice != "all_three"
        names = ((choice,) if single else SHARED) + OTHER
        if tag == "included":
            names += (TABIBNIA,)
        g, v = zip(*(effect(inputs[name], r) for name in names))
        studies = 6 if tag == "included" else 5
        for method, tau2 in estimates(g, v).items():
            key = (r, choice, tag, method)
            row = saved.pop(key, None)
            if row is None:
                raise ValueError(f"Missing fit {key}")
            if (int(row["studies"]), int(row["contrasts"])) != (studies, len(g)):
                raise ValueError(f"Study or contrast count differs in {key}")
            values = mean_limits(g, v, tau2, critical[studies-1] if single else None)
            if single:
                count_intervals(counts[tag], values)
                if tag == "included":
                    complete[r, choice, method] = values
                if key == (0.5, SHARED[2], "omitted", "DL"):
                    example = values
            elif any(row[field] for field in SMALL):
                raise ValueError(f"Expected five blank shared-arm fields in {key}")
            maximum_error = max(maximum_error, verify_values(key, row, values))
            checked += len(values)
            verified += 1

    if saved or verified != 96 or example is None:
        raise ValueError("The fit grid differs from the 96 expected cases")
    if counts != {"included": [0, 0, 0], "omitted": [0, 20, 28]}:
        raise ValueError(f"The counts differ from the accompanying report: {counts}")
    if sources:
        check_sources(folder, inputs)
    if influence:
        check_influence(folder, inputs, complete)
    print(f"PASS  {verified} fits, {checked} numerical values, maximum error {maximum_error:.3g}")
    print("Zero included in 95% intervals (normal, HK, modified HK), per 36 fits")
    for tag, values in counts.items():
        print(f"  Tabibnia {tag}: {', '.join(map(str, values))}")
    print("Worked case with r=0.5, exposure-only comparator, Tabibnia omitted, DL")
    print(f"  g = {example['g']:.6f}")
    for label in ("ci", "hk", "mkh"):
        print(f"  {label}: [{example[label+'_lo']:.6f}, {example[label+'_hi']:+.6f}]")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=Path(__file__).resolve().parent,
                        help="directory containing the review CSV files")
    parser.add_argument("--influence", action="store_true",
                        help="also verify the 216 comparisons in study_influence_v1.csv")
    parser.add_argument("--sources", action="store_true",
                        help="verify all 288 source_sensitivity_v1.csv fits and extraction flags")
    args = parser.parse_args()
    try:
        compare(args.folder, influence=args.influence, sources=args.sources)
    except (OSError, ArithmeticError, ValueError, csv.Error) as exc:
        parser.exit(1, f"FAIL  {exc}\n")
