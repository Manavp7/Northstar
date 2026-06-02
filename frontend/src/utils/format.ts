/** Turn snake_case / dotted machine strings into readable Title Case words. */
export const titleCase = (s: string): string =>
  s
    .replace(/[_.]+/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .trim()

/** "dataset.create_seed" -> "Dataset · Create Seed" */
export const formatAction = (action: string): string => action.split(".").map(titleCase).join(" · ")

export interface MetricPair {
  label: string
  value: string
}

/**
 * Parse a "key=value, key2=value2" metric string (as produced by the model
 * cards) into labeled pairs so the UI can render readable chips instead of a
 * raw code-style line. Inner "=" (e.g. "retention=0.997") is softened to ": ".
 */
export const parseMetricString = (summary: string): MetricPair[] =>
  summary
    .split(",")
    .map((seg) => {
      const trimmed = seg.trim()
      const eq = trimmed.indexOf("=")
      if (eq === -1) return { label: "", value: trimmed }
      return {
        label: titleCase(trimmed.slice(0, eq)),
        value: trimmed.slice(eq + 1).trim().replace(/=/g, ": "),
      }
    })
    .filter((p) => p.value)
