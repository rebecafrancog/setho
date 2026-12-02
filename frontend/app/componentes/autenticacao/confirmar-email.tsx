"use client";

/** Etapa final do cadastro: a pessoa digita o código enviado ao e-mail. */

import { useEffect, useState } from "react";
import { MailCheck } from "lucide-react";
import { toast } from "sonner";
import { Form, field } from "../../forms";
import { repository } from "../../servicos/repository";
import { errorMessage } from "../../utilitarios/errors";

export type ConfirmacaoPendente = {
  email: string;
  ticket: string;
  /** Cria a conta com o código digitado. */
  concluir: (codigo: string, ticket: string) => Promise<void>;
};

const ESPERA_REENVIO = 60;

export function ConfirmarEmail({
  pendente,
  onVoltar,
}: {
  pendente: ConfirmacaoPendente;
  onVoltar: () => void;
}) {
  const [ticket, setTicket] = useState(pendente.ticket);
  const [espera, setEspera] = useState(ESPERA_REENVIO);
  const [reenviando, setReenviando] = useState(false);

  useEffect(() => {
    if (espera <= 0) return;
    const t = setTimeout(() => setEspera((s) => s - 1), 1000);
    return () => clearTimeout(t);
  }, [espera]);

  return (
    <>
      <p className="note recovery-sent">
        <MailCheck size={18} aria-hidden="true" />
        <span>
          Enviamos um código de 6 dígitos para <b>{pendente.email}</b>.
        </span>
      </p>
      <p className="note">
        Confira também a caixa de spam. O código vale por 15 minutos.
      </p>
      <Form
        key="codigo"
        submit="Confirmar e criar conta"
        busyText="Criando sua conta…"
        fields={[field("codigo", "Código de confirmação", "codigo")]}
        onSubmit={async (v) => {
          await pendente.concluir(v.codigo, ticket);
        }}
      />
      <button
        type="button"
        className="text-button"
        disabled={espera > 0 || reenviando}
        onClick={async () => {
          setReenviando(true);
          try {
            const r = await repository.pedirCodigoCadastro(pendente.email);
            if (r.ticket) setTicket(r.ticket);
            setEspera(ESPERA_REENVIO);
            toast.success("Enviamos um novo código.");
          } catch (e) {
            toast.error(errorMessage(e, "Não foi possível reenviar o código."));
          } finally {
            setReenviando(false);
          }
        }}
      >
        {espera > 0 ? `Reenviar código em ${espera}s` : "Reenviar código"}
      </button>
      <button type="button" className="text-button" onClick={onVoltar}>
        Voltar e corrigir o e-mail
      </button>
    </>
  );
}
