"use client";

import { useEffect, useState } from "react";
import QRCode from "qrcode";

/**
 * Desenha o QR Code de um Pix "copia e cola" (ver utils/pix.ts).
 * A imagem é gerada no próprio navegador: o código não sai do aparelho.
 */
export function PixQrCode({ codigo, alt }: { codigo: string; alt: string }) {
  const [imagem, setImagem] = useState("");

  useEffect(() => {
    let ativo = true;
    QRCode.toDataURL(codigo, { width: 480, margin: 1, errorCorrectionLevel: "M" })
      .then((url) => {
        if (ativo) setImagem(url);
      })
      .catch(() => {
        if (ativo) setImagem("");
      });
    return () => {
      ativo = false;
    };
  }, [codigo]);

  // Enquanto gera (ou se falhar), a pessoa ainda pode usar o "copia e cola".
  return imagem ? (
    <img className="pix-qr" src={imagem} alt={alt} />
  ) : (
    <div className="pix-qr pix-qr-loading" aria-hidden="true" />
  );
}
