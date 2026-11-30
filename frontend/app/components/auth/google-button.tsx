"use client";

/**
 * Botão "Entrar com Google" (Google Identity Services).
 *
 * O Google abre a janelinha de escolha da conta e devolve uma "credencial"
 * (token assinado pelo Google). Este componente só entrega essa credencial
 * para quem o usa; quem confere se ela é verdadeira é a API (/auth/google).
 *
 * Sem NEXT_PUBLIC_GOOGLE_CLIENT_ID o botão não aparece.
 */

import { useEffect, useRef, useState } from "react";
import { Spinner } from "@/components/ui/spinner";
import { errorMessage } from "../../utils/errors";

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
      carregando = null; // deixa tentar de novo depois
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
  /** Recebe a credencial do Google. Se der erro, a mensagem aparece embaixo do botão. */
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
        google.renderButton(elemento, {
          type: "standard",
          theme: "outline",
          size: "large",
          shape: "pill",
          text,
          locale: "pt-BR",
          // O Google aceita de 200 a 400 px.
          width: Math.max(200, Math.min(elemento.offsetWidth || 320, 400)),
        });
      })
      .catch(() => {
        if (ativo)
          setErro("Não foi possível carregar o botão do Google. Confira a sua internet.");
      });
    return () => {
      ativo = false;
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
