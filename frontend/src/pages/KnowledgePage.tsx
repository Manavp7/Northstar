import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { Plus, Sparkles } from "lucide-react"

export const KnowledgePage: React.FC = () => {
  const { knowledgeItems, addKnowledge } = useNorthstarStore()
  const [text, setText] = useState("")
  const [source, setSource] = useState("")
  const [query, setQuery] = useState("")
  const [results, setQueryResults] = useState<Array<{ text: string; score: number; source: string }>>([])
  const [isSearching, setIsSearching] = useState(false)

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!text.trim() || !source.trim()) return

    await addKnowledge(text, { source })
    setText("")
    setSource("")
  }

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return

    setIsSearching(true)
    setTimeout(() => {
      // Simulate pgvector vector search score matching
      const matches = knowledgeItems
        .map(k => ({
          text: k.text,
          source: k.metadata?.source || "SOP-99",
          score: k.text.toLowerCase().includes(query.toLowerCase()) ? 0.925 : 0.231
        }))
        .sort((a, b) => b.score - a.score)
      setQueryResults(matches)
      setIsSearching(false)
    }, 500)
  }

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div>
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">RAG Grounding Memory</h1>
        <p className="text-bodySm text-text-secondary">Ground Nemotron reasoning adaptively using Standard Operating Procedures (SOPs) or defect repair manuals stored in pgvector.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: Add SOP grounding snippet */}
        <div className="bg-bg-surface border border-border-default rounded-sm p-6 flex flex-col gap-4">
          <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary border-b border-border-default pb-2 flex items-center gap-1.5">
            <Plus className="w-4 h-4 text-accent" /> Ingest Grounding Guideline
          </h3>

          <form onSubmit={handleAdd} className="flex flex-col gap-4 font-mono text-bodySm">
            <div className="flex flex-col gap-1.5">
              <label className="text-caption text-text-secondary uppercase">SOP Snip / Text Content:</label>
              <textarea
                value={text}
                onChange={e => setText(e.target.value)}
                rows={3}
                placeholder="e.g. If porosity size exceeds 2mm, set flag_defect severity to high."
                className="bg-bg-base border border-border-default text-text-primary px-3 py-2 rounded-sm focus:border-accent outline-none font-sans"
                required
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label className="text-caption text-text-secondary uppercase">SOURCE REFERENCE:</label>
              <input
                type="text"
                value={source}
                onChange={e => setSource(e.target.value)}
                placeholder="e.g. SOP-QC-72"
                className="bg-bg-base border border-border-default text-text-primary px-3 py-2 rounded-sm focus:border-accent outline-none"
                required
              />
            </div>

            <button
              type="submit"
              className="bg-accent hover:bg-accent-hover text-text-inverse py-2 rounded-sm font-semibold uppercase text-caption transition-colors"
            >
              UPLIFT GROUNDING INDEX
            </button>
          </form>
        </div>

        {/* Right: vector search query tester */}
        <div className="bg-bg-surface border border-border-default rounded-sm p-6 flex flex-col gap-4">
          <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary border-b border-border-default pb-2 flex items-center gap-1.5">
            <Sparkles className="w-4 h-4 text-purple-400" /> Grounding Query Tester
          </h3>

          <form onSubmit={handleSearch} className="flex gap-2 font-mono text-bodySm">
            <input
              type="text"
              value={query}
              onChange={e => setQuery(e.target.value)}
              placeholder="Query pgvector index..."
              className="flex-1 bg-bg-base border border-border-default text-text-primary px-3 py-2 rounded-sm focus:border-accent outline-none"
              required
            />
            <button
              type="submit"
              disabled={isSearching}
              className="bg-bg-surface3 border border-border-default px-4 py-2 hover:bg-bg-surface2 text-caption uppercase rounded-sm font-semibold"
            >
              {isSearching ? "Searching..." : "QUERY"}
            </button>
          </form>

          {/* Results table */}
          <div>
            <span className="text-[10px] font-mono text-text-muted uppercase">GROUNDED KNOWLEDGE MATCHES</span>
            {results.length === 0 ? (
              <div className="p-4 border border-border-subtle bg-bg-base/30 rounded-sm font-mono text-caption text-text-muted italic text-center mt-2">
                Type a query and run to inspect semantic scores.
              </div>
            ) : (
              <div className="flex flex-col gap-2 mt-2">
                {results.map((r, rIdx) => (
                  <div key={rIdx} className="p-3 bg-bg-base border border-border-subtle rounded-sm font-mono text-caption flex flex-col gap-2">
                    <div className="flex items-center justify-between text-text-secondary">
                      <span className="font-semibold text-text-primary bg-bg-surface3 border border-border-subtle px-1 rounded-sm uppercase">{r.source}</span>
                      <span className={r.score > 0.8 ? "text-status-success font-bold" : "text-text-muted"}>
                        SCORE: {r.score.toFixed(3)}
                      </span>
                    </div>
                    <p className="text-text-primary font-sans leading-relaxed text-bodySm">{r.text}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
