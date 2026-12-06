// La ruta de un pedido: del casillero en Miami al cliente en León.
export function RouteGraphic() {
  return (
    <svg className="route" viewBox="0 0 520 150" role="img" aria-label="Ruta de Miami a León">
      <path
        d="M30 104 Q260 -34 490 104"
        fill="none"
        stroke="#F47B20"
        strokeWidth="3.5"
        strokeLinecap="round"
        strokeDasharray="1 11"
      />
      <circle cx="30" cy="104" r="9" fill="#0A2A52" stroke="#FFFFFF" strokeWidth="4" />
      <circle cx="490" cy="104" r="10" fill="#F47B20" />
      <text x="30" y="140" textAnchor="middle">
        Miami
      </text>
      <text x="490" y="140" textAnchor="middle">
        León
      </text>
    </svg>
  );
}
