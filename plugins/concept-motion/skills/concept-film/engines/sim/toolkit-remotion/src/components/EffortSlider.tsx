import React from 'react';
import {C, clamp01, F, LEVELS} from '../lib';

export const EffortSlider: React.FC<{
  x: number;
  y: number;
  w: number;
  e: number;
  trail: number[];
  vel: number;
  opacity: number;
  headerOpacity?: number;
  labels?: readonly string[];
}> = ({x, y, w, e, trail, vel, opacity, headerOpacity = 1, labels = LEVELS}) => {
  const ec = clamp01(e);
  const n = labels.length - 1;
  const nearest = Math.round(ec * n);
  const stretch = Math.min(0.55, Math.abs(vel) * 16);
  const knob = 36;
  const knobX = e * w;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: 0, opacity}}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: -58,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'baseline',
          fontFamily: F.mono,
          opacity: headerOpacity,
        }}
      >
        <span style={{fontSize: 15, letterSpacing: '0.26em', color: C.muted}}>EFFORT</span>
        <span style={{fontSize: 18, color: C.fgDim}}>
          /effort <span style={{color: C.accent}}>{labels[nearest]}</span>
        </span>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          width: w,
          top: -3,
          height: 6,
          borderRadius: 3,
          background: 'rgba(230,237,245,0.10)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: 0,
          width: Math.max(0, knobX),
          top: -3,
          height: 6,
          borderRadius: 3,
          background: `linear-gradient(90deg, rgba(69,184,255,0.35), ${C.accent})`,
          boxShadow: `0 0 ${10 + 24 * ec}px rgba(69,184,255,${0.25 + 0.45 * ec})`,
        }}
      />

      {labels.map((label, i) => {
        const px = (i / n) * w;
        const passed = ec >= i / n - 0.02;
        const active = i === nearest;
        return (
          <React.Fragment key={label}>
            <div
              style={{
                position: 'absolute',
                left: px - 5,
                top: -5,
                width: 10,
                height: 10,
                borderRadius: 5,
                background: passed ? C.accent : 'rgba(230,237,245,0.22)',
              }}
            />
            <div
              style={{
                position: 'absolute',
                left: px,
                top: 30,
                transform: `translateX(-50%) scale(${active ? 1.08 : 1})`,
                fontFamily: F.mono,
                fontSize: 19,
                color: active ? C.fg : C.muted,
                whiteSpace: 'nowrap',
              }}
            >
              {label}
            </div>
          </React.Fragment>
        );
      })}

      {trail.map((te, i) => (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: te * w - knob / 2,
            top: -knob / 2,
            width: knob,
            height: knob,
            borderRadius: knob,
            background: C.accent,
            opacity: Math.min(0.28, Math.abs(te - e) * 6) * (1 - i / trail.length),
          }}
        />
      ))}

      <div
        style={{
          position: 'absolute',
          left: knobX - knob / 2,
          top: -knob / 2,
          width: knob,
          height: knob,
          borderRadius: knob,
          background: C.fg,
          border: `4px solid ${C.accent}`,
          boxSizing: 'border-box',
          transform: `scale(${1 + stretch}, ${1 - stretch * 0.45})`,
          boxShadow: `0 0 0 ${6 + 8 * ec}px rgba(69,184,255,${0.1 + 0.12 * ec}), 0 0 ${
            20 + 40 * ec
          }px rgba(69,184,255,${0.35 + 0.4 * ec}), 0 6px 18px rgba(0,0,0,0.5)`,
        }}
      />
    </div>
  );
};
