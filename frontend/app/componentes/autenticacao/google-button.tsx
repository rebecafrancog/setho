"use client";

/** Botão "Entrar com Google" (Google Identity Services). */

import { useEffect, useRef, useState } from "react";
import { Spinner } from "@/components/ui/spinner";
import { errorMessage } from "../../utilitarios/errors";

const CLIENT_ID = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "";

export const googleLoginAtivo = CLIENT_ID !== "";

type TextoDoBotao = "signin_with" | "signup_with" | "continue_with";

type GoogleId = {
  initialize(config: {
    client_id: string;
    callback: (resposta: { credential: string }) => void;
    ux_mode?: "popup";
  }): void;
  renderButton(elemento: HTMLElement, opcoes: Record<string, unknown>): void;
};

declare global {
  interface Window {
    google?: { accounts?: { id?: GoogleId } };
  }
}

let carregando: Promise<GoogleId> | null = null;

/** Baixa o script do Google uma única vez, mesmo com vários botões. */
function carregarGoogle(): Promise<GoogleId> {
  const pronto = window.google?.accounts?.id;
  if (pronto) return Promise.resolve(pronto);
  carregando ??= new Promise<GoogleId>((ok, falha) => {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = () => {
      const id = window.google?.accounts?.id;
      if (id) ok(id);
      else falha(new Error("google"));
    };
    script.onerror = () => {
      carregando = null;
      falha(new Error("google"));
    };
    document.head.appendChild(script);
  });
  return carregando;
}

export function GoogleButton({
  onCredential,
  text = "signin_with",
}: {
  /** Recebe a credencial do Google. */
  onCredential: (credential: string) => Promise<void>;
  text?: TextoDoBotao;
}) {
  const lugar = useRef<HTMLDivElement>(null);
  const tratar = useRef(onCredential);
  const [erro, setErro] = useState("");
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    tratar.current = onCredential;
  }, [onCredential]);

  useEffect(() => {
    if (!CLIENT_ID) return;
    let ativo = true;
    let observador: ResizeObserver | undefined;
    carregarGoogle()
      .then((google) => {
        const elemento = lugar.current;
        if (!ativo || !elemento) return;
        google.initialize({
          client_id: CLIENT_ID,
          ux_mode: "popup",
          callback: async ({ credential }) => {
            setErro("");
            setOcupado(true);
            try {
              await tratar.current(credential);
            } catch (e) {
              setErro(errorMessage(e, "Não foi possível entrar com o Google."));
            } finally {
              setOcupado(false);
            }
          },
        });
        // O Google só aceita largura em pixels (de 200 a 400). Para acompanhar
        // a tela, o botão é desenhado de novo sempre que o espaço muda de largura.
        let larguraAtual = 0;
        const desenhar = () => {
          const espaco = elemento.offsetWidth || 320;
          // Abaixo de 200px o Google não desenha: usa 200 e diminui com zoom.
          // O zoom (transform) não muda o tamanho medido, então não gera um ciclo.
          elemento.style.transform =
            espaco < 200 ? `scale(${espaco / 200})` : "";
          const largura = Math.max(200, Math.min(espaco, 400));
          if (largura === larguraAtual) return; // mesma largura: não redesenha
          larguraAtual = largura;
          google.renderButton(elemento, {
            type: "standard",
            theme: "outline",
            size: "large",
            shape: "pill",
            text,
            locale: "pt-BR",
            width: largura,
          });
        };
        desenhar();
        observador = new ResizeObserver(desenhar);
        observador.observe(elemento);
      })
      .catch(() => {
        if (ativo)
          setErro("Não foi possível carregar o botão do Google. Confira a sua internet.");
      });
    return () => {
      ativo = false;
      observador?.disconnect(); // para de observar quando o botão sai da tela
    };
  }, [text]);

  if (!CLIENT_ID) return null;
  return (
    <div className="google-login">
      <div ref={lugar} className="google-login-button" />
      {ocupado && (
        <p className="note">
          <Spinner aria-hidden="true" /> Confirmando com o Google…
        </p>
      )}
      {erro && (
        <p role="alert" className="error">
          {erro}
        </p>
      )}
    </div>
  );
}
