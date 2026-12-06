interface Props {
  mensaje: string;
  /** Si se pasa, se muestra el botón «Reintentar» (servidor caído o error 5xx). */
  onReintentar?: () => void;
}

/** Aviso de error con acción de reintento opcional. */
export function AvisoError({ mensaje, onReintentar }: Props) {
  return (
    <div className="alert-error aviso-error" role="alert">
      <span>{mensaje}</span>
      {onReintentar && (
        <button type="button" className="btn btn-secondary btn-sm" onClick={onReintentar}>
          Reintentar
        </button>
      )}
    </div>
  );
}
