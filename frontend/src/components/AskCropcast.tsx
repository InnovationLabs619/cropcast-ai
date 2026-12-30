import { useState } from 'react'
import { MessageCircleQuestion, Send, BookOpen } from 'lucide-react'
import { api } from '../services/api'
import type { Lang } from '../localization/strings'

type Citation = { n: number; doc_title: string; section: string; score: number }
type RagAnswer = {
  answer: string; mode: string; mode_note: string; provider?: string | null
  citations: Citation[]; disclaimer: string
}

const SUGGESTIONS = {
  en: [
    'What should I do if tomato glut risk is HIGH?',
    'How do mandi modal prices work?',
    'Which government schemes help tomato farmers?',
    'How should I pack tomatoes for a distant market?',
  ],
  te: [
    'గ్లట్ రిస్క్ ఎక్కువగా ఉంటే ఏమి చేయాలి?',
    'Mandi rate ఎలా నిర్ణయిస్తారు?',
    'టమాటా ఎక్కువ రోజులు నిల్వ ఉంటుందా?',
  ],
}

export default function AskCropcast({ lang }: { lang: Lang }) {
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState<RagAnswer | null>(null)
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')

  async function ask(q: string) {
    const text = q.trim()
    if (!text || loading) return
    setLoading(true); setErr(''); setResult(null)
    try {
      const res = await api<RagAnswer>('/api/rag/ask', {
        method: 'POST',
        body: JSON.stringify({ question: text, language: lang }),
      })
      setResult(res)
    } catch (e: any) {
      setErr(e.message || 'Request failed')
    } finally {
      setLoading(false)
    }
  }

  const title = lang === 'te' ? 'CROPCAST ని అడగండి' : 'Ask CROPCAST'
  const placeholder = lang === 'te'
    ? 'మీ ప్రశ్న ఇక్కడ రాయండి… (ఉదా: గ్లట్ రిస్క్ ఉంటే ఏమి చేయాలి?)'
    : 'Ask about glut risk, mandi prices, schemes, storage…'

  return (
    <div className="card">
      <h3 className="font-bold flex items-center gap-2">
        <MessageCircleQuestion size={18} className="text-primary" /> {title}
        <span className="text-xs font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full">
          RAG · knowledge base
        </span>
      </h3>
      <p className="text-xs text-muted mt-1">
        {lang === 'te'
          ? 'సమాధానాలు మా knowledge base నుంచి, sources తో సహా వస్తాయి. ఇది guarantee సలహా కాదు.'
          : 'Answers come from the CROPCAST knowledge base with sources cited. General guidance, not guaranteed advice.'}
      </p>
      <div className="flex flex-wrap gap-2 mt-3">
        {SUGGESTIONS[lang].map(s => (
          <button key={s} onClick={() => { setQuestion(s); ask(s) }}
            className="text-xs font-semibold bg-emerald-50 hover:bg-emerald-100 text-emerald-900 px-3 py-1.5 rounded-full">
            {s}
          </button>
        ))}
      </div>
      <div className="flex gap-2 mt-3">
        <input value={question} onChange={e => setQuestion(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter') ask(question) }}
          placeholder={placeholder}
          className="flex-1 border border-emerald-900/15 rounded-xl px-3 py-2 text-sm outline-none focus:border-primary" />
        <button onClick={() => ask(question)} disabled={loading}
          className="btn !px-4 disabled:opacity-50">
          <Send size={15} /> {loading ? '…' : lang === 'te' ? 'అడగండి' : 'Ask'}
        </button>
      </div>
      {err && <p className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-xl px-3 py-2 mt-3">{err}</p>}
      {result && (
        <div className="mt-4 space-y-3">
          <div className="bg-[#F8FAF7] border border-emerald-900/10 rounded-xl px-4 py-3">
            <p className="text-sm whitespace-pre-wrap">{result.answer}</p>
            <p className="text-[11px] text-muted mt-2">
              Mode: <b>{result.mode}</b>{result.provider ? ` (${result.provider})` : ''} — {result.mode_note}
            </p>
          </div>
          {result.citations.length > 0 && (
            <div>
              <p className="text-xs font-bold text-muted flex items-center gap-1">
                <BookOpen size={13} /> {lang === 'te' ? 'Sources' : 'Sources'}
              </p>
              <ul className="text-xs text-muted mt-1 space-y-0.5">
                {result.citations.map(c => (
                  <li key={c.n}>[{c.n}] {c.doc_title} — {c.section}</li>
                ))}
              </ul>
            </div>
          )}
          <p className="text-[11px] text-muted italic">{result.disclaimer}</p>
        </div>
      )}
    </div>
  )
}
