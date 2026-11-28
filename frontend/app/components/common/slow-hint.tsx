"use client";

import { useEffect, useState } from "react";

/**
 * Aviso que só aparece se uma espera passar de alguns segundos.
 *
 * No plano gratuito do Render, a API "dorme" depois de uns 15 minutos sem
 * uso, e o primeiro acesso leva perto de 1 minuto. Sem este aviso, a pessoa
 * acha que o site travou. Mostre o componente só enquanto a espera durar:
 * ao sair da tela, o contador recomeça.
 */
export function SlowHint({ delay = 6000 }: { delay?: number }) {
  const [show, setShow] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setShow(true), delay);
    return () => clearTimeout(timer);
  }, [delay]);

  return show ? (
    <p className="note slow-hint" role="status">
      Está demorando um pouco mais que o normal. Se o site ficou um tempo sem
      uso, o servidor leva até 1 minuto para acordar. Aguarde, não precisa
      clicar de novo.
    </p>
  ) : null;
}
