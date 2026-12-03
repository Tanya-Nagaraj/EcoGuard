import React from 'react'

export const NAV_ITEMS = [
  { id: 'corridor-map', label: 'Corridor Map & Alignments', short: 'Page 1' },
  { id: 'causal-did', label: 'Causal Impact vs. Association', short: 'Page 2' },
  { id: 'harmonizer', label: 'Data Harmonizer & Trace', short: 'Page 3' },
  { id: 'climate-pdf', label: 'Climate, Mitigations & PDF', short: 'Page 4' },
  { id: 'validation', label: 'Validation & Limitations', short: 'Page 5' },
]

export default function Sidebar({ activeSection, onSelectSection, isOpen, onClose }) {
  return (
    <aside
      className={`fixed inset-y-0 left-0 z-30 w-64 bg-eco-950 text-white flex flex-col border-r border-eco-800 transition-transform duration-200 lg:static lg:translate-x-0 ${
        isOpen ? 'translate-x-0' : '-translate-x-full'
      }`}
    >
      <div className="px-5 py-4 border-b border-eco-800 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-eco-600 flex items-center justify-center font-bold text-white shadow">
            EG
          </div>
          <div>
            <div className="font-bold text-base tracking-tight text-white">EcoGuard AI</div>
            <div className="text-[11px] text-eco-300">AI 07 · Infrastructure Impact</div>
          </div>
        </div>
        <button
          onClick={onClose}
          className="lg:hidden text-eco-300 hover:text-white text-sm px-2 py-1"
        >
          ✕
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1.5">
        {NAV_ITEMS.map((item) => {
          const active = activeSection === item.id
          return (
            <button
              key={item.id}
              onClick={() => {
                onSelectSection(item.id)
                onClose?.()
              }}
              className={`w-full flex flex-col px-3.5 py-2.5 rounded-lg text-left transition-colors ${
                active
                  ? 'bg-eco-600 text-white shadow-sm'
                  : 'text-eco-100/80 hover:bg-eco-900 hover:text-white'
              }`}
            >
              <span className="text-[10px] uppercase tracking-wider opacity-75">{item.short}</span>
              <span className="text-sm font-medium leading-snug">{item.label}</span>
            </button>
          )
        })}
      </nav>

      <div className="p-4 border-t border-eco-800 bg-eco-900/60 text-[11px] text-eco-200 leading-relaxed space-y-1">
        <div className="font-semibold text-amber-300">Synthetic / Illustrative Data</div>
        <div>Preliminary decision support only. Not a legal EIA approval.</div>
      </div>
    </aside>
  )
}
