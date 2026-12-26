import React from 'react';
import {AbsoluteFill, useVideoConfig} from 'remotion';
import {C, clamp01} from '../lib';

/**
 * Masked line/word reveal. `k` 0→1 slides the content up into view,
 * `out` 0→1 slides it further up and out of the mask.
 */
export const Mask: React.FC<{
  k: number;
  out?: number;
  children: React.ReactNode;
  style?: React.CSSProperties;
  tilt?: number;
}> = ({k, out = 0, children, style, tilt = 5}) => (
  <span
    style={{
      display: 'inline-block',
      overflow: 'hidden',
      verticalAlign: 'bottom',
      padding: '0.06em 0.06em 0.16em',
      margin: '-0.06em -0.06em -0.16em',
    }}
  >
    <span
      style={{
        display: 'inline-block',
        transform: `translateY(${((1 - k) - out) * 118}%) rotate(${(1 - k) * tilt}deg)`,
        transformOrigin: '0% 100%',
        ...style,
      }}
    >
      {children}
    </span>
  </span>
);

/** Vertical roll between two values; k=0 shows `a`, k=1 shows `b`. */
export const Roll: React.FC<{
  a: React.ReactNode;
  b: React.ReactNode;
  k: number;
  style?: React.CSSProperties;
}> = ({a, b, k, style}) => (
  <span
    style={{
      position: 'relative',
      display: 'inline-grid',
      overflow: 'hidden',
      verticalAlign: 'bottom',
      ...style,
    }}
  >
    <span
      style={{
        gridArea: '1 / 1',
        transform: `translateY(${-k * 100}%)`,
        opacity: 1 - k,
      }}
    >
      {a}
    </span>
    <span
      style={{
        gridArea: '1 / 1',
        transform: `translateY(${(1 - k) * 100}%)`,
        opacity: k,
      }}
    >
      {b}
    </span>
  </span>
);

const RING = {r: 36, gap: 0.2};

/**
 * Neutral orbit mark: a ring with one opening and a dot sitting in it.
 * `k` 0→1 draws the ring on, then pops the dot; `rotate` shows because of the opening.
 */
export const Mark: React.FC<{
  size: number;
  k?: number;
  rotate?: number;
  color?: string;
  weight?: number;
}> = ({size, k = 1, rotate = 0, color = C.accent, weight = 8}) => {
  const length = 2 * Math.PI * RING.r;
  const ring = clamp01(k * 1.25);
  const dot = clamp01(k * 2.4 - 1.4);
  return (
    <svg
      width={size}
      height={size}
      viewBox="-50 -50 100 100"
      style={{overflow: 'visible', display: 'block'}}
    >
      <g transform={`rotate(${rotate})`}>
        {ring > 0.001 && (
          <circle
            r={RING.r}
            fill="none"
            stroke={color}
            strokeWidth={weight}
            strokeLinecap="round"
            strokeDasharray={`${length * (1 - RING.gap) * ring} ${length}`}
            transform={`rotate(${RING.gap * 180})`}
          />
        )}
        <circle cx={RING.r} r={weight * 1.05 * dot} fill={color} />
      </g>
    </svg>
  );
};

/** Animated film grain; reseeds on twos so it shimmers like real grain. */
export const Grain: React.FC<{frame: number; opacity?: number}> = ({
  frame,
  opacity = 0.09,
}) => {
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'overlay', opacity}}>
      <svg width={width} height={height}>
        <filter id="grain" x="0" y="0" width="100%" height="100%">
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.85"
            numOctaves={2}
            seed={Math.floor(frame / 2) % 97}
            stitchTiles="stitch"
          />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width={width} height={height} filter="url(#grain)" />
      </svg>
    </AbsoluteFill>
  );
};

/** Hand-drawn "line boil": displacement noise reseeded at 12fps. */
export const WobbleFilter: React.FC<{frame: number; amount: number}> = ({
  frame,
  amount,
}) => (
  <svg width={0} height={0} style={{position: 'absolute'}}>
    <filter id="wobble" x="-4%" y="-4%" width="108%" height="108%">
      <feTurbulence
        type="fractalNoise"
        baseFrequency="0.022"
        numOctaves={2}
        seed={Math.floor(frame / 5) % 53}
        result="noise"
      />
      <feDisplacementMap
        in="SourceGraphic"
        in2="noise"
        scale={amount * 9}
        xChannelSelector="R"
        yChannelSelector="G"
      />
    </filter>
  </svg>
);
