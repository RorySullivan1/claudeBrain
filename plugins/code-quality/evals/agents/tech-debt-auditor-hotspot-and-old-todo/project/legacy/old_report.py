"""Monthly report from before the 2025 export rewrite."""


def build(rows):
    out = []
    for r in rows:
        out.append("%s,%s" % (r["name"], r["amount"]))
    return "\n".join(out)
