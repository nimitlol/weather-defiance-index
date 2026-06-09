/**
 * Shared NERV-issue design tokens + keyframes.
 * Single source of truth for the dashboard and the auth/loading screens.
 */
export const C = {
  void: "#000000", panel: "#0A0A0C", orange: "#FF6600", orangeHot: "#FF5500",
  red: "#FF0033", green: "#00FF66", yellow: "#FAD02C", ink: "#F2F2F4", muted: "#8A8A93",
};

export const KEYFRAMES = `
@keyframes wdi-clock   {0%,100%{opacity:1}50%{opacity:.25}}
@keyframes wdi-blink   {0%,100%{opacity:1}50%{opacity:.12}}
@keyframes wdi-flashred{0%,100%{opacity:1;filter:drop-shadow(0 0 8px ${C.red})}50%{opacity:.4;filter:none}}
@keyframes wdi-glow    {0%,100%{filter:drop-shadow(0 0 3px rgba(255,102,0,.55))}50%{filter:drop-shadow(0 0 16px rgba(255,102,0,1))}}
@keyframes wdi-glowred {0%,100%{filter:drop-shadow(0 0 4px rgba(255,0,51,.6))}50%{filter:drop-shadow(0 0 18px rgba(255,0,51,1))}}
@keyframes wdi-heartbeat{0%,100%{transform:scale(1)}8%{transform:scale(1.28)}16%{transform:scale(1)}26%{transform:scale(1.2)}36%{transform:scale(1)}}
@keyframes wdi-scroll  {0%{transform:translateY(0)}100%{transform:translateY(-50%)}}
@keyframes wdi-fracture{0%,100%{opacity:1;transform:translate(0,0)}20%{opacity:.35;transform:translate(1.5px,-1px)}45%{opacity:1;transform:translate(-1.5px,1px)}70%{opacity:.25;transform:translate(1px,1px)}}
.wdi-clock-sep{animation:wdi-clock 1s steps(1,end) infinite}
.wdi-blink{animation:wdi-blink 1s steps(1,end) infinite}
.wdi-flashred{animation:wdi-flashred .7s steps(1,end) infinite}
.wdi-glow{animation:wdi-glow 2.4s ease-in-out infinite}
.wdi-glowred{animation:wdi-glowred .8s ease-in-out infinite}
.wdi-heartbeat{animation:wdi-heartbeat 1s ease-in-out infinite;transform-origin:center}
.wdi-track{animation:wdi-scroll 20s linear infinite}
.wdi-track:hover{animation-play-state:paused}
input[type=range].wdi-range{appearance:none;height:4px;border-radius:0;background:#1c1c22;outline:none}
input[type=range].wdi-range::-webkit-slider-thumb{appearance:none;width:14px;height:18px;background:${C.orange};cursor:pointer;box-shadow:0 0 8px ${C.orange}}
input[type=range].wdi-range::-moz-range-thumb{width:14px;height:18px;border:0;background:${C.orange};cursor:pointer;box-shadow:0 0 8px ${C.orange}}
`;
