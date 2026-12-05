// The notes of a clip as a small piano roll: time left to right, pitch bottom to top,
// louder notes darker. `roll` is a list of [start, length, pitch, velocity] in sixteenths.
export default function PianoRoll({ roll, length, color, progress = 0 }) {
  if (!roll?.length) return null;
  const pitches = roll.map((n) => n[2]);
  const lo = Math.min(...pitches) - 1;
  const hi = Math.max(...pitches) + 1;
  const width = Math.max(length, ...roll.map((n) => n[0] + n[1]));
  const span = hi - lo;
  return (
    <svg className="roll" viewBox={`0 0 ${width} ${span}`} preserveAspectRatio="none" aria-hidden="true">
      {[...Array(Math.floor(width / 16) + 1)].map((_, i) => (
        <line key={i} x1={i * 16} x2={i * 16} y1={0} y2={span} className="roll__bar" vectorEffect="non-scaling-stroke" />
      ))}
      {roll.map(([start, len, pitch, vel], i) => (
        <rect key={i} x={start} y={hi - pitch - 0.5} width={Math.max(len - 0.35, 0.6)} height={0.9} rx={0.3}
              fill={color} opacity={0.45 + 0.55 * Math.min(1, (vel ?? 80) / 110)} />
      ))}
      {progress > 0 && progress < 1 && (
        <line x1={progress * width} x2={progress * width} y1={0} y2={span} className="roll__head" vectorEffect="non-scaling-stroke" />
      )}
    </svg>
  );
}
