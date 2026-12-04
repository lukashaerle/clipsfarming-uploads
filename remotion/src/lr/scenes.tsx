import React from 'react';
import {C, FONT} from '../motiv/theme';
import {Chip, clamp, Glow, lerp, pop, seg, smooth, Tx} from '../motiv/kit';
import type {ChipItem, Graphic} from './spec';

// The graphic kit. Every graphic lives in the band between the headline and the figure:
// x 70-1010, y 560-1180. lt = seconds since the scene started, dur = length of the scene.

export const BAND = {x0: 70, x1: 1010, y0: 560, y1: 1180};

/** German number format with a fixed number of decimals */
export const num = (v: number, decimals = 0) =>
  v.toLocaleString('de-DE', {minimumFractionDigits: decimals, maximumFractionDigits: decimals});

/** grow over the first part of a scene, but never slower than its length allows */
const grow = (lt: number, dur: number, start = 0.35, len = 1.6) => smooth(seg(lt, start, start + Math.min(len, Math.max(0.6, dur * 0.45))));

const ChipStack: React.FC<{items: ChipItem[]; lt: number; y0: number; start: number}> = ({items, lt, y0, start}) => (
  <g>
    {items.map((c, i) => (
      <Chip key={i} x={170} y={y0 + i * 96} w={740} label={c.label} value={c.value} color={c.hi ? C.you : C.phone} a={pop(lt, start + i * 0.45, 0.26)} />
    ))}
  </g>
);

const Counter: React.FC<{g: Extract<Graphic, {kind: 'counter'}>; lt: number; dur: number; kt?: number}> = ({g, lt, dur, kt}) => {
  // punch style (kt given): the number arrives exactly when it is spoken
  const u = kt !== undefined ? smooth(seg(lt, 0.05, Math.max(0.5, kt))) : grow(lt, dur, 0.25, 1.4);
  const v = lerp(g.from ?? 0, g.to, u);
  const text = `${g.prefix ?? ''}${num(v, g.decimals ?? 0)}${g.suffix ?? ''}`;
  const size = Math.min(320, 1500 / Math.max(3, text.length));
  const chips = g.chips ?? [];
  const cy = chips.length ? 800 : 880;
  return (
    <g>
      <Glow x={540} y={cy - size * 0.3} r={430} a={0.35 * smooth(seg(lt, 0.2, 0.9))} />
      <g opacity={smooth(seg(lt, 0.15, 0.6))}>
        <Tx x={540} y={cy} size={size} fill={C.you} ls={-4}>
          {text}
        </Tx>
        <Tx x={540} y={cy + 96} size={68} fill={C.ink} ls={8}>
          {g.unit.toUpperCase()}
        </Tx>
      </g>
      <ChipStack items={chips} lt={lt} y0={cy + 150} start={1.3} />
    </g>
  );
};

const Bars: React.FC<{g: Extract<Graphic, {kind: 'bars'}>; lt: number; dur: number}> = ({g, lt, dur}) => {
  const max = Math.max(...g.bars.map((b) => b.value));
  const rows = g.bars.length;
  const gap = Math.min(150, 560 / rows);
  const y0 = BAND.y0 + (BAND.y1 - BAND.y0 - gap * (rows - 1)) / 2 - 20;
  return (
    <g>
      {g.bars.map((b, i) => {
        const u = smooth(seg(lt, 0.3 + i * 0.35, 0.3 + i * 0.35 + Math.min(1.2, dur * 0.3)));
        const w = 780 * (b.value / max) * u;
        const y = y0 + i * gap;
        const col = b.hi ? C.you : C.phone;
        return (
          <g key={i} opacity={smooth(seg(lt, 0.2 + i * 0.35, 0.6 + i * 0.35))}>
            <Tx x={110} y={y - 22} size={40} fill={C.dim} anchor="start" weight={600} ls={3}>
              {b.label.toUpperCase()}
            </Tx>
            <rect x={110} y={y} width={780} height={56} rx={16} fill={C.cell} />
            <rect x={110} y={y} width={Math.max(56, w)} height={56} rx={16} fill={col} opacity={u > 0 ? 1 : 0} />
            <Tx x={Math.min(110 + Math.max(56, w) + 20, 900)} y={y + 44} size={46} fill={b.hi ? C.ink : C.dim} anchor="start">
              {`${num(b.value * u, g.decimals ?? 0)} ${g.unit}`}
            </Tx>
          </g>
        );
      })}
    </g>
  );
};

