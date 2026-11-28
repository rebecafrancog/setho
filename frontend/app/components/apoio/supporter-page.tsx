"use client";
/**
 * Página "Seja Apoiador SETHO" (#/apoiar).
 *
 * Explica o selo e leva ao Apoia.se. Quem já apoiou informa o e-mail usado lá
 * e o pedido fica esperando a equipe SETHO conferir (ver AdminPanel).
 */
import { useEffect, useState } from "react";
import { BadgeCheck, Clock, ExternalLink, HeartHandshake } from "lucide-react";
import { toast } from "sonner";
import type { Account } from "../../models/setho";
import {
  repository,
  type SupporterRequestInfo,
} from "../../services/repository";
import { errorMessage } from "../../utils/errors";
import { SupporterBadge } from "../../user-ui";
import { SUPPORT_URL } from "../layout/app-shell";
import { link, title } from "../common/page-elements";

export function SupporterPage({
  user,
  onChange,
}: {
  user: Account | null;
  /** Chamado depois de um pedido, para recarregar os dados da conta. */
  onChange: () => void;
}) {
  const [pedido, setPedido] = useState<SupporterRequestInfo | null>(null);
  const [carregando, setCarregando] = useState(!!user && !user.supporter);
  const [email, setEmail] = useState(user?.email ?? "");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");

  useEffect(() => {
    if (!user || user.supporter) return;
    let ativo = true;
    repository
      .supporterRequest()
      .then((p) => ativo && setPedido(p))
      .catch(() => undefined)
      .finally(() => ativo && setCarregando(false));
    return () => {
      ativo = false;
    };
  }, [user]);

  async function pedir() {
    setErro("");
    setEnviando(true);
    try {
      setPedido(await repository.requestSupporter(email));
      toast.success("Pedido enviado. A equipe SETHO vai conferir o seu apoio.");
      onChange();
    } catch (e) {
      setErro(errorMessage(e, "Não foi possível enviar o pedido agora."));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <>
      {title(
        "Seja Apoiador SETHO",
        "O SETHO é mantido por estudantes. O seu apoio paga o servidor, a inteligência artificial e o endereço do site.",
      )}
      <section className="card supporter-explain">
        <p>
          Quem apoia ganha o selo <SupporterBadge on /> no perfil. Para as
          ONGs, o selo aparece também no cartão e na página da organização.
        </p>
        <p className="note">
          O apoio é para a manutenção da plataforma, não para as ONGs. Para
          ajudar uma ONG, use o botão Doar na página dela.
        </p>
        <ol className="supporter-steps">
          <li>Apoie o SETHO no Apoia.se.</li>
          <li>Volte aqui e informe o e-mail que você usou no Apoia.se.</li>
          <li>A equipe SETHO confere e o selo aparece na sua conta.</li>
        </ol>
        <a
          className="primary"
          href={SUPPORT_URL}
          target="_blank"
          rel="noopener noreferrer"
        >
          <HeartHandshake size={18} />
          Apoiar no Apoia.se
          <ExternalLink size={14} />
        </a>
      </section>

      <h2>Já apoiei, quero meu selo</h2>
      {!user ? (
        <>
          <p>Entre na sua conta para pedir o selo.</p>
          {link("entrar", "Entrar")}
        </>
      ) : user.supporter ? (
        <div className="supporter-status supporter-thanks">
          <BadgeCheck size={22} aria-hidden="true" />
          <div>
            <b>Você já é Apoiador SETHO</b>
            <p>Obrigado por ajudar a manter a plataforma!</p>
          </div>
        </div>
      ) : carregando ? (
        <p className="note">Carregando…</p>
      ) : pedido?.status === "pendente" ? (
        <div className="supporter-status supporter-pending" role="status">
          <Clock size={22} aria-hidden="true" />
          <div>
            <b>Pedido em análise</b>
            <dl>
              <dt>Enviado em</dt>
              <dd>{pedido.date}</dd>
              <dt>E-mail do Apoia.se</dt>
              <dd>{pedido.apoiaEmail}</dd>
            </dl>
            <p>
              A equipe SETHO vai conferir o seu apoio. Você recebe uma
              notificação quando o selo for liberado.
            </p>
          </div>
        </div>
      ) : (
        <form
          className="form"
          onSubmit={(e) => {
            e.preventDefault();
            void pedir();
          }}
        >
          {pedido?.status === "recusado" && (
            <p className="note">
              Seu último pedido ({pedido.apoiaEmail}) não foi confirmado.
              Confira o e-mail usado no Apoia.se e peça de novo.
            </p>
          )}
          <label className="field">
            <span>E-mail usado no Apoia.se</span>
            <div className="input-wrap">
              <input
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
          </label>
          {erro && (
            <p role="alert" className="error">
              {erro}
            </p>
          )}
          <button className="primary" disabled={enviando}>
            {enviando ? "Enviando…" : "Pedir meu selo"}
          </button>
        </form>
      )}
    </>
  );
}
