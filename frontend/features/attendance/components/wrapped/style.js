// CSS as text: it styles the page AND travels inside every saved picture, so it cannot be a linked file.
// Rule: outside ".play" everything stands in its final state; movement only starts "from" somewhere else.
const WRAPPED_CSS = `
.w, .w * { box-sizing: border-box; margin: 0; padding: 0; }
.w { font: 500 27px/1.35 "Be Vietnam Pro", sans-serif; color: #1D1A6B; -webkit-font-smoothing: antialiased; }
.w button { font: inherit; color: inherit; border: 0; background: none; cursor: pointer; }
.w :focus-visible { outline: 4px solid #1D1A6B; outline-offset: 3px; box-shadow: 0 0 0 3px #fff; }

/* one page */
.w .s { position: relative; width: 540px; height: 960px; background: var(--bg); color: var(--fg); }
.w .art { position: absolute; inset: 0; width: 540px; height: 960px; overflow: visible; pointer-events: none; }
.w .t { position: absolute; left: 32px; width: 476px; }
.w h2.t { right: 32px; width: auto; }
.w p.t { text-wrap: balance; }
.w b { font-weight: 700; }
.w .h1, .w .h2, .w .num, .w .big, .w .mark, .w .names, .w .tag strong, .w .tag em, .w .patch b { font-family: Phudu, sans-serif; font-style: normal; }
.w .h1 { font-weight: 800; font-size: 58px; line-height: 1.04; }
.w .h2 { font-weight: 700; font-size: 42px; line-height: 1.1; text-wrap: balance; }
.w .num { font-weight: 900; line-height: .9; white-space: nowrap; }
.w .big { font-weight: 900; }
.w .mark { font-weight: 800; }
.w [data-fit] { white-space: nowrap; width: max-content; }
.w h2.t[data-fit] { width: max-content; }
.w .mid { text-align: center; }
.w .mid[data-fit] { left: 50%; transform: translateX(-50%); }
.w .row { display: flex; align-items: baseline; gap: 18px; }
.w .between { justify-content: space-between; white-space: nowrap; }
.w .cols { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.w .cols .num { display: block; margin-top: 8px; }

.w .pc { font: 700 .74em/1 "Be Vietnam Pro", sans-serif; letter-spacing: -.02em; }
.w .s-overtime .stack { color: #1D1A6B; text-shadow: 0 -.05em 0 #FFFFFF, 0 -.1em 0 #FFC400, 0 -.15em 0 #FF4B1F, 0 -.2em 0 #FFFFFF, 0 -.25em 0 #1D1A6B; }
.w .s-overtime .cross { stroke: #FF4B1F; stroke-width: 20; stroke-linecap: round; stroke-dasharray: 1; }
.w .names { font-weight: 800; font-size: 40px; }
.w .names > div { justify-self: center; }
.w .card { background: #fff; padding: 22px 26px 24px; font-size: 25px; }
.w .list { list-style: none; font-size: 24px; line-height: 1.5; }
.w .list li { display: flex; justify-content: space-between; }

/* woven garment labels */
.w .tags { display: grid; grid-template-columns: 100%; gap: 46px; }
.w .tag { height: 136px; background: #fff; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 0 36px;
  transform: rotate(var(--tilt)); border: solid var(--edge); border-width: 0 16px; outline: 2.5px dashed #1D1A6B; outline-offset: -9px; }
.w .tag span { display: block; font-size: 21px; font-weight: 700; white-space: nowrap; }
.w .tag strong { display: block; font-weight: 800; font-size: 40px; line-height: 1.15; }
.w .tag em { font-weight: 800; font-size: 32px; white-space: nowrap; }

/* the storyteller: white cloth, one red thread */
.w .big-say { font: 800 60px/1.06 Phudu, sans-serif; text-wrap: balance; }
.w .say p + p { margin-top: 22px; font-size: 29px; text-wrap: balance; }
.w .say span { display: inline-block; }
.w .tap { top: 896px; font-size: 21px; font-weight: 700; }
.w .s-ask .picks > * { box-shadow: 0 0 0 3px #1D1A6B; }
.w .mail { left: 52px; width: 436px; font-size: 23px; line-height: 1.42; }
.w .mail p { margin-top: 20px; }
.w .mail h2 { font-size: 50px; line-height: 1.3; min-height: 116px; }

/* the quiz: its buttons stand above the "next page" zone */
.w .stage.ask { z-index: 3; pointer-events: none; }
.w .picks { display: grid; gap: 16px; }
.w .picks > * { height: 84px; padding: 0 28px; display: flex; align-items: center; background: #fff; color: #1D1A6B; font: 800 38px/1 Phudu, sans-serif; outline: 2.5px dashed #1D1A6B; outline-offset: -9px; pointer-events: auto; }
.w .picks button:not(.yes, .no):hover { background: #9AD7FF; }
.w .picks button:focus-visible { outline: 4px solid #1D1A6B; outline-offset: 3px; }
.w .picks > .yes { background: #FFC400; }
.w .picks > .no { background: #FFD3E9; text-decoration: line-through 5px; }

/* the character card */
.w .flip { position: absolute; left: 70px; top: 196px; width: 400px; height: 660px; transform: rotate(-3deg); }
.w .face { position: absolute; inset: 0; backface-visibility: hidden; background: #fff; box-shadow: 0 0 0 4px #1D1A6B; }
.w .rear { transform: rotateY(180deg); }
.w .rear svg { position: absolute; inset: 14px; width: 372px; height: 632px; }
.w .front { padding: 20px; text-align: center; }
.w .pic { height: 400px; display: grid; place-items: center; outline: 2.5px dashed #1D1A6B; outline-offset: -10px; }
.w .pic svg { width: 330px; height: 350px; }
.w .front strong { display: block; margin: 20px auto 8px; font: 900 62px/1 Phudu, sans-serif; }
.w .front p { font-size: 24px; text-wrap: balance; }
.w .patch svg { width: 100%; height: 100%; }

.w .legend { list-style: none; display: grid; grid-template-columns: auto auto auto; gap: 4px 12px; justify-content: space-between; font-size: 19px; white-space: nowrap; }
.w .legend i { display: inline-block; width: 15px; height: 15px; margin-right: 6px; }
.w .place { align-items: flex-end; }
.w .place > span:first-child { font-size: 23px; line-height: 1.25; }
.w .tag em { text-align: right; line-height: 1.05; }
.w .tag small { display: block; font: 500 18px/1.3 "Be Vietnam Pro", sans-serif; }

/* the quilt of the last page */
.w .quilt { display: grid; grid-template: repeat(4, 152px) / repeat(3, 156px); gap: 8px 4px; }
.w .patch { background: var(--bg); color: var(--fg); padding: 18px 16px; display: flex; flex-direction: column; justify-content: space-between; outline: 2.5px dashed var(--fg); outline-offset: -8px; }
.w .patch span { font-size: 19px; font-weight: 700; line-height: 1.2; }
.w .patch b { font-weight: 900; font-size: 92px; line-height: .86; }

/* movement: one gesture per page */
@media (prefers-reduced-motion: no-preference) {
  .w .play .drop { animation: w-drop .8s cubic-bezier(.2, 1.3, .4, 1) .1s backwards; }
  .w .play .late { animation-delay: .3s; }
  .w .play .rise { animation: w-rise .8s cubic-bezier(.2, 1.2, .4, 1) .2s backwards; }
  .w .play .sun { animation: w-sun 1.6s cubic-bezier(.2, .8, .3, 1) backwards; }
  .w .play .turn { transform-origin: 270px 1040px; animation: w-turn 60s linear infinite; }
  .w .play .turn.back { animation-direction: reverse; }
  .w .play .win { animation: w-lights .12s steps(1) backwards; }
  .w .play .sew { animation: w-dash 2.6s ease-in-out .5s backwards; }
  .w .play .needle { animation: w-needle 2.6s ease-in-out .5s backwards; }
  .w .play .stripe { transform-box: fill-box; transform-origin: left; animation: w-wide .5s ease-out backwards; }
  .w .play .wave { animation: w-wave 6s ease-in-out infinite alternate; }
  .w .play .spin { animation: w-turn 40s linear infinite; }
  .w .play .arc { animation: w-dash 1.8s ease-in-out .3s backwards; }
  .w .play .thread { animation: w-thread .5s cubic-bezier(.2, 1.5, .4, 1) backwards; transform-box: fill-box; transform-origin: top; }
  .w .play .stack { animation: w-stack 1.1s cubic-bezier(.2, 1.2, .4, 1) .2s backwards; }
  .w .play .pop { animation: w-pop .8s cubic-bezier(.2, 1.4, .4, 1) backwards; }
  .w .play .cross { animation: w-dash .4s ease-out .8s backwards; }
  .w .play .cross.two { animation-delay: 1.2s; }
  .w .play .ply { animation: w-ply 2.2s ease-in-out .2s backwards; transform-origin: 0 420px; }
  .w .play .tape { animation: w-tape .8s cubic-bezier(.2, .9, .3, 1) backwards; }
  .w .play .pin { animation: w-pin .5s cubic-bezier(.2, 1.5, .4, 1) backwards; }
  .w .play .tag { animation: w-tag .55s cubic-bezier(.2, 1.3, .4, 1) backwards; }
  .w .play .shirt { animation: w-shirt .9s ease-out backwards; }
  .w .play .flag { transform-box: fill-box; transform-origin: top; animation: w-flag .6s cubic-bezier(.2, 1.6, .4, 1) backwards; }
  .w .play .burst { animation: w-pop 1s cubic-bezier(.1, .9, .3, 1) backwards; }
  .w .play .zip { animation: w-zip 1.1s cubic-bezier(.3, 1.25, .5, 1) .1s backwards; }
  .w .play .week { transform-box: fill-box; transform-origin: left; animation: w-wide .4s ease-out backwards; }
  .w .play .week:nth-child(even) { transform-origin: right; }
  .w .play .flip { transform-style: preserve-3d; animation: w-flip 1.3s cubic-bezier(.3, 1.2, .5, 1) .5s backwards; }
  .w .play .say span, .w .play .tap { animation: w-say .45s cubic-bezier(.2, .8, .3, 1) backwards; }
  .w .play .mail p { animation: w-say .6s cubic-bezier(.2, .8, .3, 1) backwards; }
  .w .play .tap { animation-delay: 2s; }
  .w .play .s-tell .arc { animation-duration: 2.4s; }
  .w .play .sheet { transform-box: fill-box; transform-origin: top; animation: w-sheet .8s cubic-bezier(.3, 1.4, .5, 1) .2s backwards; }
  .w .play .lift { animation: w-lift 1.2s cubic-bezier(.2, 1.2, .4, 1) .2s backwards; }
  .w .play .grow { transform-box: fill-box; transform-origin: bottom; animation: w-flag .6s cubic-bezier(.2, 1.3, .4, 1) backwards; }
  .w .play .unroll { transform-box: fill-box; transform-origin: top; animation: w-flag 1.2s cubic-bezier(.3, .9, .4, 1) .3s backwards; }
  .w .play .crowd { animation: w-crowd .8s ease-out backwards; }
  .w .play .patch { animation: w-pop .5s cubic-bezier(.2, 1.3, .4, 1) backwards; }
  .w .play .patch:nth-child(n+3) { animation-delay: .15s; }
  .w .play .patch:nth-child(n+5) { animation-delay: .3s; }
}
.w .needle { offset-distance: 100%; }
.w .sew, .w .arc, .w .cross { stroke-dashoffset: 0; }
@keyframes w-drop { from { transform: translateY(-900px); } }
@keyframes w-rise { from { transform: translateY(340px); } }
@keyframes w-sun { from { transform: translateY(520px); } }
@keyframes w-turn { to { transform: rotate(360deg); } }
@keyframes w-lights { from, to { fill: #FFC400; } }
@keyframes w-dash { from { stroke-dashoffset: 1; } }
@keyframes w-needle { from { offset-distance: 0%; } }
@keyframes w-wide { from { transform: scaleX(0); } }
@keyframes w-wave { from { transform: translateX(-26px); } to { transform: translateX(26px); } }
@keyframes w-thread { from { transform: scaleY(0); } }
@keyframes w-stack { from { text-shadow: 0 0 0 #1D1A6B, 0 0 0 #1D1A6B, 0 0 0 #1D1A6B, 0 0 0 #1D1A6B, 0 0 0 #1D1A6B; } }
@keyframes w-pop { from { transform: scale(0); } }
@keyframes w-ply { from { transform: scaleY(0); } }
@keyframes w-tape { from { transform: translateX(-1600px); } }
@keyframes w-pin { from { transform: translateY(-70px); opacity: 0; } }
@keyframes w-tag { from { transform: translateX(620px) rotate(8deg); } }
@keyframes w-shirt { 0% { transform: rotate(-26deg); } 40% { transform: rotate(16deg); } 75% { transform: rotate(-7deg); } }
@keyframes w-zip { from { transform: translateY(620px); } }
@keyframes w-flip { from { transform: perspective(1400px) rotateY(180deg) rotate(3deg); } to { transform: perspective(1400px) rotateY(0) rotate(-3deg); } }
@keyframes w-say { from { transform: translateY(26px); opacity: 0; } }
@keyframes w-sheet { from { transform: rotateX(90deg); } }
@keyframes w-lift { from { transform: translateY(190px); } }
@keyframes w-crowd { from { stroke-width: 0; } }
@keyframes w-flag { from { transform: scaleY(0); } }

/* the full-screen player (a native dialog: always above the app) */
.w dialog { position: fixed; inset: 0; width: 100%; height: 100%; max-width: none; max-height: none; border: 0; overflow: hidden; color: #1D1A6B; background: var(--bg, #FF66B3); }
.w dialog:focus { outline: none; box-shadow: none; }
.w dialog::backdrop { background: #1D1A6B; }
.w .stage { position: absolute; left: 50%; top: 50%; width: 540px; height: 960px; transform: translate(-50%, -50%) scale(var(--k)); }
.w .bar { position: absolute; z-index: 4; top: 12px; left: 50%; width: calc(540px * var(--k) - 32px); transform: translateX(-50%); display: flex; gap: 10px; color: var(--ui); }
.w .steps { flex: 1; display: flex; gap: 8px; color: var(--ui); font-size: 12px; font-weight: 700; line-height: 1.6; }
.w .steps i { display: block; position: relative; height: 6px; }
.w .steps i::before { content: ""; position: absolute; inset: 0; background: var(--ui); opacity: .25; }
.w .steps u { position: absolute; inset: 0 auto 0 0; background: var(--ui); }
.w .shut { width: 34px; height: 34px; margin-top: -8px; display: grid; place-items: center; }
.w .shut svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2.6; stroke-linecap: round; }
.w .go { position: absolute; z-index: 2; top: 0; bottom: 0; }
.w .go.prev { left: 0; width: 32%; }
.w .go.next { right: 0; width: 68%; }
.w .go:focus-visible { outline-offset: -8px; box-shadow: none; }

/* change of page: warp threads close from both sides, the next page is already dyed on them */
.w .warp { position: absolute; inset: 0; z-index: 1; display: flex; pointer-events: none; }
.w .warp i { flex: 1; margin: 0 -1px; background: var(--next); transform: translateY(-101%); animation: w-warp .42s cubic-bezier(.6, 0, .2, 1) forwards; }
.w .warp i:nth-child(even) { transform: translateY(101%); }
@keyframes w-warp { to { transform: none; } }

/* gallery */
.w .gallery { position: absolute; inset: 0; overflow-y: auto; background: #fff; padding: 84px max(20px, calc(50vw - 560px)) 60px; font-size: 18px; }
.w .gallery > h2 { font: 800 clamp(38px, 6vw, 68px)/1.04 Phudu, sans-serif; }
.w .gallery .acts { display: flex; flex-wrap: wrap; gap: 12px; margin: 22px 0 34px; }
.w .solid { background: #1D1A6B; color: #fff; padding: 14px 26px; font-weight: 700; font-size: 18px; }
.w .solid:hover { background: #FF4B1F; }
.w .solid[disabled] { background: #6F6CA8; cursor: progress; }
.w .line { padding: 11px 23px; font-weight: 700; font-size: 18px; box-shadow: inset 0 0 0 3px #1D1A6B; }
.w .line:hover { background: #9AD7FF; }
.w .thumbs { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 26px 18px; }
.w .thumbs button { display: block; text-align: left; font-size: 16px; font-weight: 700; }
.w .thumb { display: block; position: relative; aspect-ratio: 9 / 16; overflow: hidden; margin-bottom: 8px; box-shadow: 0 0 0 2px #1D1A6B; }
.w .thumb .s { position: absolute; left: 0; top: 0; transform-origin: 0 0; transform: scale(var(--k)); }
.w .thumbs button:hover .thumb { box-shadow: 0 0 0 6px #FF4B1F; }
.w .hint { position: absolute; z-index: 4; bottom: 24px; left: 50%; transform: translateX(-50%); background: #1D1A6B; color: #fff; padding: 12px 22px; font-size: 16px; font-weight: 700; white-space: nowrap; }

/* the card on the app page: create -> weaving -> open */
.w .poster { position: relative; overflow: hidden; background: #FF66B3; min-height: 380px; display: grid; align-items: center; padding: 36px clamp(22px, 5vw, 60px); container-type: inline-size; }
.w .poster svg.bg { position: absolute; right: 0; top: 0; height: 100%; width: 56%; }
.w .poster .txt { position: relative; max-width: 350px; font-size: 18px; }
.w .poster h2 { font: 900 60px/.98 Phudu, sans-serif; margin-bottom: 14px; }
.w .poster .acts { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 24px; }
.w .loom { position: relative; width: 100%; }
.w .loom svg { display: block; width: 100%; height: 210px; }
.w .loom h2 { font-size: 44px; margin-bottom: 6px; }
.w .loom p { font-size: 18px; margin-bottom: 20px; }
@container (max-width: 640px) { .w .poster svg.bg { opacity: 0; } }
`;