const Grid: React.FC<{g: Extract<Graphic, {kind: 'grid'}>; lt: number; dur: number}> = ({g, lt, dur}) => {
  const cols = g.cols ?? Math.ceil(Math.sqrt(g.total * 1.4));
  const rowsN = Math.ceil(g.total / cols);
  const cell = Math.min(860 / cols, 470 / rowsN);
  const x0 = 540 - (cols * cell) / 2 + cell / 2;
  const y0 = 690;
  const fillU = clamp(seg(lt, 0.5, 0.5 + Math.min(2.4, dur * 0.55)));
  // `gone`: all cells are lit at once and then go out from the first one (days running out)
  const out = (g.gone ?? 0) * clamp(seg(lt, 0.4, 0.4 + Math.min(1.8, dur * 0.5)));
  const lit = g.gone ? g.hi : g.hi * fillU;
  return (
    <g>
      <Tx x={110} y={620} size={44} fill={C.dim} anchor="start" weight={600} ls={3} opacity={smooth(seg(lt, 0.1, 0.5))}>
        <tspan fill={C.you}>{num(Math.round(lit - out))}</tspan> {(g.hiLabel ?? `von ${num(g.total)}`).toUpperCase()}
      </Tx>
      {Array.from({length: g.total}, (_, i) => {
        const r = Math.floor(i / cols);
        const on = clamp(lit - i) * (1 - clamp(out - i));
        const a = smooth(seg(lt, r * 0.015, 0.35 + r * 0.015));
        return <circle key={i} cx={x0 + (i % cols) * cell} cy={y0 + r * cell} r={cell * lerp(0.32, 0.46, on)} fill={on > 0 ? C.you : C.grey} opacity={a * (on > 0 ? lerp(0.5, 1, on) : 0.35)} />;
      })}
      <Tx x={970} y={620} size={40} fill={C.dim} anchor="end" weight={600} ls={4} opacity={smooth(seg(lt, 0.6, 1.1))}>
        {g.label.toUpperCase()}
      </Tx>
    </g>
  );
};

const Ring: React.FC<{g: Extract<Graphic, {kind: 'ring'}>; lt: number; dur: number}> = ({g, lt, dur}) => {
  const u = grow(lt, dur, 0.35, 1.8);
  const R = 200;
  const cx = 540;
  const cy = g.chips?.length ? 800 : 860;
  const circ = 2 * Math.PI * R;
  return (
    <g>
      <Glow x={cx} y={cy} r={380} a={0.3} />
      <circle cx={cx} cy={cy} r={R} fill="none" stroke={C.cell} strokeWidth={70} />
      <circle cx={cx} cy={cy} r={R} fill="none" stroke={C.you} strokeWidth={70} strokeDasharray={`${(circ * g.percent * u) / 100} ${circ}`} transform={`rotate(-90 ${cx} ${cy})`} />
      <Tx x={cx} y={cy + 45} size={g.center.length > 5 ? 96 : 130} fill={C.ink}>
        {g.center}
      </Tx>
      <ChipStack items={g.chips ?? []} lt={lt} y0={cy + 290} start={1.4} />
    </g>
  );
};

