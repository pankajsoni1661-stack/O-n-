// Decorative stationery around the workspace heading.
export function Plane() {
  return <svg className="plane" viewBox="0 0 228 148" aria-hidden="true" fill="none" strokeLinecap="round" strokeLinejoin="round">
    <path d="M-6 123C34 150 104 116 79 98C58 83 49 129 95 118Q116 114 138 80" stroke="#668aff" strokeWidth="2" strokeDasharray="5 6"/>
    <g transform="rotate(-8 159 63)" stroke="#244ed1" strokeWidth="2.2">
      <path d="M98 48L214 14L166 103L142 71Z" fill="#a7c6ff"/>
      <path d="M134 64L214 14L144 74L131 91Z" fill="#315fea"/>
      <path d="M131 91L144 72L154 81Z" fill="#183da8"/>
      <path d="M98 48L214 14L134 64Z" fill="#d5e5ff"/>
      <path d="M144 72L214 14L166 103Z" fill="#6996ff"/>
      <path d="M104 48L200 19M148 72L205 23" stroke="white" strokeWidth="1.5"/>
    </g>
    <path d="M75 38L60 30M87 27L80 12M97 22L98 13" stroke="#4d72f4" strokeWidth="2.5"/>
  </svg>
}

export function Notes() {
  return <svg className="notes" viewBox="0 0 190 154" fill="none" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <g transform="rotate(10 87 80)" strokeWidth="2" stroke="#335acc">
      <rect x="42" y="35" width="83" height="106" rx="7" fill="#acc8ff" transform="rotate(5 84 88)"/>
      <path d="M36 37Q36 30 43 30H99L119 50V128Q119 135 112 135H43Q36 135 36 128Z" fill="#fff"/>
      <path d="M99 30V45Q99 50 104 50H119" fill="#c2d8ff"/>
      <path d="M51 49H80M51 55H72" strokeWidth="3.4" stroke="#486ef2"/>
      <path d="M71 74H104M71 94H97M71 114H88" stroke="#88a8f8" strokeWidth="3.5"/>
      {[69,89,109].map(y=><g key={y} transform={`translate(51 ${y})`}>
        <rect width="11" height="11" rx="2" fill="#e0ebff" stroke="#7097ff" strokeWidth="1.4"/>
        <path d="M2 4L5 8L13 -2" strokeWidth="2.5"/>
      </g>)}
    </g>
    <g transform="translate(144 59) rotate(36)" stroke="#263f91" strokeWidth="2">
      <rect width="16" height="62" rx="3" fill="#ffcb6b"/>
      <path d="M0 62L8 80L16 62Z" fill="#fff5dc"/>
      <path d="M5 74L8 80L11 74Z" fill="#263f91"/>
      <path d="M0 11H16V4Q16 0 12 0H4Q0 0 0 4Z" fill="#ff9283"/>
      <path d="M10 16V59" stroke="#ea9537" strokeWidth="3"/>
      <path d="M0 15H16V10H0Z" fill="#fff"/>
    </g>
    <path d="M148 25L154 10M159 35L174 27M163 47L176 48" stroke="#5177fb" strokeWidth="2.7"/>
  </svg>
}
