// Identidad visual de JC Global Import. Para cambiar el logo, edita solo este archivo
// (y public/logo.svg, que se usa como ícono de la pestaña del navegador).

interface MarkProps {
  /** true sobre fondos azul oscuro: cuadro blanco, J naranja y C azul. */
  onDark?: boolean;
  size?: number;
}

export function BrandMark({ onDark = false, size = 38 }: MarkProps) {
  return (
    <svg
      className="brand-mark"
      viewBox="0 0 64 64"
      width={size}
      height={size}
      aria-hidden="true"
      focusable="false"
    >
      <rect width="64" height="64" rx="15" fill={onDark ? "#FFFFFF" : "#0A3D7A"} />
      <path
        d="M20 15V36Q20 45 12.5 45"
        fill="none"
        stroke="#F47B20"
        strokeWidth="7"
        strokeLinecap="round"
      />
      <path
        d="M49 23.5A13 13 0 1 0 49 42.5"
        fill="none"
        stroke={onDark ? "#0A3D7A" : "#FFFFFF"}
        strokeWidth="7"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function Brand({
  onDark = true,
  sub = "CRM comercial",
}: {
  onDark?: boolean;
  sub?: string;
}) {
  return (
    <>
      <BrandMark onDark={onDark} />
      <span className="brand-text">
        <span className="brand-name">JC Global Import</span>
        <span className="brand-sub">{sub}</span>
      </span>
    </>
  );
}