const Clock: React.FC<{g: Extract<Graphic, {kind: 'clock'}>; lt: number; dur: number}> = ({g, lt, dur}) => {
  const n = g.times.length;
  const step = Math.min(0.7, (dur * 0.6) / n);
  const slotW = 760 / Math.max(1, n - 1);
  return (
    <g>
      {g.times.map((t, i) => {
        const a = pop(lt, 0.3 + i * step, 0.24);
        const last = i === n - 1;
        return (
          <g key={i} opacity={a}>
            <Tx x={540} y={720} size={last ? 230 : 230} fill={last ? C.you : C.ink} opacity={last || lt < 0.3 + (i + 1) * step ? 1 : 0}>
              {t}
            </Tx>
          </g>
        );
      })}
      <g>
        {g.times.slice(1).map((_, i) => {
          const u = smooth(seg(lt, 0.3 + (i + 1) * step - step * 0.8, 0.3 + (i + 1) * step));
          return <rect key={i} x={160 + i * slotW + 6} y={860} width={(slotW - 12) * u} height={70} rx={14} fill={C.you} opacity={0.85} />;
        })}
        {g.times.slice(1).map((_, i) => (
          <rect key={`b${i}`} x={160 + i * slotW + 6} y={860} width={slotW - 12} height={70} rx={14} fill="none" stroke={C.cell} strokeWidth={4} />
        ))}
      </g>
      <Tx x={540} y={1040} size={78} fill={C.ink} ls={6} opacity={smooth(seg(lt, 0.3 + n * step, 0.7 + n * step))}>
        {g.total.toUpperCase()}
      </Tx>
    </g>
  );
};

const Blocks: React.FC<{g: Extract<Graphic, {kind: 'blocks'}>; lt: number}> = ({g, lt}) => {
  const n = g.n;
  const perRow = Math.min(n, 6);
  const rowsN = Math.ceil(n / perRow);
  const size = Math.min(140, 820 / perRow - 20);
  const gap = 20;
  const x0 = 540 - (perRow * (size + gap) - gap) / 2;
  const y0 = 820 - (rowsN * (size + gap)) / 2;
  return (
    <g>
      {Array.from({length: n}, (_, i) => {
        const a = pop(lt, 0.2 + i * Math.min(0.15, 1.5 / n), 0.24);
        const hi = i < (g.hi ?? 0);
        const x = x0 + (i % perRow) * (size + gap);
        const y = y0 + Math.floor(i / perRow) * (size + gap);
        return (
          <g key={i} opacity={a} transform={`translate(${x + size / 2} ${y + size / 2}) scale(${lerp(0.85, 1, a)}) translate(${-size / 2} ${-size / 2})`}>
            <rect width={size} height={size} rx={size * 0.2} fill={hi ? C.you : C.cell} />
            <Tx x={size / 2} y={size * 0.62} size={size * 0.34} fill={hi ? C.onBlock : C.dim}>
              {g.label}
            </Tx>
          </g>
        );
      })}
      {g.caption ? (
        <Tx x={540} y={y0 + rowsN * (size + gap) + 50} size={42} fill={C.dim} weight={600} ls={4} opacity={smooth(seg(lt, 0.8, 1.3))}>
          {g.caption.toUpperCase()}
        </Tx>
      ) : null}
    </g>
  );
};

const Timeline: React.FC<{g: Extract<Graphic, {kind: 'timeline'}>; lt: number; dur: number}> = ({g, lt, dur}) => {
  const X = (v: number) => 120 + ((v - g.from) / (g.to - g.from)) * 840;
  const y = 880;
  const draw = smooth(seg(lt, 0.2, 1.0));
  const hiU = grow(lt, dur, 0.9, 1.4);
  return (
    <g>
      <line x1={120} y1={y} x2={120 + 840 * draw} y2={y} stroke={C.line} strokeWidth={10} strokeLinecap="round" />
      {g.hiFrom !== undefined && g.hiTo !== undefined ? (
        <rect x={X(g.hiFrom)} y={y - 22} width={(X(g.hiTo) - X(g.hiFrom)) * hiU} height={44} rx={22} fill={C.you} />
      ) : null}
      {g.marks.map((m, i) => {
        const a = pop(lt, 0.5 + i * 0.3, 0.24);
        return (
          <g key={i} opacity={a}>
            <line x1={X(m.at)} y1={y - 50} x2={X(m.at)} y2={y + 50} stroke={C.ink} strokeWidth={6} strokeLinecap="round" />
            <Tx x={X(m.at)} y={y - 80} size={56} fill={C.ink}>
              {num(m.at)}
            </Tx>
            <Tx x={X(m.at)} y={y + 110} size={34} fill={C.dim} weight={600} ls={2}>
              {m.label.toUpperCase()}
            </Tx>
          </g>
        );
      })}
      <Tx x={960} y={y + 170} size={34} fill={C.dim} anchor="end" weight={600} ls={3} opacity={draw}>
        {g.unit.toUpperCase()}
      </Tx>
    </g>
  );
};

const Compare: React.FC<{g: Extract<Graphic, {kind: 'compare'}>; lt: number; kt?: number}> = ({g, lt, kt}) => {
  const side = (s: {value: string; label: string}, x: number, hi: boolean, at: number) => {
    const a = pop(lt, at, 0.28);
    const size = Math.min(200, 900 / Math.max(3, s.value.length));
    return (
      <g opacity={a}>
        {hi ? <Glow x={x} y={800} r={300} a={0.4} /> : null}
        <rect x={x - 205} y={620} width={410} height={380} rx={40} fill={C.panel} stroke={hi ? C.you : C.line} strokeWidth={hi ? 8 : 4} />
        <Tx x={x} y={830} size={size} fill={hi ? C.you : C.ink}>
          {s.value}
        </Tx>
        <Tx x={x} y={930} size={36} fill={C.dim} weight={600} ls={3}>
          {s.label.toUpperCase()}
        </Tx>
      </g>
    );
  };
  return (
    <g>
      {side(g.left, 315, g.hi === 'left', 0.3)}
      {side(g.right, 765, g.hi === 'right', kt !== undefined ? Math.max(0.35, kt - 0.12) : 1.0)}
    </g>
  );
};

const Curve: React.FC<{g: Extract<Graphic, {kind: 'curve'}>; lt: number; dur: number}> = ({g, lt, dur}) => {
  const u = clamp(seg(lt, 0.3, 0.3 + Math.min(2.6, dur * 0.6)));
  const maxV = Math.pow(g.base, g.days);
  const X = (d: number) => 130 + (d / g.days) * 820;
  const Y = (v: number) => 1120 - (v / maxV) * 520;
  const pts: string[] = [];
  const pts2: string[] = [];
  const shown = Math.max(1, Math.round(g.days * u));
  for (let d = 0; d <= shown; d += Math.max(1, Math.round(g.days / 120))) {
    pts.push(`${X(d).toFixed(1)},${Y(Math.pow(g.base, d)).toFixed(1)}`);
    if (g.second) pts2.push(`${X(d).toFixed(1)},${Y(Math.pow(g.second, d) * 1).toFixed(1)}`);
  }
  const cur = Math.pow(g.base, shown);
  return (
    <g>
      <line x1={130} y1={1120} x2={950} y2={1120} stroke={C.line} strokeWidth={5} />
      <line x1={130} y1={1120} x2={130} y2={590} stroke={C.line} strokeWidth={5} />
      {g.second ? <polyline points={pts2.join(' ')} fill="none" stroke={C.phone} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" /> : null}
      <polyline points={pts.join(' ')} fill="none" stroke={C.you} strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" />
      {(g.marks ?? []).map((d, i) =>
        shown >= d ? (
          <g key={i} opacity={pop(lt, 0.3 + (d / g.days) * Math.min(2.6, dur * 0.6), 0.2)}>
            <circle cx={X(d)} cy={Y(Math.pow(g.base, d))} r={14} fill={C.ink} />
            <Tx x={X(d) - 18} y={Y(Math.pow(g.base, d)) - 30} size={40} fill={C.ink} anchor="end">
              {`×${num(Math.pow(g.base, d), 1)}`}
            </Tx>
          </g>
        ) : null,
      )}
      <Tx x={950} y={600} size={96} fill={C.you} anchor="end">
        {`×${num(cur, 1)}`}
      </Tx>
      <Tx x={950} y={1180} size={36} fill={C.dim} anchor="end" weight={600} ls={3}>
        {`TAG ${num(shown)} · ${g.label.toUpperCase()}`}
      </Tx>
    </g>
  );
};

const Statement: React.FC<{g: Extract<Graphic, {kind: 'statement'}>; lt: number}> = ({g, lt}) => {
  const n = g.lines.length;
  const size = Math.min(210, 2050 / Math.max(...g.lines.map((l) => l.replace(/\*/g, '').length)));
  const y0 = 860 - ((n - 1) * size * 0.95) / 2;
  return (
    <g>
      <Glow x={540} y={y0} r={560} a={0.45 * smooth(seg(lt, 0.1, 0.8))} />
      {g.lines.map((l, i) => {
        const a = smooth(seg(lt, 0.1 + i * 0.25, 0.65 + i * 0.25));
        const parts = l.split(/(\*[^*]+\*)/).filter(Boolean);
        return (
          <g key={i} transform={`translate(540 ${y0 + i * size * 0.95}) scale(${lerp(0.94, 1, a)})`} opacity={a}>
            <text x={0} y={0} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={size} fill={C.ink}>
              {parts.map((p, k) => (p.startsWith('*') ? <tspan key={k} fill={C.you}>{p.slice(1, -1).toUpperCase()}</tspan> : <tspan key={k}>{p.toUpperCase()}</tspan>))}
            </text>
          </g>
        );
      })}
      {g.chip ? <Chip x={130} y={y0 + n * size * 0.95 + 10} w={820} value={g.chip.toUpperCase()} a={pop(lt, 1.0, 0.3)} vs={36} h={84} /> : null}
    </g>
  );
};

/** Bars that grow from scene to scene (punch style). `kt` = the moment (in lt) the newest bar starts to grow,
 *  which is when its number is spoken. The scale is the same in every scene, so the chart stands still across the cuts. */
const Rise: React.FC<{g: Extract<Graphic, {kind: 'rise'}>; lt: number; kt?: number}> = ({g, lt, kt = 0.9}) => {
  const n = g.bars.length;
  const vmax = Math.max(...g.bars.map((b) => b.value), g.limit?.value ?? 0);
  const X0 = 120;
  const X1 = 960;
  const YB = 1076;
  const H = 430;
  const slot = (X1 - X0) / n;
  const bw = Math.min(118, slot * 0.7);
  const Y = (v: number) => YB - (v / vmax) * H;
  const shown = Math.min(n, Math.max(1, g.show));
  const u = 1 - Math.pow(1 - clamp(seg(lt, kt - 0.15, kt + 0.55)), 3);
  const first = shown === 1 ? smooth(seg(lt, 0, 0.3)) : 1;
  const newest = g.bars[shown - 1];
  const over = g.limit ? clamp((newest.value * u - g.limit.value) / Math.max(1e-6, newest.value - g.limit.value)) : 0;
  const broke = g.limit && newest.value > g.limit.value ? over : 0;
  const bigW = `${num(newest.value)} ${g.unit}`.length * 0.46 * 104;
  // Where the limit is named: on the line at the left, or at the right, wherever no bar (with its value label) of the
  // whole chart reaches the line; if both ends are taken, as a legend under the title. Decided for all bars at once,
  // so the label stays where it is from scene to scene.
  const yLim = g.limit ? Y(g.limit.value) : 0;
  const limW = g.limit ? g.limit.label.length * (0.46 * 36 + 3) : 0;
  const taken = (x0: number, x1: number) =>
    g.bars.some((b, i) => {
      const x = X0 + i * slot + (slot - bw) / 2;
      return x < x1 && x + bw > x0 && YB - Math.max(12, (b.value / vmax) * H) - 110 < yLim + 6;
    });
  const limSide = !g.limit ? 'none' : !taken(X0, X0 + limW) ? 'left' : !taken(X1 - limW, X1) ? 'right' : 'legend';
  const limCol = broke > 0 ? C.ink : C.dim;
  // value labels carry an outline in the background colour, so the dashed limit line never strikes through a number
  const label = (x: number, y: number, size: number, fill: string, opacity: number, text: string, ls = 1) => (
    <text x={x} y={y} fontFamily={FONT} fontWeight={800} fontSize={size} fill={fill} textAnchor="middle" letterSpacing={ls} opacity={opacity} stroke={C.bg0} strokeWidth={size > 60 ? 14 : 10} strokeLinejoin="round" paintOrder="stroke" style={{fontVariantNumeric: 'tabular-nums'}}>
      {text}
    </text>
  );
  return (
    <g opacity={first}>
      <Tx x={X0} y={606} size={48} fill={C.dim} anchor="start" weight={600} ls={4}>
        {(g.title ?? `${g.unit} pro Tag`).toUpperCase()}
      </Tx>
      <line x1={X0} y1={YB} x2={X1} y2={YB} stroke={C.line} strokeWidth={5} strokeLinecap="round" />
      {g.limit ? (
        <g>
          <line x1={X0} y1={Y(g.limit.value)} x2={X1} y2={Y(g.limit.value)} stroke={broke > 0 ? C.ink : C.grey} strokeWidth={broke > 0 ? 6 : 4} strokeDasharray="14 12" strokeLinecap="round" />
          {limSide === 'legend' ? (
            <g>
              <line x1={X0} y1={640} x2={X0 + 58} y2={640} stroke={limCol} strokeWidth={4} strokeDasharray="14 12" strokeLinecap="round" />
              <Tx x={X0 + 76} y={652} size={36} fill={limCol} anchor="start" weight={600} ls={3}>
                {g.limit.label.toUpperCase()}
              </Tx>
            </g>
          ) : (
            <Tx x={limSide === 'left' ? X0 : X1} y={yLim - 18} size={36} fill={limCol} anchor={limSide === 'left' ? 'start' : 'end'} weight={600} ls={3}>
              {g.limit.label.toUpperCase()}
            </Tx>
          )}
        </g>
      ) : null}
      {g.bars.map((b, i) => (
        <Tx key={`l${i}`} x={X0 + i * slot + slot / 2} y={YB + 52} size={32} fill={i === shown - 1 ? C.ink : C.dim} weight={600} ls={1} opacity={i < shown ? 1 : 0.55}>
          {b.label.toUpperCase()}
        </Tx>
      ))}
      {g.bars.slice(0, shown).map((b, i) => {
        const last = i === shown - 1;
        const v = last ? b.value * u : b.value;
        const h = Math.max(last ? 12 * clamp(u * 4) : 12, (v / vmax) * H);
        const x = X0 + i * slot + (slot - bw) / 2;
        const cx = x + bw / 2;
        const lim = g.limit ? Y(g.limit.value) : -1;
        return (
          <g key={i}>
            <rect x={x} y={YB - h} width={bw} height={h} rx={Math.min(14, h / 2)} fill={last ? C.you : C.ink} opacity={last ? 1 : 0.82} />
            {last && g.limit && YB - h < lim ? <rect x={x} y={YB - h} width={bw} height={lim - (YB - h)} rx={Math.min(14, (lim - (YB - h)) / 2)} fill={C.ink} /> : null}
            {last
              ? // the large label stays inside the chart even over the outermost bars
                label(Math.max(X0 + bigW / 2, Math.min(cx, X1 + 40 - bigW / 2)), YB - h - 24, 104, C.you, clamp(u * 5), `${num(Math.round(v))} ${g.unit}`, -1)
              : label(cx, YB - h - 14, 46, C.ink, 0.85, `${num(b.value)} ${g.unit}`)}
          </g>
        );
      })}
    </g>
  );
};

// ---- objects that build the calculation in the picture (rules version 2, December 2026) ----
// They change on screen: pages tear off, strokes are drawn, a ring runs out. The change lands on the key word.

/** progress of an object from the cut to the key word (punch style), else over the first part of the scene */
const toKey = (lt: number, dur: number, kt?: number) => (kt !== undefined ? smooth(seg(lt, 0.1, Math.max(0.55, kt))) : grow(lt, dur, 0.25, 1.4));

const Flip: React.FC<{g: Extract<Graphic, {kind: 'flip'}>; lt: number; dur: number; kt?: number}> = ({g, lt, dur, kt}) => {
  const n = Math.max(1, Math.min(12, Math.abs(Math.round(g.to - g.from))));
  const val = (k: number) => Math.round(g.from + ((g.to - g.from) * k) / n);
  const pos = toKey(lt, dur, kt) * n;
  const under = val(Math.min(n, Math.ceil(pos - 1e-6)));
  const tearing = pos < n - 1e-6 ? Math.floor(pos) : -1;
  const p = pos - Math.floor(pos);
  const X = 260;
  const W = 560;
  const TOP = 590;
  const BIND = 104;
  const H = 470;
  const PT = TOP + BIND;
  const page = (v: number) => {
    const text = num(v);
    const size = Math.min(290, 470 / Math.max(1.6, text.length * 0.6));
    return (
      <g>
        <rect x={X} y={PT} width={W} height={H - BIND} rx={18} fill={C.ink} />
        <Tx x={X + W / 2} y={PT + (H - BIND) / 2 + size * 0.36} size={size} fill={C.bg0} ls={-3}>
          {text}
        </Tx>
      </g>
    );
  };
  const a = smooth(seg(lt, 0, 0.25));
  return (
    <g opacity={a}>
      <Glow x={540} y={TOP + H / 2} r={420} a={0.25} />
      {/* the block: two pages showing underneath, the binding on top */}
      <rect x={X + 10} y={PT + 18} width={W - 20} height={H - BIND} rx={18} fill={C.dim} opacity={0.55} />
      <rect x={X + 5} y={PT + 9} width={W - 10} height={H - BIND} rx={18} fill={C.dim} opacity={0.8} />
      {page(under)}
      {tearing >= 0 ? (
        <g opacity={1 - p} transform={`translate(${X + W / 2} ${PT}) rotate(${-14 * p}) translate(${-(X + W / 2)} ${-PT - 260 * p * p})`}>
          {page(val(tearing))}
        </g>
      ) : null}
      <rect x={X} y={TOP} width={W} height={BIND} rx={18} fill={C.you} />
      <rect x={X} y={TOP + BIND - 26} width={W} height={26} fill={C.you} />
      {[0.25, 0.75].map((f) => (
        <circle key={f} cx={X + W * f} cy={TOP + 24} r={11} fill={C.bg0} />
      ))}
      <Tx x={X + W / 2} y={TOP + 80} size={48} fill={C.bg0} ls={10}>
        {(g.top ?? 'TAG').toUpperCase()}
      </Tx>
      <Tx x={540} y={TOP + H + 92} size={64} fill={C.ink} ls={8}>
        {g.unit.toUpperCase()}
      </Tx>
    </g>
  );
};

const Tally: React.FC<{g: Extract<Graphic, {kind: 'tally'}>; lt: number; dur: number; kt?: number}> = ({g, lt, dur, kt}) => {
  const from = g.from ?? 0;
  const d = from + (g.to - from) * toKey(lt, dur, kt);
  const drawn = Math.min(40, d);
  const full = Math.floor(drawn);
  const part = drawn - full;
  // hand-drawn: every stroke leans a little differently, the same in every frame
  const jit = (i: number, k: number) => Math.sin(i * 12.9898 + k * 78.233) * 7;
  // the sheet is as wide as the groups it will hold (at most 4 per row), centred
  const perRow = Math.max(1, Math.min(4, Math.ceil(Math.min(40, Math.max(g.to, from)) / 5)));
  const PW = perRow * 196 + 76;
  const PX = 540 - PW / 2;
  const stroke = (i: number) => {
    const gi = Math.floor(i / 5);
    const j = i % 5;
    const gx = PX + 58 + (gi % 4) * 196;
    const gy = 640 + Math.floor(gi / 4) * 196;
    if (j < 4) return {x1: gx + j * 34 + jit(i, 1), y1: gy + jit(i, 2) * 0.6, x2: gx + j * 34 + jit(i, 3), y2: gy + 140 + jit(i, 4) * 0.6};
    return {x1: gx - 18, y1: gy + 116 + jit(i, 5), x2: gx + 3 * 34 + 18, y2: gy + 24 + jit(i, 6)};
  };
  const lines = [];
  for (let i = 0; i < Math.min(40, Math.ceil(drawn)); i++) {
    const s = stroke(i);
    const f = i < full ? 1 : part;
    const newest = i === Math.ceil(drawn) - 1;
    lines.push(<line key={i} x1={s.x1} y1={s.y1} x2={s.x1 + (s.x2 - s.x1) * f} y2={s.y1 + (s.y2 - s.y1) * f} stroke={newest ? C.you : C.ink} strokeWidth={13} strokeLinecap="round" />);
  }
  const a = smooth(seg(lt, 0, 0.25));
  return (
    <g opacity={a}>
      <rect x={PX} y={600} width={PW} height={Math.floor((Math.max(1, Math.ceil(Math.min(40, g.to) / 20))) * 196) + 50} rx={26} fill={C.panel} stroke={C.line} strokeWidth={4} />
      {lines}
      <Tx x={540} y={1150} size={92} fill={C.you} ls={-1}>
        {`${num(Math.round(d))} ${g.unit.toUpperCase()}`}
      </Tx>
    </g>
  );
};

const Countdown: React.FC<{g: Extract<Graphic, {kind: 'countdown'}>; lt: number; dur: number}> = ({g, lt, dur}) => {
  // seconds of the scene (the graphics run on a clock 1.5 times as fast, from 0.22): the digits follow real time
  const raw = (lt - 0.22) / 1.5;
  const len = (dur - 0.22) / 1.5;
  const from = g.from ?? 3;
  const step = countdownStep(len, from);
  const k = Math.floor((raw - 0.15) / step);
  const done = k >= from;
  const digit = done ? (g.then ?? '?') : String(from - Math.max(0, k));
  const left = done ? 0 : 1 - clamp((raw - 0.15) / (step * from));
  const local = done ? raw - 0.15 - step * from : (raw - 0.15) - Math.max(0, k) * step;
  const bump = 1 + 0.14 * (1 - smooth(clamp(local / 0.18)));
  const R = 230;
  const CY = 860;
  const circ = 2 * Math.PI * R;
  return (
    <g>
      <circle cx={540} cy={CY} r={R} fill="none" stroke={C.line} strokeWidth={26} />
      <circle cx={540} cy={CY} r={R} fill="none" stroke={C.you} strokeWidth={26} strokeLinecap="round" strokeDasharray={`${circ * left} ${circ}`} transform={`rotate(-90 540 ${CY})`} />
      <g transform={`translate(540 ${CY}) scale(${bump}) translate(-540 ${-CY})`}>
        <Tx x={540} y={CY + 110} size={300} fill={done ? C.you : C.ink} ls={-4}>
          {digit}
        </Tx>
      </g>
    </g>
  );
};

/** seconds between the digits of a countdown scene of `len` seconds (also used for its ticks in build_audio.py) */
export const countdownStep = (len: number, from: number) => Math.max(0.45, Math.min(0.9, (len - 0.6) / Math.max(1, from)));

export const GraphicLayer: React.FC<{g: Graphic; lt: number; dur: number; kt?: number}> = ({g, lt, dur, kt}) => {
  switch (g.kind) {
    case 'counter':
      return <Counter g={g} lt={lt} dur={dur} kt={kt} />;
    case 'bars':
      return <Bars g={g} lt={lt} dur={dur} />;
    case 'grid':
      return <Grid g={g} lt={lt} dur={dur} />;
    case 'ring':
      return <Ring g={g} lt={lt} dur={dur} />;
    case 'clock':
      return <Clock g={g} lt={lt} dur={dur} />;
    case 'blocks':
      return <Blocks g={g} lt={lt} />;
    case 'timeline':
      return <Timeline g={g} lt={lt} dur={dur} />;
    case 'compare':
      return <Compare g={g} lt={lt} kt={kt} />;
    case 'chips':
      return <ChipStack items={g.items} lt={lt} y0={700} start={0.3} />;
    case 'curve':
      return <Curve g={g} lt={lt} dur={dur} />;
    case 'statement':
      return <Statement g={g} lt={lt} />;
    case 'rise':
      return <Rise g={g} lt={lt} kt={kt} />;
    case 'flip':
      return <Flip g={g} lt={lt} dur={dur} kt={kt} />;
    case 'tally':
      return <Tally g={g} lt={lt} dur={dur} kt={kt} />;
    case 'countdown':
      return <Countdown g={g} lt={lt} dur={dur} />;
    default:
      return null;
  }
};
